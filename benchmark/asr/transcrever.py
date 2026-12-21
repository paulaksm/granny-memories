"""Etapa 2: transcreve a amostra com um modelo e grava as hipóteses em GM_BENCH_DIR/hipoteses.

Cada modelo roda num processo próprio, um segmento por vez, como no aparelho. O tempo medido
é só o da decodificação (sem carregar o modelo). A execução pode ser retomada: segmentos já
transcritos são pulados.

Dois runtimes:
- sherpa-onnx (parakeet-v3, whisper-turbo, whisper-small), dentro deste processo;
- whisper.cpp (whisper-turbo-cpp, whisper-small-cpp), pelo whisper-server compilado em
  GM_BENCH_DIR/whisper.cpp no commit de config.json. Ele tem o fallback de temperatura do
  Whisper original e devolve a probabilidade de cada token.
- API da ElevenLabs (scribe-v2), com os parâmetros do app. Manda os áudios da amostra para
  fora da máquina: decisão da autora em docs/decisoes.md (2026-12-20).

Uso: python transcrever.py parakeet-v3   (ou outra chave de config.json)
"""
import json
import math
import os
import platform
import resource
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import sherpa_onnx
import soundfile as sf

from comum import BENCH, CONFIG, RAIZ_REPO, HIPOTESES, MANIFESTO, MODELOS, ler_jsonl, sha256_arquivo

WHISPER_CPP = BENCH / "whisper.cpp"


class Sherpa:
    def __init__(self, chave: str):
        m = CONFIG["modelos"][chave]
        self.whisper = m["tipo"] == "whisper"
        arq = {k: str(MODELOS / chave / v) for k, v in m["arquivos"].items()}
        if m["tipo"] == "transducer":
            self.r = sherpa_onnx.OfflineRecognizer.from_transducer(
                arq["encoder"], arq["decoder"], arq["joiner"], arq["tokens"],
                num_threads=CONFIG["threads"], model_type="nemo_transducer")
        elif self.whisper:
            self.r = sherpa_onnx.OfflineRecognizer.from_whisper(
                arq["encoder"], arq["decoder"], arq["tokens"], language="pt",
                num_threads=CONFIG["threads"])
        else:
            raise ValueError(m["tipo"])

    def transcrever(self, wav: Path) -> dict:
        audio, taxa = sf.read(wav, dtype="float32", always_2d=False)
        if audio.ndim > 1:
            audio = audio.mean(axis=1)
        fluxo = self.r.create_stream()
        if self.whisper:
            # O sherpa-onnx corta o Whisper em 6 tokens/s, o que trunca fala rápida em português.
            # Usamos o teto da decodificação original do Whisper: 224 tokens por trecho.
            # A opção só aceita inteiro: um valor fracionado é ignorado em silêncio (volta a 6).
            duracao = len(audio) / taxa
            fluxo.set_option("max_tokens_per_second", str(math.ceil(CONFIG["whisper_max_tokens"] / duracao)))
        fluxo.accept_waveform(taxa, audio)
        t = time.perf_counter()
        self.r.decode_stream(fluxo)
        tempo = time.perf_counter() - t
        r = fluxo.result
        try:
            tokens = list(r.tokens)
        except UnicodeDecodeError:
            # O BPE do Whisper pode partir um caractere ("ã" = 0xC3 0xA3) entre dois tokens,
            # e o sherpa-onnx falha ao converter a metade solta. O texto inteiro decodifica bem.
            # Sem log-probs do Whisper, os tokens não entram na pontuação.
            tokens = []
        return {"hipotese": r.text.strip(), "tempo_s": tempo, "tokens": tokens, "logprobs": list(r.ys_log_probs)}

    def memoria_pico_mb(self) -> int:
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024

    def runtime(self) -> str:
        return f"sherpa-onnx {sherpa_onnx.__version__}"

    def fechar(self) -> None:
        pass


