"""Normalização de texto para o cálculo do WER, aplicada igualmente à referência e à hipótese.

Segue a prática do Open ASR Leaderboard e do normalizador do Whisper (caixa baixa, sem
pontuação, números por extenso, sem hesitações), adaptada ao português do Brasil e às
convenções de transcrição do CORAA-MuPe:

- anotações entre parênteses, como (risos) e (tosse), não são fala e saem;
- os sinais < e > (sobreposição) saem, e o conteúdo fica;
- números em algarismos viram palavras (as referências escrevem os números por extenso);
- variantes de registro da fala ("pra", "tá", "tô", "cê") viram a forma padrão, como nas
  referências, para que o modelo não seja punido por transcrever fielmente;
- hesitações (ãh, éh, hum…) saem dos dois lados.
"""
import re
import unicodedata

from num2words import num2words

HESITACOES = {
    "ah", "ahn", "ãh", "ã", "ãn", "eh", "éh", "ehh", "hã", "hum", "hm", "hmm", "mhm",
    "uh", "uhm", "uhum", "um-hum", "aham", "ahã", "hein", "ham",
}

# Forma reduzida da fala -> forma usada nas referências do CORAA-MuPe.
VARIANTES = {
    "pra": "para", "pro": "para o", "pras": "para as", "pros": "para os", "prum": "para um",
    "pruma": "para uma", "tá": "está", "tô": "estou", "tava": "estava", "tavam": "estavam",
    "tão": None,  # ambíguo ("tão" advérbio x "estão"): fica como está
    "cê": "você", "cês": "vocês", "ocê": "você", "num": None,  # "num" pode ser "não" ou "em um"
}
VARIANTES = {k: v for k, v in VARIANTES.items() if v is not None}

_PARENTESES = re.compile(r"\([^)]*\)")
_NUMERO = re.compile(r"\d+(?:[.,]\d+)?")
_NAO_PALAVRA = re.compile(r"[^\w\s]")


def _por_extenso(m: re.Match) -> str:
    bruto = m.group(0).replace(".", "")  # 1.500 -> 1500 (ponto de milhar)
    numero = float(bruto.replace(",", ".")) if "," in bruto else int(bruto)
    return " " + num2words(numero, lang="pt_BR") + " "


def normalizar(texto: str) -> str:
    t = unicodedata.normalize("NFC", texto).lower()
    t = _PARENTESES.sub(" ", t)
    t = t.replace("<", " ").replace(">", " ")
    t = t.replace("%", " por cento ")
    t = _NUMERO.sub(_por_extenso, t)
    t = t.replace("-", " ").replace("_", " ")
    t = _NAO_PALAVRA.sub(" ", t)
    palavras = []
    for p in t.split():
        if p in HESITACOES:
            continue
        palavras.extend(VARIANTES.get(p, p).split())
    return " ".join(palavras)
