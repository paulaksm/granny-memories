"""Testes da normalização (frases sintéticas). Rode: python -m pytest benchmark/asr"""
from normalizacao import normalizar


def test_caixa_e_pontuacao():
    assert normalizar("Era diferente, né?") == "era diferente né"


def test_anotacoes_saem_e_sobreposicao_fica():
    assert normalizar("Eu fui (risos) lá <com ela>") == "eu fui lá com ela"


def test_numeros_por_extenso():
    assert normalizar("Nasci em 1950, com 3 irmãos") == "nasci em mil novecentos e cinquenta com três irmãos"


def test_variantes_de_registro():
    assert normalizar("Tô indo pra casa, cê vem?") == normalizar("Estou indo para casa, você vem?")


def test_hesitacoes_saem():
    assert normalizar("Ãh, eu, hum, lembro") == "eu lembro"


def test_hifen_vira_espaco_nos_dois_lados():
    assert normalizar("disse-me") == normalizar("disse me")


def test_nao_mexe_no_verbo_e():
    assert normalizar("É bom, é.") == "é bom é"
