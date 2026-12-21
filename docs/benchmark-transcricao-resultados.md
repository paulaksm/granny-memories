# Benchmark de transcrição: resultados

Gerado por `benchmark/asr/pontuar.py`. Não edite à mão: rode o benchmark de novo. Como foi feito e por quê: [benchmark-transcricao.md](benchmark-transcricao.md).

- **Data:** 2026-12-21 · **commit:** `7ae39ca` · **config:** versão 1
- **Amostra:** 900 segmentos, 30 entrevistas, 1.03 h de áudio (CORAA-MuPe, split de teste, revisão `d3d5f9c699bd`; manifesto `a784980aa942`)
- **Máquina:** Intel(R) Core(TM) i5-8265U CPU @ 1.60GHz, 6 threads, só CPU · API ElevenLabs · sherpa-onnx 2.0.3 · whisper.cpp c331e9ca30b5

## 1. Resultado principal: pessoas com 60 anos ou mais

WER: porcentagem de palavras erradas (menor é melhor). IC 95%: faixa onde o valor verdadeiro deve estar, considerando a variação entre entrevistas. RTFx: quantos segundos de áudio o modelo transcreve por segundo (maior é mais rápido, medido no computador, não no celular).

| Modelo | WER | IC 95% | WER sem alucinações | IC 95% | CER | Substituições | Omissões | Inserções | Alucinações | Saídas vazias | RTFx | Memória de pico |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ElevenLabs Scribe v2 (API, idioma fixo em português) | **19.1%** | 16.3 a 22.6 | 19.1% | 16.3 a 22.5 | 10.1% | 10.8% | 3.6% | 4.7% | 0.0% | 0.2% | 5.4× | — |
| NVIDIA Parakeet TDT 0.6B v3 (int8, sherpa-onnx) | **21.3%** | 17.8 a 25.8 | 21.3% | 17.8 a 25.7 | 13.0% | 10.1% | 9.6% | 1.6% | 0.0% | 1.4% | 6.0× | 1099 MB |
| ElevenLabs Scribe v2 (API, o do app) | **21.5%** | 17.6 a 26.6 | 21.5% | 17.7 a 26.4 | 11.8% | 12.9% | 3.6% | 5.0% | 0.0% | 0.2% | 5.8× | — |
| OpenAI Whisper small (q8_0, whisper.cpp) | **34.3%** | 29.0 a 40.7 | 34.3% | 29.1 a 41.0 | 19.2% | 18.8% | 10.8% | 4.7% | 0.0% | 1.4% | 0.4× | 585 MB |
| OpenAI Whisper small (int8, sherpa-onnx) | **62.1%** | 45.1 a 81.1 | 36.0% | 30.6 a 42.7 | 38.7% | 21.3% | 11.0% | 29.8% | 2.1% | 0.0% | 1.5× | 1145 MB |
| OpenAI Whisper large-v3-turbo (int8, sherpa-onnx) | **77.4%** | 53.6 a 107.5 | 22.0% | 18.9 a 25.4 | 54.5% | 11.6% | 10.2% | 55.6% | 3.6% | 0.0% | 0.7× | 1999 MB |

14 entrevistas, 420 segmentos, 4463 palavras de referência.

**Pendente:** OpenAI Whisper large-v3-turbo (q8_0, whisper.cpp), com 73 de 900 segmentos transcritos. Fica fora das tabelas até a rodada terminar.

**Scribe:** roda nos servidores da ElevenLabs. O RTFx inclui o envio pela rede e não se compara ao dos modelos locais, e a memória não se aplica.

**WER sem alucinações:** a mesma conta, sem os segmentos em que a hipótese tem mais que o dobro das palavras da referência (e no mínimo 4 a mais). Um segmento assim costuma ser uma repetição que só para no teto de 224 tokens e soma centenas de inserções. O Whisper original e o whisper.cpp detectam essas repetições e decodificam de novo, mas o sherpa-onnx não. A coluna mostra quanto do WER vem desse comportamento do decodificador e quanto vem do resto da fala. As alucinações continuam sendo erros reais: a coluna principal é o WER completo. As linhas do whisper.cpp mostram o mesmo modelo com o fallback de temperatura.

## 2. Os modelos são diferentes de verdade?

Diferença de WER entre dois modelos nas mesmas entrevistas (60+). Se o IC 95% não cruza o zero, a diferença não é efeito do acaso da amostra.

