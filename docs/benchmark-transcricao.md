# Benchmark de transcrição: como comparamos os modelos

Este documento explica por que comparamos modelos de transcrição, o que medimos, como medimos e como repetir a comparação. Os números ficam em [benchmark-transcricao-resultados.md](benchmark-transcricao-resultados.md), gerado pelos scripts. O código está em `benchmark/asr/`.

## Por que esta comparação importa

A transcrição é a primeira etapa do Granny Memories, e todas as outras dependem dela. Uma palavra errada na transcrição vira uma ideia errada, depois uma frase errada no capítulo, escrita com a autoridade da voz da autora. O rastreio aponta cada afirmação para o áudio de origem, mas só ajuda se o texto de origem estiver certo.

Hoje a transcrição é feita pelo ElevenLabs Scribe v2, o único serviço externo do app (PRD, "Arquitetura" e RF2). Trocá-lo por um modelo aberto, rodando no próprio celular, traria três ganhos:

- **Privacidade:** nenhum áudio sai do aparelho.
- **Custo e acesso:** sem conta paga nem chave, quem clonar o repositório consegue rodar o app.
- **Coerência:** todo o pipeline passaria a usar IA aberta.

Só faz sentido trocar se o modelo aberto transcrever bem **o tipo de fala que o app recebe**: pessoas idosas contando histórias, em português do Brasil, com hesitações, sotaques regionais e gravações caseiras. Os rankings públicos medem outra coisa, como leitura em voz alta, notícias e audiolivros, e quase sempre em inglês. Estudos mostram que esses modelos erram mais com falantes idosos e com certos sotaques, e é exatamente isso que precisamos saber antes de decidir.

## O que medimos

| Medida | O que responde | Por que importa no app |
|---|---|---|
| **WER** (taxa de erro de palavras) | Que fração das palavras saiu errada, omitida ou inventada? | É a medida padrão da área. Cada erro é uma correção a mais para a autora ou um erro que passa para o livro. |
| **CER** (taxa de erro de caracteres) | Quanto do texto saiu errado, letra a letra? | Diferencia "quase certo" (acento, plural) de "palavra trocada". |
| **Substituições, omissões e inserções** | Que tipo de erro o modelo comete? | Omissão apaga um trecho da história. Inserção põe palavras que ela não disse, o que é pior para a fidelidade. |
| **Alucinações** | Em quantos trechos o modelo inventou muito texto? | Modelos generativos, como o Whisper, às vezes "completam" o áudio com frases que ninguém disse. Num livro de memórias, isso é grave. |
| **Saídas vazias** | Em quantos trechos o modelo não devolveu nada? | Um trecho perdido sem aviso. |
| **WER por faixa etária, gênero e qualidade do áudio** | O modelo erra mais com algum grupo? | As autoras são idosas. Um modelo bom na média pode ser ruim justamente para elas. |
| **Calibração da confiança** (AUROC, precisão e revocação no limiar do app) | Quando o modelo diz que está inseguro, ele está mesmo errando? | O app marca com `[?]` as palavras de baixa confiança para a autora corrigir (RF3 mínimo). Sem uma confiança que funcione, essa ajuda some. |
| **RTFx** (velocidade) e **memória de pico** | Quanto tempo e memória a transcrição pede? | O modelo precisa caber no celular ao lado do Gemma (um modelo carregado por vez, piso de 8 GB). No computador, o número só serve para comparar os modelos entre si. O tempo real é medido depois, no S24. |

O WER pode passar de 100%, porque inserções também contam. Entre os modelos, "menor é melhor". Não existe um WER "aceitável" universal: o que decide é a comparação com o Scribe e o custo de correção para a autora.

## Os dados

Usamos o **CORAA-MuPe-ASR** (NILC/USP, COLING 2025): entrevistas de história de vida em português do Brasil, com fala espontânea e transcrição feita por pessoas. É o mais próximo do uso do app que existe em dado público: gente contando a própria vida, com idade, gênero, estado de origem e qualidade do áudio anotados.

- **Split de teste**, na revisão fixa registrada em `benchmark/asr/config.json`. Usar só o teste garante que nenhum modelo que treinou com o CORAA-MuPe (como o `distil-whisper-coraa-mupe-asr`) seja avaliado com dados que já viu.
- **Só a fala de quem conta a história** (`speaker_type = R`), sem as falas de quem entrevista.
- **Grupo-alvo:** entrevistados com 60 anos ou mais. **Grupo de controle:** entrevistados com menos de 60. O controle mostra quanto da dificuldade vem da idade e quanto vem do resto (assunto, gravação, sotaque).
- **O mesmo número de trechos por pessoa** (30), sorteados com semente fixa, para que ninguém pese mais no resultado só por ter falado mais.
- **Trechos fora da amostra:** os com menos de 1 s, e os com partes inaudíveis (`( )`) ou fala sobreposta (`< >`), porque neles a referência está incompleta e o erro seria do gabarito, não do modelo.

