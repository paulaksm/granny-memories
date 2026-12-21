"""Etapa 3: calcula as métricas e escreve o relatório.

Só números saem daqui: docs/benchmark-transcricao-resultados.md (para ler) e
benchmark/asr/resultados.json (para comparar execuções). Nenhum texto da amostra é copiado.

Métricas (docs/benchmark-transcricao.md):
- WER e CER agregados (soma dos erros / soma das palavras da referência), com intervalo de
  confiança de 95% por bootstrap por entrevista (a entrevista é a unidade independente);
- diferença pareada de WER entre modelos, com o mesmo bootstrap;
- taxa de alucinação e de saída vazia;
- WER sem os segmentos alucinados, para separar as repetições sem fim de um decodificador
  guloso (sem o fallback do Whisper original) da qualidade do modelo no resto da fala;
- RTFx (segundos de áudio por segundo de processamento) e memória de pico;
- calibração da confiança por palavra (AUROC e o limiar de dúvida do app), quando o modelo a dá.

Uso: python pontuar.py
"""
import datetime
import json
import subprocess
from collections import defaultdict
from itertools import combinations

import jiwer
import numpy as np

from comum import AQUI, CONFIG, HIPOTESES, MANIFESTO, RAIZ_REPO, ler_jsonl
from normalizacao import normalizar

RELATORIO = RAIZ_REPO / "docs" / "benchmark-transcricao-resultados.md"
RESULTADOS = AQUI / "resultados.json"
LIMIARES = [-0.1, -0.2, -0.25, -0.5, -1.0, -2.0]
PONTUACAO = set(".,!?;:…\"'()[]-–—")


# ---------- erros por segmento ----------

def erros(ref: str, hip: str) -> dict:
    if not ref:
        return {}
    p = jiwer.process_words(ref, hip if hip else "")
    c = jiwer.process_characters(ref, hip if hip else "")
    n_ref, n_hip = len(ref.split()), len(hip.split()) if hip else 0
    return {
        "n": n_ref, "s": p.substitutions, "d": p.deletions, "i": p.insertions,
        "n_c": len(ref),
        "e_c": c.substitutions + c.deletions + c.insertions,
        "alucinacao": n_hip >= 2 * n_ref + 4,
        "vazia": n_hip == 0,
    }


def palavras_com_confianca(tokens: list[str], logprobs: list[float]) -> list[tuple[str, float]]:
    """Junta tokens BPE em palavras (um espaço inicial abre palavra) e soma os log-probs."""
    palavras: list[list] = []
    for tok, lp in zip(tokens, logprobs):
        if tok.strip() and all(ch in PONTUACAO for ch in tok.strip()):
            continue
        if tok.startswith(" ") or tok.startswith("▁") or not palavras:
            palavras.append([tok.strip(" ▁"), lp])
        else:
            palavras[-1][0] += tok
            palavras[-1][1] += lp
    saida = []
    for texto, lp in palavras:
        for w in normalizar(texto).split():
            saida.append((w, lp))
    return saida


def rotulos_de_erro(ref: str, palavras: list[tuple[str, float]]) -> list[tuple[float, bool]]:
    """(confiança, errada?) para cada palavra da hipótese, pelo alinhamento com a referência."""
    hip = " ".join(w for w, _ in palavras)
    if not hip or not ref:
        return []
    al = jiwer.process_words(ref, hip).alignments[0]
    errada = [True] * len(palavras)
    for bloco in al:
        if bloco.type == "equal":
            for j in range(bloco.hyp_start_idx, bloco.hyp_end_idx):
                errada[j] = False
    return [(lp, e) for (_, lp), e in zip(palavras, errada)]


def auroc(conf: np.ndarray, errada: np.ndarray) -> float:
    """Probabilidade de uma palavra errada ter confiança menor que uma certa (Mann-Whitney)."""
    pos, neg = conf[errada], conf[~errada]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    ordem = np.argsort(np.concatenate([pos, neg]), kind="mergesort")
    postos = np.empty(len(ordem))
    valores = np.concatenate([pos, neg])[ordem]
    # postos médios para empates
    i = 0
    while i < len(valores):
        j = i
        while j + 1 < len(valores) and valores[j + 1] == valores[i]:
            j += 1
        postos[ordem[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    soma_neg = postos[len(pos):].sum()
    return float((soma_neg - len(neg) * (len(neg) + 1) / 2) / (len(pos) * len(neg)))


# ---------- agregação e bootstrap ----------

def por_entrevista(segs: list[dict], chave_e: str, chave_n: str) -> dict[str, tuple[float, float]]:
    acc: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0])
    for s in segs:
        acc[s["entrevista"]][0] += s[chave_e]
        acc[s["entrevista"]][1] += s[chave_n]
    return {k: (v[0], v[1]) for k, v in acc.items()}


