"""Caminhos e configuração do benchmark de transcrição (docs/benchmark-transcricao.md).

Áudios, referências e hipóteses ficam em GM_BENCH_DIR (padrão ~/granny-bench), fora do
repositório. No repositório entram só o código, a configuração e as medidas agregadas.
"""
import hashlib
import json
import os
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ_REPO = AQUI.parent.parent
CONFIG = json.loads((AQUI / "config.json").read_text(encoding="utf-8"))
BENCH = Path(os.environ.get("GM_BENCH_DIR", Path.home() / "granny-bench")).expanduser()

if BENCH.resolve().is_relative_to(RAIZ_REPO):
    raise SystemExit("GM_BENCH_DIR não pode ficar dentro do repositório (os dados não são públicos).")

AMOSTRA = BENCH / "amostra"
AUDIOS = AMOSTRA / "audio"
MANIFESTO = AMOSTRA / "manifesto.jsonl"
MODELOS = BENCH / "modelos"
HIPOTESES = BENCH / "hipoteses"


def sha256_arquivo(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def ler_jsonl(caminho: Path) -> list[dict]:
    with open(caminho, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def faixa_etaria(idade: int) -> str:
    for minimo, maximo, rotulo in CONFIG["faixas_etarias"]:
        if minimo <= idade <= maximo:
            return rotulo
    raise ValueError(idade)