O dataset não declara licença. Por isso o uso é só local: os áudios e as transcrições ficam fora do repositório (em `GM_BENCH_DIR`, padrão `~/granny-bench`), e o repositório guarda só o código e os números agregados. Nenhum trecho de texto da amostra entra nos resultados.

## Como medimos

A comparação segue as práticas atuais de avaliação de modelos de fala e de IA generativa.

1. **Tudo fixado e registrado.** Os modelos e o dataset são baixados por revisão exata (hash do commit no Hugging Face). As dependências estão fixadas em `requirements.txt`. A amostra é sorteada com semente fixa e tem um hash do manifesto. O relatório traz o commit do código, a máquina e a versão do runtime. Mesma entrada, mesmo resultado.
2. **Uma normalização só, igual para referência e hipótese**, como no Open ASR Leaderboard da Hugging Face e no normalizador do Whisper. A normalização põe tudo em caixa baixa, tira a pontuação e as anotações como "(risos)", escreve os números por extenso e remove hesitações ("ãh", "hum"). Também trata as **variantes de registro**: as referências do CORAA-MuPe escrevem "para" onde a pessoa disse "pra", e "está" onde disse "tá". Sem esse ajuste, um modelo que transcreve fielmente a fala seria punido. A lista está em `normalizacao.py` e tem testes.
3. **WER agregado**, não a média dos trechos: soma dos erros dividida pela soma das palavras. Assim, trechos curtos não distorcem o número.
4. **Intervalo de confiança de 95% por bootstrap por entrevista** (Bisani e Ney, 2004). As frases de uma mesma pessoa não são independentes. Quem fala é a unidade. Por isso reamostramos entrevistas, não frases, 2.000 vezes. Com poucas pessoas, o intervalo fica largo, e é bom que fique: mostra o quanto o número pode mudar com outra amostra. Grupos com menos de 3 entrevistas aparecem sem intervalo.
5. **Comparação pareada entre modelos.** A diferença de WER entre dois modelos é calculada nas mesmas entrevistas reamostradas. Se o intervalo da diferença não cruza o zero, um modelo é melhor de fato. Se cruza, é empate.
6. **Análise por grupo**, como no artigo do próprio CORAA-MuPe e nos estudos de viés em reconhecimento de fala (Koenecke et al., 2020): faixa etária, gênero e qualidade do áudio.
7. **Alucinações medidas à parte** (Koenecke et al., 2024, "Careless Whisper"). Contamos um trecho como alucinação quando a hipótese tem mais que o dobro das palavras da referência, com no mínimo 4 a mais. O relatório também mostra o **WER sem esses trechos**. Cada repetição que só para no teto de 224 tokens soma centenas de inserções e domina o WER do Whisper. O Whisper original e o whisper.cpp detectam essas repetições (pela taxa de compressão do texto) e decodificam de novo com outra temperatura. O decodificador guloso do sherpa-onnx não faz isso. A coluna separa esse efeito do decodificador da qualidade do modelo no resto da fala. O WER completo continua sendo o número principal, porque a alucinação é um erro real.
8. **Calibração da confiança.** Juntamos os tokens em palavras e somamos os log-probs. Cada palavra da hipótese é alinhada à referência e marcada como certa ou errada. Medimos a AUROC (a confiança separa certas de erradas?) e, para vários limiares, incluindo o do app (−0,5), quantas palavras seriam marcadas com `[?]` (precisão e revocação).
9. **As mesmas condições para todos:** um trecho por vez, como no app. O mesmo runtime (sherpa-onnx, que também roda no Android), modelos quantizados em int8, o mesmo número de threads e só CPU. O tempo conta só a decodificação, e a carga do modelo é registrada à parte.
10. **Whisper sem corte artificial.** Por padrão, o sherpa-onnx para o Whisper em 6 tokens por segundo de áudio. Numa primeira rodada, isso cortou cerca de 7,5% dos trechos de fala rápida, e as frases cortadas viravam omissões. Usamos o teto da decodificação original do Whisper: 224 tokens por trecho (`whisper_max_tokens` em `config.json`). Assim o modelo não é cortado à toa, e as alucinações longas continuam aparecendo na medida.