class WhisperCpp:
    """whisper-server num processo filho, com o modelo carregado uma vez; um POST por trecho."""

    def __init__(self, chave: str):
        cfg = CONFIG["whisper_cpp"]
        self.commit = subprocess.run(["git", "-C", str(WHISPER_CPP), "rev-parse", "HEAD"],
                                     capture_output=True, text=True, check=True).stdout.strip()
        if self.commit != cfg["commit"]:
            raise SystemExit(f"whisper.cpp está em {self.commit}, config.json pede {cfg['commit']}.")
        binario = WHISPER_CPP / "build" / "bin" / "whisper-server"
        modelo = MODELOS / chave / CONFIG["modelos"][chave]["arquivos"]["modelo"]
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.porta = s.getsockname()[1]
        self.log = open(BENCH / f"log-{chave}-server.txt", "a", encoding="utf-8")
        self.proc = subprocess.Popen(
            [str(binario), "-m", str(modelo), "-t", str(CONFIG["threads"]), "-l", "pt",
             "--host", "127.0.0.1", "--port", str(self.porta)],
            stdout=self.log, stderr=subprocess.STDOUT)
        for _ in range(300):
            if self.proc.poll() is not None:
                raise SystemExit(f"whisper-server saiu com código {self.proc.returncode}; veja {self.log.name}")
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{self.porta}/", timeout=1)
                return
            except OSError:
                time.sleep(0.5)
        raise SystemExit("whisper-server não respondeu em 150 s")

    def transcrever(self, wav: Path) -> dict:
        # Os parâmetros de decodificação vão em cada pedido: o servidor só aceita a temperatura assim.
        campos = {"response_format": "verbose_json", "language": "pt", **CONFIG["whisper_cpp"]["parametros"]}
        corpo, tipo = multipart(campos, wav)
        req = urllib.request.Request(f"http://127.0.0.1:{self.porta}/inference", data=corpo,
                                     headers={"Content-Type": tipo})
        # O tempo inclui o envio local do WAV (alguns KB) e a leitura dele pelo servidor: desprezível
        # perto da decodificação.
        t = time.perf_counter()
        with urllib.request.urlopen(req, timeout=600) as resp:
            d = json.loads(resp.read())
        tempo = time.perf_counter() - t
        tokens, logprobs = [], []
        for seg in d.get("segments", []):
            # "words" do whisper-server são tokens BPE (com o espaço inicial que abre palavra),
            # já juntados quando um caractere UTF-8 fica partido entre dois.
            for w in seg.get("words", []):
                tokens.append(w["word"])
                logprobs.append(math.log(max(w["probability"], 1e-10)))
        return {"hipotese": d.get("text", "").strip(), "tempo_s": tempo, "tokens": tokens, "logprobs": logprobs}

    def memoria_pico_mb(self) -> int:
        for linha in open(f"/proc/{self.proc.pid}/status", encoding="utf-8"):
            if linha.startswith("VmHWM:"):
                return int(linha.split()[1]) // 1024
        return -1

    def runtime(self) -> str:
        return f"whisper.cpp {self.commit[:12]}"

    def fechar(self) -> None:
        self.proc.terminate()
        self.proc.wait(timeout=30)
        self.log.close()


def multipart(campos: dict, wav: Path) -> tuple[bytes, str]:
    limite = f"----gm{uuid.uuid4().hex}"
    partes = [f'--{limite}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
              for k, v in campos.items()]
    partes.append(f'--{limite}\r\nContent-Disposition: form-data; name="file"; filename="a.wav"\r\n'
                  f"Content-Type: audio/wav\r\n\r\n".encode() + wav.read_bytes() + b"\r\n")
    partes.append(f"--{limite}--\r\n".encode())
    return b"".join(partes), f"multipart/form-data; boundary={limite}"