def bootstrap_ic(tabelas: list[dict[str, tuple[float, float]]], rng: np.random.Generator, n: int):
    """IC 95% da WER (1 tabela) ou da diferença entre duas (2 tabelas), reamostrando entrevistas."""
    entrevistas = sorted(tabelas[0])
    if len(entrevistas) < 3:
        return None
    e = np.array([[t[k][0] for k in entrevistas] for t in tabelas])
    nn = np.array([[t[k][1] for k in entrevistas] for t in tabelas])
    idx = rng.integers(0, len(entrevistas), size=(n, len(entrevistas)))
    taxas = e[:, idx].sum(axis=2) / nn[:, idx].sum(axis=2)
    valores = taxas[0] if len(tabelas) == 1 else taxas[0] - taxas[1]
    return [float(np.percentile(valores, 2.5)), float(np.percentile(valores, 97.5))]


def resumo(segs: list[dict], rng, n_boot: int) -> dict:
    n = sum(s["n"] for s in segs)
    e = sum(s["s"] + s["d"] + s["i"] for s in segs)
    for s in segs:
        s["e"] = s["s"] + s["d"] + s["i"]
    limpos = [s for s in segs if not s["alucinacao"]]
    return {
        "entrevistas": len({s["entrevista"] for s in segs}), "segmentos": len(segs), "palavras": n,
        "wer": e / n, "wer_ic95": bootstrap_ic([por_entrevista(segs, "e", "n")], rng, n_boot),
        "cer": sum(s["e_c"] for s in segs) / sum(s["n_c"] for s in segs),
        "substituicoes": sum(s["s"] for s in segs) / n, "delecoes": sum(s["d"] for s in segs) / n,
        "insercoes": sum(s["i"] for s in segs) / n,
        "alucinacoes": sum(s["alucinacao"] for s in segs) / len(segs),
        "vazias": sum(s["vazia"] for s in segs) / len(segs),
        "wer_sem_alucinacoes": sum(s["e"] for s in limpos) / sum(s["n"] for s in limpos),
        "wer_sem_alucinacoes_ic95": bootstrap_ic([por_entrevista(limpos, "e", "n")], rng, n_boot),
    }


# ---------- relatório ----------

def coluna(nome: str) -> str:
    """'OpenAI Whisper small (q8_0, whisper.cpp)' -> 'OpenAI Whisper small · whisper.cpp'."""
    if " (" not in nome:
        return nome
    base, detalhe = nome.split(" (", 1)
    return f"{base} · {detalhe.rstrip(')').split(', ')[-1]}"


def mem(mb: int) -> str:
    return "—" if mb < 0 else f"{mb} MB"


def pct(x, casas=1):
    return "—" if x is None or x != x else f"{100 * x:.{casas}f}%"


def ic(par):
    return "—" if par is None else f"{100 * par[0]:.1f} a {100 * par[1]:.1f}"


