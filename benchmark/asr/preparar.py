"""Etapa 1: monta a amostra do benchmark a partir do split de teste do CORAA-MuPe.

Lê só os metadados das 8 partes do split (sem baixar o áudio inteiro), escolhe, com semente
fixa, o mesmo número de segmentos de cada entrevistado (speaker_type == "R") e baixa só o
áudio desses segmentos. Grava em GM_BENCH_DIR/amostra: os WAV e o manifesto.jsonl.

Uso: python preparar.py
"""
import json

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from huggingface_hub import HfFileSystem

from comum import AMOSTRA, AUDIOS, CONFIG, MANIFESTO, sha256_arquivo, faixa_etaria

DS = CONFIG["dataset"]
AM = CONFIG["amostra"]
COLUNAS = ["audio_name", "speaker_type", "speaker_gender", "age", "birth_state",
           "audio_quality", "duration", "original_text", "normalized_text"]


def caminho_parte(i: int) -> str:
    return (f"datasets/{DS['repo']}@{DS['revisao']}/data/"
            f"{DS['split']}-{i:05d}-of-{DS['arquivos']:05d}.parquet")


def ler_metadados(fs: HfFileSystem) -> pd.DataFrame:
    partes = []
    for i in range(DS["arquivos"]):
        with fs.open(caminho_parte(i)) as f:
            pf = pq.ParquetFile(f)
            linhas_por_grupo = [pf.metadata.row_group(g).num_rows for g in range(pf.num_row_groups)]
            d = pf.read(columns=COLUNAS).to_pandas()
        d["parte"] = i
        d["linha"] = range(len(d))
        inicio = np.cumsum([0] + linhas_por_grupo[:-1])
        d["grupo"] = np.searchsorted(inicio, d["linha"], side="right") - 1
        d["linha_no_grupo"] = d["linha"] - inicio[d["grupo"]]
        partes.append(d)
        print(f"metadados da parte {i}: {len(d)} segmentos")
    return pd.concat(partes, ignore_index=True)


def escolher(d: pd.DataFrame) -> pd.DataFrame:
    d = d[(d.speaker_type == "R")
          & d.duration.between(AM["duracao_min_s"], AM["duracao_max_s"])
          & ~d.original_text.apply(lambda t: any(m in t for m in AM["marcas_excluidas"]))]
    rng = np.random.default_rng(AM["semente"])
    escolhidos = []
    for nome in sorted(d.audio_name.unique()):  # ordem fixa: o sorteio não depende da ordem das partes
        e = d[d.audio_name == nome].sort_values(["parte", "linha"])
        n = min(AM["segmentos_por_entrevista"], len(e))
        escolhidos.append(e.iloc[np.sort(rng.choice(len(e), size=n, replace=False))])
    return pd.concat(escolhidos, ignore_index=True)


def main() -> None:
    fs = HfFileSystem()
    amostra = escolher(ler_metadados(fs))
    AUDIOS.mkdir(parents=True, exist_ok=True)
    registros = []
    for (parte, grupo), g in amostra.groupby(["parte", "grupo"]):
        with fs.open(caminho_parte(parte)) as f:
            audios = pq.ParquetFile(f).read_row_group(grupo, columns=["audio"]).column("audio")
        for _, s in g.iterrows():
            ident = f"{s.audio_name}_{parte}_{s.linha}"
            destino = AUDIOS / f"{ident}.wav"
            destino.write_bytes(audios[int(s.linha_no_grupo)].as_py()["bytes"])
            registros.append({
                "id": ident, "entrevista": s.audio_name, "idade": int(s.age),
                "faixa": faixa_etaria(int(s.age)), "alvo": int(s.age) >= AM["idade_alvo_min"],
                "genero": s.speaker_gender, "estado": s.birth_state, "qualidade": s.audio_quality,
                "duracao_s": float(s.duration), "referencia": s.original_text,
                "referencia_dataset": s.normalized_text, "sha256_audio": sha256_arquivo(destino),
            })
        print(f"áudio da parte {parte}, grupo {grupo}: {len(g)} segmentos")
    registros.sort(key=lambda r: r["id"])
    with open(MANIFESTO, "w", encoding="utf-8") as f:
        for r in registros:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    resumo = {
        "segmentos": len(registros),
        "entrevistas": len({r["entrevista"] for r in registros}),
        "horas": round(sum(r["duracao_s"] for r in registros) / 3600, 3),
        "sha256_manifesto": sha256_arquivo(MANIFESTO),
    }
    (AMOSTRA / "resumo.json").write_text(json.dumps(resumo, indent=2), encoding="utf-8")
    print(json.dumps(resumo, indent=2))


if __name__ == "__main__":
    main()
