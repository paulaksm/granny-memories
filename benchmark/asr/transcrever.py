"""Etapa 2: transcreve a amostra com um modelo e grava as hipóteses em GM_BENCH_DIR/hipoteses.

Cada modelo roda num processo próprio, um segmento por vez, como no aparelho. O tempo medido
é só o da decodificação (sem carregar o modelo). A execução pode ser retomada: segmentos já
transcritos são pulados.

Uso: python transcrever.py parakeet-v3   (ou whisper-turbo, whisper-small)
"""
import json
import math
import platform
import resource
import sys
import time

import sherpa_onnx
import soundfile as sf

from comum import CONFIG, HIPOTESES, MANIFESTO, MODELOS, ler_jsonl, sha256_arquivo


def carregar(chave: str):
    m = CONFIG["modelos"][chave]
    pasta = MODELOS / chave
    arq = {k: str(pasta / v) for k, v in m["arquivos"].items()}
    if m["tipo"] == "transducer":
        return sherpa_onnx.OfflineRecognizer.from_transducer(
            arq["encoder"], arq["decoder"], arq["joiner"], arq["tokens"],
            num_threads=CONFIG["threads"], model_type="nemo_transducer")
    if m["tipo"] == "whisper":
        return sherpa_onnx.OfflineRecognizer.from_whisper(
            arq["encoder"], arq["decoder"], arq["tokens"], language="pt",
            num_threads=CONFIG["threads"])
    raise ValueError(m["tipo"])


def baixar_modelo(chave: str) -> None:
    from huggingface_hub import snapshot_download
    m = CONFIG["modelos"][chave]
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
    reconhecedor = carregar(chave)
    carga_s = time.perf_counter() - t0

    with open(saida, "a", encoding="utf-8") as f:
        for i, seg in enumerate(pendentes, 1):
            audio, taxa = sf.read(MANIFESTO.parent / "audio" / f"{seg['id']}.wav", dtype="float32", always_2d=False)
            if audio.ndim > 1:
                audio = audio.mean(axis=1)
            fluxo = reconhecedor.create_stream()
            if CONFIG["modelos"][chave]["tipo"] == "whisper":
                # O sherpa-onnx corta o Whisper em 6 tokens/s, o que trunca fala rápida em português.
                # Usamos o teto da decodificação original do Whisper: 224 tokens por trecho.
                # A opção só aceita inteiro: um valor fracionado é ignorado em silêncio (volta a 6).
                duracao = len(audio) / taxa
                fluxo.set_option("max_tokens_per_second", str(math.ceil(CONFIG["whisper_max_tokens"] / duracao)))
            fluxo.accept_waveform(taxa, audio)
            t = time.perf_counter()
            reconhecedor.decode_stream(fluxo)
            tempo = time.perf_counter() - t
            r = fluxo.result
            try:
                tokens = list(r.tokens)
            except UnicodeDecodeError:
                # O BPE do Whisper pode partir um caractere ("ã" = 0xC3 0xA3) entre dois tokens,
                # e o sherpa-onnx falha ao converter a metade solta. O texto inteiro decodifica bem.
                # Sem log-probs do Whisper, os tokens não entram na pontuação.
                tokens = []
            f.write(json.dumps({
                "id": seg["id"], "hipotese": r.text.strip(), "tempo_s": tempo,
                "tokens": tokens, "logprobs": list(r.ys_log_probs),
            }, ensure_ascii=False) + "\n")
            f.flush()
            if i % 50 == 0:
                print(f"{chave}: {i}/{len(pendentes)}", flush=True)

    m = CONFIG["modelos"][chave]
    execucao = {
        "modelo": chave, "carga_s": round(carga_s, 2),
        "memoria_pico_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024,
        "segmentos_nesta_execucao": len(pendentes), "threads": CONFIG["threads"],
        "cpu": cpu(), "sherpa_onnx": sherpa_onnx.__version__, "python": platform.python_version(),
        "sha256_arquivos": {k: sha256_arquivo(MODELOS / chave / v) for k, v in m["arquivos"].items()},
    }
    (HIPOTESES / f"{chave}.execucao.json").write_text(json.dumps(execucao, indent=2), encoding="utf-8")
    print(json.dumps(execucao, indent=2))


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in CONFIG["modelos"]:
        raise SystemExit(f"uso: python transcrever.py {{{','.join(CONFIG['modelos'])}}}")
    main(sys.argv[1])