def commit_atual() -> str:
    try:
        return subprocess.run(["git", "-C", str(RAIZ_REPO), "rev-parse", "--short", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return "?"


def main() -> None:
    manifesto = {r["id"]: r for r in ler_jsonl(MANIFESTO)}
    amostra_info = json.loads((MANIFESTO.parent / "resumo.json").read_text())
    rng = np.random.default_rng(CONFIG["bootstrap"]["semente"])
    n_boot = CONFIG["bootstrap"]["reamostras"]

    # Um modelo só entra com os 900 trechos e o registro da execução. Uma rodada interrompida
    # fica listada como pendente, para ser retomada com transcrever.py.
    modelos, pendentes = [], {}
    for m in CONFIG["modelos"]:
        arq = HIPOTESES / f"{m}.jsonl"
        if not arq.exists():
            continue
        feitos = {h["id"] for h in ler_jsonl(arq)} & set(manifesto)
        if len(feitos) == len(manifesto) and (HIPOTESES / f"{m}.execucao.json").exists():
            modelos.append(m)
        else:
            pendentes[m] = len(feitos)
    res: dict = {"modelos": {}, "pendentes": pendentes, "amostra": amostra_info, "config_versao": CONFIG["versao"],
                 "commit": commit_atual(), "data": datetime.date.today().isoformat()}
    segs_por_modelo: dict[str, list[dict]] = {}

    for m in modelos:
        hips = {h["id"]: h for h in ler_jsonl(HIPOTESES / f"{m}.jsonl")}
        execucao = json.loads((HIPOTESES / f"{m}.execucao.json").read_text())
        segs, conf = [], []
        for ident, seg in manifesto.items():
            h = hips[ident]
            ref = normalizar(seg["referencia"])
            if not ref:
                continue
            s = erros(ref, normalizar(h["hipotese"]))
            s.update(entrevista=seg["entrevista"], faixa=seg["faixa"], alvo=seg["alvo"],
                     genero=seg["genero"], qualidade=seg["qualidade"])
            segs.append(s)
            if h["logprobs"] and seg["alvo"]:
                conf += rotulos_de_erro(ref, palavras_com_confianca(h["tokens"], h["logprobs"]))
        segs_por_modelo[m] = segs

        alvo = [s for s in segs if s["alvo"]]
        grupos = {"alvo": alvo, "controle": [s for s in segs if not s["alvo"]]}
        for f in sorted({s["faixa"] for s in segs}):
            grupos[f"faixa:{f}"] = [s for s in segs if s["faixa"] == f]
        for g in sorted({s["genero"] for s in alvo}):
            grupos[f"genero:{g}"] = [s for s in alvo if s["genero"] == g]
        for q in sorted({s["qualidade"] for s in alvo}):
            grupos[f"qualidade:{q}"] = [s for s in alvo if s["qualidade"] == q]

        audio_s = sum(manifesto[i]["duracao_s"] for i in manifesto)
        decod_s = sum(h["tempo_s"] for h in hips.values())
        r = {"nome": CONFIG["modelos"][m]["nome"], "licenca": CONFIG["modelos"][m]["licenca"],
             "grupos": {k: resumo(v, rng, n_boot) for k, v in grupos.items() if v},
             "rtfx": audio_s / decod_s, "memoria_pico_mb": execucao["memoria_pico_mb"],
             "carga_s": execucao["carga_s"], "cpu": execucao["cpu"], "threads": execucao["threads"],
             "runtime": execucao.get("runtime") or f"sherpa-onnx {execucao['sherpa_onnx']}",
             # lista de {arquivo, sha256}: o hash fica em linha própria, longe do nome "tokens",
             # que o gitleaks confundiria com uma chave de API
             "sha256_arquivos": [{"arquivo": k, "sha256": v} for k, v in execucao["sha256_arquivos"].items()]}
        if conf:
            c = np.array([x for x, _ in conf])
            e = np.array([y for _, y in conf])
            r["confianca"] = {"palavras": len(c), "taxa_erradas": float(e.mean()), "auroc": auroc(c, e),
                              "limiares": {str(t): {"marcadas": float((c < t).mean()),
                                                    "precisao": float(e[c < t].mean()) if (c < t).any() else None,
                                                    "revocacao": float((e & (c < t)).sum() / e.sum()) if e.any() else None}
                                           for t in LIMIARES}}
        res["modelos"][m] = r

    pares = {}
    for a, b in combinations(modelos, 2):
        ta = por_entrevista([s | {"e": s["s"] + s["d"] + s["i"]} for s in segs_por_modelo[a] if s["alvo"]], "e", "n")
        tb = por_entrevista([s | {"e": s["s"] + s["d"] + s["i"]} for s in segs_por_modelo[b] if s["alvo"]], "e", "n")
        d = res["modelos"][a]["grupos"]["alvo"]["wer"] - res["modelos"][b]["grupos"]["alvo"]["wer"]
        pares[f"{a} − {b}"] = {"diferenca": d, "ic95": bootstrap_ic([ta, tb], rng, n_boot)}
    res["pares_alvo"] = pares

    RESULTADOS.write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    RELATORIO.write_text(relatorio(res, modelos), encoding="utf-8")
    print(f"escrito: {RELATORIO.relative_to(RAIZ_REPO)} e {RESULTADOS.relative_to(RAIZ_REPO)}")


def relatorio(res: dict, modelos: list[str]) -> str:
    M = res["modelos"]
    a = res["amostra"]
    L = []
    w = L.append
    w("# Benchmark de transcrição: resultados\n")
    w("Gerado por `benchmark/asr/pontuar.py`. Não edite à mão: rode o benchmark de novo. "
      "Como foi feito e por quê: [benchmark-transcricao.md](benchmark-transcricao.md).\n")
    w(f"- **Data:** {res['data']} · **commit:** `{res['commit']}` · **config:** versão {res['config_versao']}")
    w(f"- **Amostra:** {a['segmentos']} segmentos, {a['entrevistas']} entrevistas, {a['horas']:.2f} h de áudio "
      f"(CORAA-MuPe, split de teste, revisão `{CONFIG['dataset']['revisao'][:12]}`; manifesto `{a['sha256_manifesto'][:12]}`)")
    m0 = M[modelos[0]]
    runtimes = sorted({M[m]["runtime"] for m in modelos})
    w(f"- **Máquina:** {m0['cpu']}, {m0['threads']} threads, só CPU · {' · '.join(runtimes)}\n")

    w("## 1. Resultado principal: pessoas com 60 anos ou mais\n")
    w("WER: porcentagem de palavras erradas (menor é melhor). IC 95%: faixa onde o valor verdadeiro deve estar, "
      "considerando a variação entre entrevistas. RTFx: quantos segundos de áudio o modelo transcreve por segundo "
      "(maior é mais rápido, medido no computador, não no celular).\n")
    w("| Modelo | WER | IC 95% | WER sem alucinações | IC 95% | CER | Substituições | Omissões | Inserções | Alucinações | Saídas vazias | RTFx | Memória de pico |")
    w("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for m in sorted(modelos, key=lambda k: M[k]["grupos"]["alvo"]["wer"]):
        g = M[m]["grupos"]["alvo"]
        w(f"| {M[m]['nome']} | **{pct(g['wer'])}** | {ic(g['wer_ic95'])} | {pct(g['wer_sem_alucinacoes'])} | "
          f"{ic(g['wer_sem_alucinacoes_ic95'])} | {pct(g['cer'])} | {pct(g['substituicoes'])} | "
          f"{pct(g['delecoes'])} | {pct(g['insercoes'])} | {pct(g['alucinacoes'])} | {pct(g['vazias'])} | "
          f"{M[m]['rtfx']:.1f}× | {mem(M[m]['memoria_pico_mb'])} |")
    g = M[modelos[0]]["grupos"]["alvo"]
    w(f"\n{g['entrevistas']} entrevistas, {g['segmentos']} segmentos, {g['palavras']} palavras de referência.\n")
    for m, n in res["pendentes"].items():
        w(f"**Pendente:** {CONFIG['modelos'][m]['nome']}, com {n} de {a['segmentos']} segmentos transcritos. "
          "Fica fora das tabelas até a rodada terminar.\n")
    if any(CONFIG["modelos"][m]["tipo"] == "scribe" for m in modelos):
        w("**Scribe:** roda nos servidores da ElevenLabs. O RTFx inclui o envio pela rede e não se compara "
          "ao dos modelos locais, e a memória não se aplica.\n")
    w("**WER sem alucinações:** a mesma conta, sem os segmentos em que a hipótese tem mais que o dobro das "
      "palavras da referência (e no mínimo 4 a mais). Um segmento assim costuma ser uma repetição que só para "
      "no teto de 224 tokens e soma centenas de inserções. O Whisper original e o whisper.cpp detectam essas "
      "repetições e decodificam de novo, mas o sherpa-onnx não. A coluna mostra quanto do WER vem desse "
      "comportamento do decodificador e quanto vem do resto da fala. As alucinações continuam sendo erros "
      "reais: a coluna principal é o WER completo. As linhas do whisper.cpp mostram o mesmo modelo com o "
      "fallback de temperatura.\n")

    w("## 2. Os modelos são diferentes de verdade?\n")
    w("Diferença de WER entre dois modelos nas mesmas entrevistas (60+). Se o IC 95% não cruza o zero, "
      "a diferença não é efeito do acaso da amostra.\n")
    w("| Comparação | Diferença de WER | IC 95% | Conclusão |")
    w("|---|---|---|---|")
    for par, v in res["pares_alvo"].items():
        a_, b_ = par.split(" − ")
        if v["ic95"] is None:
            concl = "amostra pequena demais"
        elif v["ic95"][0] > 0:
            concl = f"{b_} erra menos"
        elif v["ic95"][1] < 0:
            concl = f"{a_} erra menos"
        else:
            concl = "empate (diferença dentro do acaso)"
        w(f"| {par} | {100 * v['diferenca']:+.1f} p.p. | {ic(v['ic95'])} | {concl} |")

    w("\n## 3. WER por faixa etária\n")
    w("A linha \"até 59\" é o controle: mostra quanto da dificuldade vem da idade de quem fala.\n")
    faixas = [r for _, _, r in CONFIG["faixas_etarias"]]
    w("| Faixa | Entrevistas | " + " | ".join(coluna(M[m]["nome"]) for m in modelos) + " |")
    w("|---|---|" + "---|" * len(modelos))
    for f in faixas:
        k = f"faixa:{f}"
        if k not in M[modelos[0]]["grupos"]:
            continue
        cel = [f"{pct(M[m]['grupos'][k]['wer'])} ({ic(M[m]['grupos'][k]['wer_ic95'])})" for m in modelos]
        w(f"| {f} | {M[modelos[0]]['grupos'][k]['entrevistas']} | " + " | ".join(cel) + " |")

    w("\n## 4. WER por gênero e qualidade do áudio (60+)\n")
    w("| Grupo | Entrevistas | " + " | ".join(coluna(M[m]["nome"]) for m in modelos) + " |")
    w("|---|---|" + "---|" * len(modelos))
    nomes = {"genero:F": "Mulheres", "genero:M": "Homens", "qualidade:high": "Áudio bom", "qualidade:low": "Áudio ruim"}
    for k, rot in nomes.items():
        if k not in M[modelos[0]]["grupos"]:
            continue
        cel = [f"{pct(M[m]['grupos'][k]['wer'])} ({ic(M[m]['grupos'][k]['wer_ic95'])})" for m in modelos]
        w(f"| {rot} | {M[modelos[0]]['grupos'][k]['entrevistas']} | " + " | ".join(cel) + " |")
    w("\nIC \"—\": menos de 3 entrevistas no grupo; o número não deve ser generalizado.\n")

    w("## 5. A confiança do modelo aponta as palavras erradas? (60+)\n")
    w("O app marca com `[?]` as palavras de baixa confiança para a autora corrigir. Isso só funciona se "
      "a confiança baixa coincidir com erro. AUROC: chance de uma palavra errada ter confiança menor que "
      "uma certa (0,5 = sorte, 1,0 = perfeito). Precisão: das palavras marcadas, quantas estavam erradas. "
      "Revocação: dos erros, quantos foram marcados.\n")
    com = [m for m in modelos if "confianca" in M[m]]
    sem = [M[m]["nome"] for m in modelos if "confianca" not in M[m]]
    for m in com:
        c = M[m]["confianca"]
        w(f"**{M[m]['nome']}**: AUROC {c['auroc']:.2f}; {pct(c['taxa_erradas'])} das {c['palavras']} palavras estão erradas.\n")
        w("| Limiar (log-prob) | Palavras marcadas | Precisão | Revocação |")
        w("|---|---|---|---|")
        for t, v in c["limiares"].items():
            # o limiar do app é o do Scribe: cada provedor tem o seu
            marca = " (o do app)" if float(t) == CONFIG["limiar_duvida_app"] and CONFIG["modelos"][m]["tipo"] == "scribe" else ""
            w(f"| {t}{marca} | {pct(v['marcadas'])} | {pct(v['precisao'])} | {pct(v['revocacao'])} |")
        w("")
    if sem:
        w(f"Sem medida para {', '.join(sem)}: o runtime usado (sherpa-onnx) não devolve a confiança por palavra "
          "desses modelos. Veja as limitações no documento de método.\n")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