class Scribe:
    """ElevenLabs Scribe v2 pela API, com os mesmos parâmetros do app (src/servicos/scribe.ts).

    A chave vem de ELEVENLABS_API_KEY ou do .env da raiz (ignorado pelo Git) e nunca é impressa.
    O tempo medido inclui a rede: o RTFx do Scribe não é comparável ao dos modelos locais.
    """

    def __init__(self, chave: str):
        self.cfg = CONFIG["modelos"][chave]
        self.chave_api = os.environ.get("ELEVENLABS_API_KEY") or self._do_env()
        if not self.chave_api:
            raise SystemExit("defina ELEVENLABS_API_KEY ou preencha o .env da raiz do repositório")

    @staticmethod
    def _do_env() -> str:
        env = RAIZ_REPO / ".env"
        if env.exists():
            for linha in env.read_text(encoding="utf-8").splitlines():
                if linha.startswith("ELEVENLABS_API_KEY="):
                    return linha.split("=", 1)[1].strip().strip("'\"")
        return ""

    def transcrever(self, wav: Path) -> dict:
        corpo, tipo = multipart(self.cfg["parametros"], wav)
        for tentativa in range(6):
            req = urllib.request.Request(self.cfg["api"], data=corpo,
                                         headers={"Content-Type": tipo, "xi-api-key": self.chave_api})
            t = time.perf_counter()
            try:
                with urllib.request.urlopen(req, timeout=300) as resp:
                    d = json.loads(resp.read())
                break
            except urllib.error.HTTPError as e:
                if e.code not in (429, 500, 502, 503, 504) or tentativa == 5:
                    raise SystemExit(f"Scribe respondeu HTTP {e.code}: {e.read()[:300]!r}")
            except (urllib.error.URLError, TimeoutError):
                if tentativa == 5:
                    raise
            time.sleep(2 ** tentativa)
        tempo = time.perf_counter() - t
        palavras = [w for w in d.get("words", []) if w.get("type") == "word"]
        return {"hipotese": d.get("text", "").strip(), "tempo_s": tempo,
                # espaço inicial: cada item já é uma palavra (pontuar.palavras_com_confianca)
                "tokens": [" " + w["text"] for w in palavras],
                "logprobs": [w.get("logprob", 0.0) for w in palavras],
                "idioma": d.get("language_code")}

    def memoria_pico_mb(self) -> int:
        return -1  # roda nos servidores da ElevenLabs

    def runtime(self) -> str:
        return "API ElevenLabs"

    def fechar(self) -> None:
        pass


def baixar_modelo(chave: str) -> None:
    from huggingface_hub import snapshot_download
    m = CONFIG["modelos"][chave]
    if not m["repo"]:
        return
    snapshot_download(m["repo"], revision=m["revisao"], allow_patterns=list(m["arquivos"].values()),
                      local_dir=MODELOS / chave)


def cpu() -> str:
    try:
        for linha in open("/proc/cpuinfo", encoding="utf-8"):
            if linha.startswith("model name"):
                return linha.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor()


def main(chave: str) -> None:
    baixar_modelo(chave)
    HIPOTESES.mkdir(parents=True, exist_ok=True)
    saida = HIPOTESES / f"{chave}.jsonl"
    feitos = {r["id"] for r in ler_jsonl(saida)} if saida.exists() else set()
    pendentes = [r for r in ler_jsonl(MANIFESTO) if r["id"] not in feitos]

    t0 = time.perf_counter()
    classe = {"whisper.cpp": WhisperCpp, "scribe": Scribe}.get(CONFIG["modelos"][chave]["tipo"], Sherpa)
    reconhecedor = classe(chave)
    carga_s = time.perf_counter() - t0

    try:
        with open(saida, "a", encoding="utf-8") as f:
            for i, seg in enumerate(pendentes, 1):
                r = reconhecedor.transcrever(MANIFESTO.parent / "audio" / f"{seg['id']}.wav")
                f.write(json.dumps({"id": seg["id"], **r}, ensure_ascii=False) + "\n")
                f.flush()
                if i % 50 == 0:
                    print(f"{chave}: {i}/{len(pendentes)}", flush=True)
        memoria = reconhecedor.memoria_pico_mb()
    finally:
        reconhecedor.fechar()

    m = CONFIG["modelos"][chave]
    execucao = {
        "modelo": chave, "carga_s": round(carga_s, 2), "memoria_pico_mb": memoria,
        "segmentos_nesta_execucao": len(pendentes), "threads": CONFIG["threads"],
        "cpu": cpu(), "runtime": reconhecedor.runtime(), "python": platform.python_version(),
        "sha256_arquivos": {k: sha256_arquivo(MODELOS / chave / v) for k, v in m["arquivos"].items()},
    }
    (HIPOTESES / f"{chave}.execucao.json").write_text(json.dumps(execucao, indent=2), encoding="utf-8")
    print(json.dumps(execucao, indent=2))


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in CONFIG["modelos"]:
        raise SystemExit(f"uso: python transcrever.py {{{','.join(CONFIG['modelos'])}}}")
    main(sys.argv[1])