## Modelos comparados (primeira rodada)

| Modelo | Por que está aqui |
|---|---|
| NVIDIA Parakeet TDT 0.6B v3 | O modelo usado pelo FluidVoice. É aberto (CC-BY-4.0), multilíngue, rápido e dá confiança e tempo por palavra. |
| OpenAI Whisper large-v3-turbo | A referência aberta mais usada em transcrição multilíngue. É a mesma família do `whisper.rn`, já listado no PRD como alternativa. |
| OpenAI Whisper small | Uma opção pequena, que cabe com folga no celular. Mostra quanto se perde ao reduzir o modelo. |

**Próximos candidatos:** o `nilc-nlp/distil-whisper-coraa-mupe-asr`, treinado com o split de treino do mesmo dataset, e o **Scribe v2** como linha de base do app atual. O Scribe só entra quando a licença do dataset permitir enviar os áudios a um serviço externo. Até lá, ele pode ser medido com áudios próprios e autorizados.

## Limitações

- **Os trechos são curtos (até 30 s).** O benchmark não testa a transcrição de áudios longos nem a quebra de parágrafo por pausa, que o app faz com o tempo de cada palavra.
- **Entrevista não é áudio de WhatsApp.** O microfone, a distância e o ruído são diferentes dos áudios que a autora grava no celular. Um teste com áudios reais das autoras, no aparelho, continua necessário.
- **Poucas pessoas.** São 14 entrevistados com 60 anos ou mais. Os intervalos de confiança mostram essa incerteza. Diferenças pequenas não devem ser lidas como definitivas.
- **A idade vem do dataset** (ano da gravação menos o ano de nascimento). Uma entrevista aparece com 110 anos, provavelmente um erro de anotação. Ela fica na faixa "80 ou mais".
- **O Whisper roda sem o fallback de temperatura.** No sherpa-onnx, uma repetição sem fim não é detectada nem refeita, como no Whisper original. Por isso, o WER completo do Whisper reflete também o decodificador, não só o modelo. A comparação justa com o Whisper pede o whisper.cpp.
- **A confiança do Whisper não foi medida.** O sherpa-onnx não devolve a confiança por token desses modelos. O `whisper.cpp` (o motor do `whisper.rn`) devolve, e a medida fica para quando ele for compilado nesta máquina.
- **A velocidade foi medida no computador.** Serve para comparar os modelos entre si. O tempo e a memória que valem para a decisão são medidos no Galaxy S24.
- **A normalização é uma escolha.** Ela pode favorecer ou prejudicar um modelo em casos de fronteira. Por isso é pública, testada e igual para todos.

## Como repetir

Os dados ficam fora do repositório, em `GM_BENCH_DIR` (padrão `~/granny-bench`). O script recusa uma pasta dentro do repositório.

```bash
python3.11 -m venv ~/granny-bench/.venv
~/granny-bench/.venv/bin/pip install -r benchmark/asr/requirements.txt
cd benchmark/asr
~/granny-bench/.venv/bin/python -m pytest -q          # normalização e métricas
~/granny-bench/.venv/bin/python preparar.py           # amostra: metadados + áudio dos trechos sorteados
~/granny-bench/.venv/bin/python transcrever.py parakeet-v3
~/granny-bench/.venv/bin/python transcrever.py whisper-turbo
~/granny-bench/.venv/bin/python transcrever.py whisper-small
~/granny-bench/.venv/bin/python pontuar.py            # escreve os resultados
```

`preparar.py` grava o hash do manifesto em `amostra/resumo.json`. Se ele bater com o do relatório, a amostra é a mesma. `transcrever.py` pode ser interrompido e retomado. Para incluir um modelo novo, acrescente-o em `config.json`, com a revisão exata, e rode as duas últimas etapas.

## Referências

- Leal et al. *MuPe Life Stories Dataset: Spontaneous Speech in Brazilian Portuguese with a Case Study Evaluation on ASR Bias against Speakers Groups and Topic Modeling.* COLING 2025.
- Bisani e Ney. *Bootstrap estimates for confidence intervals in ASR performance evaluation.* ICASSP 2004.
- Koenecke et al. *Racial disparities in automated speech recognition.* PNAS, 2020.
- Koenecke et al. *Careless Whisper: Speech-to-Text Hallucination Harms.* ACM FAccT 2024.
- Hugging Face. *Open ASR Leaderboard* (normalização comum, WER e RTFx).
