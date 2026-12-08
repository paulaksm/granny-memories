"""Testes das métricas (dados sintéticos). Rode: python -m pytest benchmark/asr"""
import numpy as np

from pontuar import auroc, bootstrap_ic, erros, palavras_com_confianca, rotulos_de_erro


def test_erros_conta_substituicao_omissao_insercao():
    assert [erros("a casa era azul", "a cama era azul")[k] for k in "nsdi"] == [4, 1, 0, 0]
    assert [erros("a casa era azul", "a casa azul")[k] for k in "nsdi"] == [4, 0, 1, 0]
    e = erros("a casa era azul", "a casa era azul clara")
    assert [e[k] for k in "nsdi"] == [4, 0, 0, 1]
    assert not e["alucinacao"] and not e["vazia"]


def test_alucinacao_e_saida_vazia():
    assert erros("oi", "obrigado por assistir inscreva se no canal")["alucinacao"]
    assert erros("oi tudo bem", "")["vazia"]


def test_tokens_viram_palavras_e_somam_logprob():
    tokens = [" No", " N", "at", "al", " era", "."]
    lps = [-0.1, -0.2, -0.3, -0.4, -0.5, -9.0]
    assert palavras_com_confianca(tokens, lps) == [("no", -0.1), ("natal", -0.2 - 0.3 - 0.4), ("era", -0.5)]


def test_rotulos_marcam_so_palavras_erradas():
    r = rotulos_de_erro("no natal era bom", [("no", -0.1), ("natau", -2.0), ("era", -0.1), ("bom", -0.1)])
    assert [e for _, e in r] == [False, True, False, False]


def test_auroc():
    conf = np.array([-3.0, -2.0, -0.1, -0.2])
    assert auroc(conf, np.array([True, True, False, False])) == 1.0
    assert auroc(conf, np.array([False, False, True, True])) == 0.0
    assert auroc(np.array([-1.0, -1.0]), np.array([True, False])) == 0.5


def test_bootstrap_precisa_de_tres_entrevistas_e_cobre_a_wer():
    rng = np.random.default_rng(0)
    assert bootstrap_ic([{"a": (1, 10), "b": (2, 10)}], rng, 100) is None
    t = {"a": (1, 10), "b": (2, 10), "c": (3, 10)}
    baixo, alto = bootstrap_ic([t], rng, 500)
    assert baixo <= 0.2 <= alto
