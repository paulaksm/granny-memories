# Benchmark de transcrição: resultados

Gerado por `benchmark/asr/pontuar.py`. Não edite à mão: rode o benchmark de novo. Como foi feito e por quê: [benchmark-transcricao.md](benchmark-transcricao.md).

- **Data:** 2026-12-07 · **commit:** `b1c85cb` · **config:** versão 1
- **Amostra:** 900 segmentos, 30 entrevistas, 1.03 h de áudio (CORAA-MuPe, split de teste, revisão `d3d5f9c699bd`; manifesto `a784980aa942`)
- **Máquina:** Intel(R) Core(TM) i5-8265U CPU @ 1.60GHz, 6 threads, só CPU · sherpa-onnx 2.0.3

## 1. Resultado principal: pessoas com 60 anos ou mais

WER: porcentagem de palavras erradas (menor é melhor). IC 95%: faixa onde o valor verdadeiro deve estar, considerando a variação entre entrevistas. RTFx: quantos segundos de áudio o modelo transcreve por segundo (maior é mais rápido, medido no computador, não no celular).

| Modelo | WER | IC 95% | WER sem alucinações | IC 95% | CER | Substituições | Omissões | Inserções | Alucinações | Saídas vazias | RTFx | Memória de pico |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NVIDIA Parakeet TDT 0.6B v3 (int8, sherpa-onnx) | **21.3%** | 17.8 a 25.8 | 21.3% | 17.8 a 25.7 | 13.0% | 10.1% | 9.6% | 1.6% | 0.0% | 1.4% | 6.0× | 1099 MB |
| OpenAI Whisper small (int8, sherpa-onnx) | **62.1%** | 45.1 a 81.1 | 36.0% | 30.6 a 42.7 | 38.7% | 21.3% | 11.0% | 29.8% | 2.1% | 0.0% | 1.5× | 1145 MB |
| OpenAI Whisper large-v3-turbo (int8, sherpa-onnx) | **77.4%** | 53.6 a 107.5 | 22.0% | 18.9 a 25.4 | 54.5% | 11.6% | 10.2% | 55.6% | 3.6% | 0.0% | 0.7× | 1999 MB |

14 entrevistas, 420 segmentos, 4463 palavras de referência.

**WER sem alucinações:** a mesma conta, sem os segmentos em que a hipótese tem mais que o dobro das palavras da referência (e no mínimo 4 a mais). Um segmento assim costuma ser uma repetição que só para no teto de 224 tokens e soma centenas de inserções. O Whisper original e o whisper.cpp detectam essas repetições e decodificam de novo, mas o sherpa-onnx não. A coluna mostra quanto do WER vem desse comportamento do decodificador e quanto vem do resto da fala. As alucinações continuam sendo erros reais: a coluna principal é o WER completo.

## 2. Os modelos são diferentes de verdade?

Diferença de WER entre dois modelos nas mesmas entrevistas (60+). Se o IC 95% não cruza o zero, a diferença não é efeito do acaso da amostra.

| Comparação | Diferença de WER | IC 95% | Conclusão |
|---|---|---|---|
| parakeet-v3 − whisper-turbo | -56.1 p.p. | -84.0 a -34.4 | parakeet-v3 erra menos |
| parakeet-v3 − whisper-small | -40.8 p.p. | -59.2 a -25.6 | parakeet-v3 erra menos |
| whisper-turbo − whisper-small | +15.3 p.p. | -11.1 a 44.5 | empate (diferença dentro do acaso) |

## 3. WER por faixa etária

A linha "até 59" é o controle: mostra quanto da dificuldade vem da idade de quem fala.

| Faixa | Entrevistas | NVIDIA Parakeet TDT 0.6B v3 | OpenAI Whisper large-v3-turbo | OpenAI Whisper small |
|---|---|---|---|---|
| até 59 (controle) | 16 | 13.1% (10.4 a 16.3) | 39.5% (24.4 a 58.1) | 25.7% (18.5 a 36.2) |
| 60–69 | 6 | 19.5% (15.9 a 23.2) | 63.1% (36.3 a 87.7) | 72.0% (45.3 a 98.8) |
| 70–79 | 2 | 22.8% (—) | 92.0% (—) | 40.7% (—) |
| 80 ou mais | 6 | 22.9% (15.6 a 32.7) | 90.5% (43.3 a 170.7) | 57.6% (35.6 a 89.3) |

## 4. WER por gênero e qualidade do áudio (60+)

| Grupo | Entrevistas | NVIDIA Parakeet TDT 0.6B v3 | OpenAI Whisper large-v3-turbo | OpenAI Whisper small |
|---|---|---|---|---|
| Mulheres | 7 | 20.8% (15.1 a 30.4) | 89.3% (43.3 a 157.7) | 41.7% (28.9 a 61.7) |
| Homens | 7 | 21.6% (18.4 a 24.9) | 67.0% (46.4 a 84.8) | 80.0% (58.2 a 102.2) |
| Áudio bom | 14 | 21.1% (17.7 a 25.4) | 70.2% (48.5 a 93.9) | 62.5% (45.3 a 81.0) |
| Áudio ruim | 6 | 29.8% (14.5 a 39.2) | 378.8% (7.4 a 625.9) | 46.2% (17.4 a 64.5) |

IC "—": menos de 3 entrevistas no grupo; o número não deve ser generalizado.

## 5. A confiança do modelo aponta as palavras erradas? (60+)

O app marca com `[?]` as palavras de baixa confiança para a autora corrigir. Isso só funciona se a confiança baixa coincidir com erro. AUROC: chance de uma palavra errada ter confiança menor que uma certa (0,5 = sorte, 1,0 = perfeito). Precisão: das palavras marcadas, quantas estavam erradas. Revocação: dos erros, quantos foram marcados.

**NVIDIA Parakeet TDT 0.6B v3 (int8, sherpa-onnx)**: AUROC 0.87; 12.7% das 4101 palavras estão erradas.

| Limiar (log-prob) | Palavras marcadas | Precisão | Revocação |
|---|---|---|---|
| -0.1 | 28.2% | 35.8% | 79.5% |
| -0.25 | 19.4% | 42.8% | 65.3% |
| -0.5 (o do app) | 11.9% | 53.3% | 49.7% |
| -1.0 | 3.6% | 79.5% | 22.3% |
| -2.0 | 0.7% | 89.3% | 4.8% |

Sem medida para OpenAI Whisper large-v3-turbo (int8, sherpa-onnx), OpenAI Whisper small (int8, sherpa-onnx): o runtime usado (sherpa-onnx) não devolve a confiança por palavra desses modelos. Veja as limitações no documento de método.