| Comparação | Diferença de WER | IC 95% | Conclusão |
|---|---|---|---|
| parakeet-v3 − whisper-turbo | -56.1 p.p. | -84.6 a -35.7 | parakeet-v3 erra menos |
| parakeet-v3 − whisper-small | -40.8 p.p. | -59.6 a -24.6 | parakeet-v3 erra menos |
| parakeet-v3 − whisper-small-cpp | -13.0 p.p. | -15.9 a -10.6 | parakeet-v3 erra menos |
| parakeet-v3 − scribe-v2 | -0.2 p.p. | -2.9 a 2.1 | empate (diferença dentro do acaso) |
| parakeet-v3 − scribe-v2-pt | +2.2 p.p. | 0.0 a 4.4 | scribe-v2-pt erra menos |
| whisper-turbo − whisper-small | +15.3 p.p. | -12.1 a 45.7 | empate (diferença dentro do acaso) |
| whisper-turbo − whisper-small-cpp | +43.1 p.p. | 21.6 a 68.3 | whisper-small-cpp erra menos |
| whisper-turbo − scribe-v2 | +55.9 p.p. | 33.9 a 81.1 | scribe-v2 erra menos |
| whisper-turbo − scribe-v2-pt | +58.3 p.p. | 36.0 a 87.1 | scribe-v2-pt erra menos |
| whisper-small − whisper-small-cpp | +27.8 p.p. | 12.2 a 45.2 | whisper-small-cpp erra menos |
| whisper-small − scribe-v2 | +40.6 p.p. | 25.1 a 58.5 | scribe-v2 erra menos |
| whisper-small − scribe-v2-pt | +43.0 p.p. | 27.2 a 61.3 | scribe-v2-pt erra menos |
| whisper-small-cpp − scribe-v2 | +12.8 p.p. | 9.5 a 16.2 | scribe-v2 erra menos |
| whisper-small-cpp − scribe-v2-pt | +15.2 p.p. | 11.8 a 19.0 | scribe-v2-pt erra menos |
| scribe-v2 − scribe-v2-pt | +2.4 p.p. | 0.9 a 4.5 | scribe-v2-pt erra menos |

## 3. WER por faixa etária

A linha "até 59" é o controle: mostra quanto da dificuldade vem da idade de quem fala.

| Faixa | Entrevistas | NVIDIA Parakeet TDT 0.6B v3 · sherpa-onnx | OpenAI Whisper large-v3-turbo · sherpa-onnx | OpenAI Whisper small · sherpa-onnx | OpenAI Whisper small · whisper.cpp | ElevenLabs Scribe v2 · o do app | ElevenLabs Scribe v2 · idioma fixo em português |
|---|---|---|---|---|---|---|---|
| até 59 (controle) | 16 | 13.1% (10.4 a 16.3) | 39.5% (24.4 a 58.1) | 25.7% (18.5 a 36.2) | 22.6% (19.0 a 26.5) | 10.0% (8.0 a 12.5) | 9.6% (7.8 a 11.7) |
| 60–69 | 6 | 19.5% (15.9 a 23.2) | 63.1% (36.3 a 87.7) | 72.0% (45.3 a 98.8) | 30.6% (25.0 a 36.9) | 18.2% (15.0 a 20.9) | 17.5% (14.9 a 19.9) |
| 70–79 | 2 | 22.8% (—) | 92.0% (—) | 40.7% (—) | 37.4% (—) | 21.7% (—) | 19.3% (—) |
| 80 ou mais | 6 | 22.9% (15.6 a 32.7) | 90.5% (43.3 a 170.7) | 57.6% (35.6 a 89.3) | 38.0% (28.2 a 52.0) | 25.8% (17.3 a 39.3) | 21.1% (15.3 a 28.9) |

## 4. WER por gênero e qualidade do áudio (60+)

| Grupo | Entrevistas | NVIDIA Parakeet TDT 0.6B v3 · sherpa-onnx | OpenAI Whisper large-v3-turbo · sherpa-onnx | OpenAI Whisper small · sherpa-onnx | OpenAI Whisper small · whisper.cpp | ElevenLabs Scribe v2 · o do app | ElevenLabs Scribe v2 · idioma fixo em português |
|---|---|---|---|---|---|---|---|
| Mulheres | 7 | 20.8% (15.1 a 30.4) | 89.3% (43.3 a 157.7) | 41.7% (28.9 a 61.7) | 32.6% (25.5 a 44.7) | 20.3% (14.5 a 30.6) | 17.0% (14.0 a 22.9) |
| Homens | 7 | 21.6% (18.4 a 24.9) | 67.0% (46.4 a 84.8) | 80.0% (58.2 a 102.2) | 35.8% (29.5 a 42.5) | 22.6% (18.5 a 28.0) | 20.9% (17.5 a 24.5) |
| Áudio bom | 14 | 21.1% (17.7 a 25.4) | 70.2% (48.5 a 93.9) | 62.5% (45.3 a 81.0) | 34.1% (29.3 a 40.6) | 21.4% (17.9 a 26.0) | 19.0% (16.2 a 22.0) |
| Áudio ruim | 6 | 29.8% (14.5 a 39.2) | 378.8% (7.4 a 625.9) | 46.2% (17.4 a 64.5) | 40.4% (7.5 a 67.1) | 26.0% (2.8 a 43.4) | 24.0% (2.8 a 36.6) |

IC "—": menos de 3 entrevistas no grupo; o número não deve ser generalizado.

## 5. A confiança do modelo aponta as palavras erradas? (60+)

O app marca com `[?]` as palavras de baixa confiança para a autora corrigir. Isso só funciona se a confiança baixa coincidir com erro. AUROC: chance de uma palavra errada ter confiança menor que uma certa (0,5 = sorte, 1,0 = perfeito). Precisão: das palavras marcadas, quantas estavam erradas. Revocação: dos erros, quantos foram marcados.

**NVIDIA Parakeet TDT 0.6B v3 (int8, sherpa-onnx)**: AUROC 0.87; 12.7% das 4101 palavras estão erradas.

| Limiar (log-prob) | Palavras marcadas | Precisão | Revocação |
|---|---|---|---|
| -0.1 | 28.2% | 35.8% | 79.5% |
| -0.2 | 21.8% | 40.9% | 70.2% |
| -0.25 | 19.4% | 42.8% | 65.3% |
| -0.5 | 11.9% | 53.3% | 49.7% |
| -1.0 | 3.6% | 79.5% | 22.3% |
| -2.0 | 0.7% | 89.3% | 4.8% |

**OpenAI Whisper small (q8_0, whisper.cpp)**: AUROC 0.70; 24.3% das 4160 palavras estão erradas.

| Limiar (log-prob) | Palavras marcadas | Precisão | Revocação |
|---|---|---|---|
| -0.1 | 58.6% | 31.6% | 76.1% |
| -0.2 | 47.2% | 35.6% | 69.1% |
| -0.25 | 43.8% | 37.0% | 66.7% |
| -0.5 | 30.5% | 43.7% | 54.7% |
| -1.0 | 13.9% | 59.3% | 33.9% |
| -2.0 | 3.1% | 82.8% | 10.5% |

**ElevenLabs Scribe v2 (API, o do app)**: AUROC 0.84; 18.3% das 4563 palavras estão erradas.

| Limiar (log-prob) | Palavras marcadas | Precisão | Revocação |
|---|---|---|---|
| -0.1 | 16.9% | 65.0% | 59.9% |
| -0.2 (o do app) | 12.4% | 71.0% | 48.2% |
| -0.25 | 10.9% | 73.3% | 43.8% |
| -0.5 | 6.0% | 84.7% | 27.8% |
| -1.0 | 2.2% | 96.0% | 11.4% |
| -2.0 | 0.4% | 94.1% | 1.9% |

**ElevenLabs Scribe v2 (API, idioma fixo em português)**: AUROC 0.81; 15.3% das 4513 palavras estão erradas.

| Limiar (log-prob) | Palavras marcadas | Precisão | Revocação |
|---|---|---|---|
| -0.1 | 15.0% | 53.2% | 52.2% |
| -0.2 (o do app) | 10.7% | 60.3% | 42.3% |
| -0.25 | 9.5% | 61.8% | 38.4% |
| -0.5 | 5.1% | 69.3% | 22.9% |
| -1.0 | 1.2% | 89.3% | 7.2% |
| -2.0 | 0.1% | 100.0% | 0.6% |

Sem medida para OpenAI Whisper large-v3-turbo (int8, sherpa-onnx), OpenAI Whisper small (int8, sherpa-onnx): o runtime usado (sherpa-onnx) não devolve a confiança por palavra desses modelos. Veja as limitações no documento de método.

