# Decisões

Registro de decisões do projeto: data, decisão, motivo e seção do PRD afetada.

## 2026-10-04: maestro fora do recorte do desafio

- **Decisão:** o maestro (RF11) fica fora do recorte, em tela e em código. Na fatia vertical, a ordem das etapas é um runner determinístico em TypeScript, sem agente orquestrador. A voz da ghost writer aparece só nas notas e perguntas que o redator de capítulos devolve.
- **Motivo:** prazo do desafio. A fatia vertical precisa de uma ordem fixa de etapas, não de um orquestrador conversacional.
- **PRD afetado:** RF11 (tabela de requisitos), a descrição do maestro na jornada ("o maestro acompanha todas") e o marco 4 ("Telas e ciclo por capítulo"), que inclui o maestro. A decisão "O maestro é uma camada transversal" continua valendo para o produto, só não entra no prazo.

## 2026-10-04: varredura de segredos com gitleaks

- **Decisão:** gitleaks (v8.30.1) roda antes de cada commit por um hook versionado em `.githooks/pre-commit` (ativado com `git config core.hooksPath .githooks`) e de novo no GitHub Actions a cada push. O hook também recusa áudios, vídeos, modelos, chaves de assinatura e as pastas de dados do livro, mesmo com `git add -f`. O `.gitleaks.toml` soma às regras padrão uma regra específica para chaves da ElevenLabs (`sk_` + 48 hex), que as regras padrão só pegam pela regra genérica.
- **Motivo:** regra 5 do repositório público. Hook versionado, sem depender do Node, porque o app ainda não existe. O CI cobre quem clonar sem ativar o hook.
- **PRD afetado:** nenhum (cumpre "Regras do repositório público", item 5).

## 2026-10-04: vídeos fora do Git

- **Decisão:** `.gitignore` passa a bloquear `*.mp4`, `*.mov`, `*.webm` e `*.mkv`.
- **Motivo:** o vídeo de demonstração pode ter voz real. Ele é publicado na DEV ou no YouTube, não no repositório.
- **PRD afetado:** nenhum.

## 2026-10-04: DevRelay fora do repositório, por enquanto

- **Decisão:** `.claude/`, `.devrelay/` e `.mcp.json` ficam no `.gitignore` e o trabalho segue sem o DevRelay.
- **Motivo:** escolha da autora do projeto. Decisão provisória: pode voltar, e aí basta tirar essas três linhas do `.gitignore` (a credencial em `.devrelay/home/` continua bloqueada).
- **PRD afetado:** nenhum.

## 2026-10-04: esqueleto do app

- **Decisão:** Expo SDK 57 (React Native 0.86, New Architecture), template `blank-typescript`, com `expo-dev-client`, `expo-secure-store`, `expo-build-properties` e `llama.rn` fixado em `0.13.0-rc.6` (a tag `latest` no npm é esse release candidate; versão exata para builds reproduzíveis). Pacote Android `com.paulaksm.grannymemories`. Projeto EAS `@pksm/granny-memories` (`1a101ff8-8296-4094-8325-656d80de9973`); o primeiro, criado por engano na org `backpackexpo`, foi descartado. Keystore gerada e guardada pelo EAS (nunca no repositório). Perfil `development` gera APK de distribuição interna.
- **Motivo:** o llama.rn exige New Architecture e código nativo, então precisa de development build. Build na nuvem pelo EAS para não instalar Android SDK e NDK nesta máquina.
- **PRD afetado:** nenhum (segue "Arquitetura").

## 2026-10-04: perfil de voz mínimo entra no recorte

- **Decisão:** o analista de voz entra na fatia vertical, em versão mínima. O perfil combina estatísticas calculadas por código, trechos reais da autora como exemplos e no máximo 3 traços descritos pelo modelo. A autora aprova cada traço, e o redator de capítulos usa só os aprovados. As telas mínimas seguem o protótipo do Claude Design: escolher ou gravar um áudio, transcrever, aprovar o perfil de voz, ver as ideias e ler o capítulo com os IDs de origem.
- **Motivo:** sem perfil de voz, o capítulo não sai "na voz dela", que é a promessa central do app. Limitar a 3 traços e apoiar o resto em código reduz o peso sobre o modelo local pequeno.
- **PRD afetado:** "Contexto", parágrafo "Recorte para o prazo" (acrescentar RF6 em versão mínima); RF6 (o critério completo, com traços sem limite e guia de voz, continua sendo o do produto).

## 2026-10-04: build só para arm64-v8a

- **Decisão:** `expo-build-properties` com `android.buildArchs: ["arm64-v8a"]`.
- **Motivo:** o primeiro development build compilou o llama.cpp para 4 arquiteturas, gerou um APK de 278 MB e bateu o limite de 45 min do plano gratuito do EAS (terminou como CANCELED, mas com o APK completo). Os Samsung S24 e S25 são arm64; as outras arquiteturas só servem a emuladores.
- **PRD afetado:** nenhum (Arquitetura, linha "Aplicativo").

## 2026-10-04: harness da fatia aprovado

- **Decisão:** aprovado `docs/harness-fatia.md`. Pontos principais: o modelo responde em JSON imposto por esquema e o código escreve os arquivos nos formatos dos prompts; limpeza por parágrafo, com a verificação nova `limpeza` (nenhuma palavra que não esteja no bruto); traços de voz em linhas `[ ]`/`[x]`/`[-]` com evidência literal conferida por código; uma nova tentativa automática por verificação falha, depois erro na tela; demonstração com 2 a 3 áudios curtos. Exceção à regra de portagem: só `atomos` e `rastreio` e seus 10 testes entram no prazo.
- **Motivo:** modelo pequeno erra formatos; o que dá para calcular por código sai do modelo. A exceção dos testes cabe no prazo sem perder a verificação do que a fatia usa.
- **PRD afetado:** Harness (saída estruturada e verificação `limpeza`), RF6 (perfil mínimo).

## 2026-10-04: modelo local Gemma 4 E2B

- **Decisão:** Gemma 4 E2B instruct, GGUF Q4_K_M (cerca de 3,1 GB), nos dois aparelhos, baixado do Hugging Face na primeira abertura. E4B (cerca de 5 GB) só como opção futura para o redator no S25. Contexto inicial de 8192 tokens; temperaturas iniciais: limpeza 0,1, extrator 0,2, analista 0,3, redator 0,6.
- **Motivo:** cabe com folga no piso de 8 GB; licença Apache 2.0, sem cadastro; há uso documentado com o llama.rn; habilita a categoria Gemma do desafio. O E4B com contexto e app passaria de 6 GB.
- **PRD afetado:** Arquitetura (linha "Modelo local"); Decisões em aberto ("Qual modelo local usar" e "O llama.rn oferece saída estruturada").

## 2026-10-04: telas seguem o protótipo do Claude Design

- **Decisão:** as telas seguem o protótipo completo do handoff (`design/design_handoff_granny_memories/`, protótipo 2a e tela de voz): Meus livros (vários livros e rascunhos sem livro), Livro (linha do tempo, capítulos com ordem por setas, exclusão), Transcrição, Seu jeito de contar, Ideias, Capítulo, Prévia do livro e Configuração, com as folhas e os estados. Ajustes em relação ao handoff:
  - **Correção mínima da transcrição (RF3 mínimo):** palavras de baixa confiança do Scribe aparecem como `[?]`; a autora toca e corrige. A transcrição bruta original continua imutável; a correção fica numa camada separada e a limpeza roda sobre o texto corrigido.
  - **Só traços aprovados** ("Isso sou eu") entram na escrita. "Usar meu jeito de contar" fica desativado até ela decidir todos os traços (o handoff usava os não decididos).
  - **Processos longos com o app aberto:** o texto passa a pedir que o app fique aberto; não há execução com o app fechado na fatia.
  - **Rede:** sem fila automática; o áudio fica "Na fila" e o botão "Tentar agora" reenvia.
  - **Ghost writer:** o botão de balão fica escondido (maestro fora do recorte).
  - **Tamanho do modelo:** o valor real do Gemma 4 E2B Q4_K_M (cerca de 3,1 GB), não 1,9 GB.
  - **Fora:** editar o capítulo e responder lacunas virando passagem ("Sua resposta"). As lacunas aparecem como perguntas. "Aprovar capítulo" só muda o status.
  - **Gravar e escolher arquivo:** sem tela no protótipo; versão simples com os tokens do design.
- **Motivo:** escolha da autora do projeto, ciente do risco de prazo. Para proteger a entrega, a ordem de trabalho é harness e fluxo de um áudio até o capítulo primeiro; livros, ordem, exclusão e prévia depois.
- **PRD afetado:** Escopo, "Fora do MVP" ("Mais de um livro por autora" passa a estar dentro, ao menos na interface); Jornada (telas); RF3 em versão mínima; RF6 (aprovação por traço).

## 2026-10-04: teste técnico no S24 (Gemma 4 E2B)

- **Resultado:** no Galaxy S24 (SM-S921B, Exynos 2400, Android 16, 7,4 GB de RAM), o llama.rn enxerga só a CPU. O Gemma 4 E2B Q4_K_M carregou em 4,8 s; o app chegou a 2,9 GB de memória (PSS) sem ser fechado. Leitura do prompt: 42 a 59 tokens/s; geração: 11 a 12,5 tokens/s. A limpeza de um parágrafo sintético levou 21 s e passou na verificação `limpeza`; o extrator levou 26 s e devolveu JSON válido no esquema, com trecho literal exato. Estimativa para um áudio de 5 min: de 6 a 8 min do áudio ao capítulo.
- **Observação de qualidade:** o resumo de uma ideia trocou "a gente" por "a família", palavra que ela não usou. O resumo não passa por verificação literal; a tela mostra o trecho original ao lado.
- **Decisão:** manter o Gemma 4 E2B, só CPU no S24, e seguir com as telas. Falta medir no S25.
- **PRD afetado:** Requisitos não funcionais (tempo de redação e memória, antes "a definir"); Plano e marcos, marco 1 (teste técnico) cumprido no S24.

## 2026-10-04: entrega validada só no S24

- **Decisão:** a medição no S25 fica fora da entrega do desafio. O app é validado e demonstrado no Galaxy S24.
- **Motivo:** prazo. O S24 (Exynos, só CPU, 7,4 GB) é o caso mais difícil dos dois; o S25 deve ir igual ou melhor.
- **PRD afetado:** Qualidade e métricas, teste "Desempenho" (S25 pendente).

## 2026-10-04: teste ponta a ponta no S24 e ajustes

- **Resultado:** no Galaxy S24, com um áudio de voz sintética (26 s), o app fez o fluxo inteiro: escolher o áudio, transcrever (Scribe v2), limpar, separar ideias, perfil de voz (cerca de 2 min 35 s), aprovar traços e escrever o capítulo (cerca de 1 min 20 s), com cada parágrafo rastreado e a aprovação do capítulo.
- **Correções feitas no teste:**
  - o fetch do Expo SDK 57 não aceita `{ uri, name, type }` em FormData; o áudio vai como `File` do expo-file-system (que é um `Blob`);
  - a importação disparava duas transcrições; agora a tela de carregamento é a única que transcreve;
  - o Android fechou o app por falta de memória numa segunda rodada; o modelo agora é liberado ao fim de cada tarefa longa, e qualquer contexto esquecido é solto antes de carregar;
  - prompts: traços de voz sobre o jeito de contar (não o assunto), resumos em primeira pessoa e com as palavras dela, e o redator recebe só os trechos literais (antes herdava "pois" dos resumos).
- **Limites observados:** o Gemma 4 E2B ainda escreve traços em terceira pessoa ("A autora…") e às vezes um traço sobre o assunto; a autora recusa esses na tela. Os resumos das ideias às vezes acrescentam "pois".
- **PRD afetado:** Qualidade e métricas, teste "Escrita" (primeira medição) e "Desempenho" (S24).

## 2026-12-06: áudio real em testes locais

- **Decisão:** a regra de usar só dados sintéticos vale para o que é commitado (fixtures, exemplos, demo). Testes locais e no aparelho podem usar áudio real, de autoras ou público com licença que permita o uso, guardado fora do repositório. A documentação registra só as medidas (erros, tempo, memória), nunca o conteúdo.
- **Motivo:** a regra estrita era para a demo do desafio. O app é feito para pessoas reais, e avaliar a transcrição (por exemplo, Parakeet ou Whisper no lugar do Scribe) pede voz idosa real, que a voz sintética não representa.
- **PRD afetado:** Contexto, "Regras do repositório público", item 3.

## 2026-12-07: benchmark de transcrição, primeira rodada

- **Resultado:** no CORAA-MuPe (900 trechos, 30 entrevistas; 14 pessoas com 60 anos ou mais), o Parakeet TDT 0.6B v3 teve WER de 21,3% no grupo 60+ (13,1% no controle), sem alucinações e com confiança útil para o `[?]` (AUROC 0,87). O Whisper small teve 62,1% e o large-v3-turbo, 77,4%. Quase todo o erro do Whisper vem de 13 a 15 trechos em que ele repete texto até o teto de 224 tokens. Sem esses trechos, o turbo fica em 22,0%, empatado com o Parakeet, e o small em 36,0%. Números completos em `docs/benchmark-transcricao-resultados.md`.
- **Decisão:** o relatório mostra o WER completo como número principal e, ao lado, o WER sem os trechos alucinados. O Whisper não é dado como pior que o Parakeet até ser medido com o whisper.cpp, que detecta essas repetições e decodifica de novo, como o Whisper original.
- **Motivo:** o sherpa-onnx decodifica o Whisper sem o fallback de temperatura. Parte da diferença vem do decodificador, não do modelo. Esconder as alucinações também seria injusto, porque elas são erros reais e graves num livro de memórias.
- **Correção no script:** o BPE do Whisper pode partir um caractere acentuado entre dois tokens, e o sherpa-onnx falhava ao convertê-los. Esses trechos ficam sem a lista de tokens, que o Whisper não usa (ele não dá log-probs no sherpa-onnx). O texto não muda.
- **Próximos passos:** medir o Whisper pelo whisper.cpp (precisa liberar o clone e a compilação) e o Scribe v2 com áudios autorizados. A troca do Scribe ainda não está decidida.
- **PRD afetado:** nenhum por enquanto. Se a troca for aprovada: Arquitetura (tabela de tecnologias, "Transcrição"), RF2 e a questão em aberto sobre o `whisper.rn`.

## 2026-12-20: Scribe v2 e whisper.cpp no benchmark de transcrição

- **Decisão:** os 900 trechos do CORAA-MuPe são enviados ao Scribe v2 (API da ElevenLabs), com os mesmos parâmetros do app. Isso revê a decisão de 2026-12-07 de não mandar esses áudios ao Scribe. O Whisper também é medido pelo whisper.cpp (q8_0, com fallback de temperatura), ao lado da rodada no sherpa-onnx.
- **Motivo:** o Scribe é a linha de base do app, e só nos mesmos trechos a comparação tem intervalo de confiança. Antes do envio, a autora desligou na conta da ElevenLabs a opção de usar os dados do workspace para treinar modelos. A licença do dataset continua sem declaração; o repositório segue publicando só números.
- **Resultado (pessoas com 60 anos ou mais):** Scribe v2 com idioma fixo 19,1%, Parakeet 21,3%, Scribe com idioma automático 21,5%, Whisper small no whisper.cpp 34,3% (62,1% no sherpa-onnx). Com o fallback do whisper.cpp, o Whisper small não alucinou nenhuma vez. O Scribe com idioma fixo erra menos que o Parakeet por 2,2 p.p. (IC de 0,0 a 4,4), no limite do acaso. O turbo no whisper.cpp ficou pendente (73 de 900 trechos): cerca de 50 s por trecho nesta máquina, e o resultado do small indica que ele ficaria perto dos 22,0% sem alucinações do sherpa-onnx. A troca do Scribe continua sem decisão.
- **Canary 1B v2 (NVIDIA), fora:** aceita idioma fixo, mas não há versão para o sherpa-onnx (o runtime do app), e a única conversão ONNX de terceiros gerou saídas vazias ou repetidas. Com 1 bilhão de parâmetros, também pesaria mais no aparelho que o Parakeet. O benchmark fica com o que pode rodar no celular ou com o que o app já usa.
- **Custo:** no teste com 59 s de áudio sintético, cerca de 9 créditos. A conta está em "Pay as you go", sem forma de pagamento: os 1,03 h da amostra cabem nos créditos.
- **PRD afetado:** nenhum. Se a troca do Scribe for aprovada: Arquitetura (tabela de tecnologias, "Transcrição"), RF2 e a questão em aberto sobre o `whisper.rn`.

## 2026-12-20: idioma principal fixo na transcrição

- **Decisão:** cada livro tem um idioma principal (padrão: português), que o app passa ao provedor de transcrição. O Scribe deixa de detectar o idioma sozinho. Estrangeirismos soltos continuam aceitos.
- **Motivo:** no benchmark, com detecção automática (a configuração atual do app), o Scribe v2 tomou por outro idioma 17% dos trechos de pessoas com 60 anos ou mais (6% no controle), quase todos curtos, e errou 92% das palavras neles. Nos trechos em que acertou o idioma, errou menos que o Parakeet (15,4% contra 19,2%). O idioma da autora já é conhecido no início, então não precisa ser adivinhado. O efeito do idioma fixo está sendo medido (`scribe-v2-pt`).
- **Fora desta decisão:** a mudança no código do app (`src/servicos/scribe.ts` e a configuração do livro).
- **PRD afetado:** RF2, Arquitetura ("Transcrição"), Riscos ("Transcrição fraca com mistura de idiomas ou ruído") e a questão em aberto sobre trechos em outros idiomas. Já atualizados.

## 2026-12-21: limiar de [?] do Scribe em −0,2

- **Decisão:** o Scribe marca com `[?]` as palavras com log-prob abaixo de −0,2 (antes, −0,5). O limiar é do provedor de transcrição: o mesmo valor marca o dobro de palavras no Parakeet. O app passa a mandar o idioma principal do livro (`language_code`, padrão `por`) ao Scribe.
- **Motivo:** no benchmark (Scribe com idioma fixo, pessoas com 60 anos ou mais), o −0,5 marcava só 23% das palavras erradas. O −0,2 marca cerca de 1 palavra em 10, e 6 em cada 10 marcadas estão erradas, com 42% dos erros marcados. Limiares mais sensíveis marcam mais erros, mas também muitas palavras certas: com −0,05, seriam 19 palavras em 100 e 60% dos erros. As omissões nunca recebem `[?]`, porque não há palavra onde pôr a marca. A revisão da autora continua necessária.
- **Escolha do idioma:** a autora escolhe o idioma na tela do livro, entre português (padrão), espanhol, italiano, inglês, francês, alemão e japonês. Vale para os próximos áudios: as transcrições já feitas não mudam. Os agentes continuam escrevendo em português.
- **A conferir:** o limiar em áudios reais e longos das autoras (os trechos do benchmark têm até 30 s). A faixa de `qualidade` do cabeçalho da transcrição limpa (acima de 3% de `[?]`: média; acima de 8%: baixa) foi pensada para o limiar antigo e tende a cair mais vezes para "média" ou "baixa" quando a autora aceita as marcas sem corrigir.
- **PRD afetado:** RF3 (limiar por provedor, a partir do benchmark). Já atualizado.

## 2026-12-25: faixas de qualidade da transcrição

- **Decisão:** a `qualidade` do cabeçalho passa a ser "média" acima de 8% de palavras com `[?]` e "baixa" acima de 15% (antes, 3% e 8%). Os cortes valem para o Scribe com limiar −0,2.
- **Motivo:** no benchmark (Scribe com idioma fixo, 30 entrevistas), a proporção de `[?]` por entrevista acompanha o erro real (correlação de 0,95), mas com os cortes antigos nenhuma das 14 entrevistas de pessoas com 60 anos ou mais saía como "boa". Com os novos, são 5 boas (WER de 12% a 17%), 6 médias (15% a 22%) e 3 baixas (25% a 39%).
- **Limite:** os cortes foram escolhidos nos mesmos dados em que são descritos, com entrevistas de cerca de 2 minutos. Falta conferir em áudios reais das autoras. Outro provedor de transcrição pede outros cortes.
- **PRD afetado:** nenhum (o PRD não fixa os valores).

## 2026-12-25: escuta cega de trechos discordantes

- **Resultado:** a autora ouviu 12 trechos curtos de pessoas com 60 anos ou mais, escolhidos por haver discordância, e apontou a versão mais fiel entre a referência do corpus, o Scribe e o Parakeet, sem saber qual era qual. Escolheu a referência em 6, o Scribe em 4, o Parakeet em 1 e nenhuma em 1. Comparando os dois modelos com o que ela ouviu, o Scribe ficou mais perto em 7 trechos, o Parakeet em 2, e houve empate em 3.
- **Leitura:** a referência é confiável na maior parte, mas às vezes arruma a fala ou pula palavras, o que conta como erro dos modelos. A amostra é pequena e escolhida pela discordância: não serve para recalcular o WER.
- **PRD afetado:** nenhum.

## 2026-12-25: Parakeet como transcrição sem internet (proposta, em teste)

- **Proposta:** sem conexão, o app oferece à autora transcrever no aparelho com o Parakeet TDT v3 ou esperar a internet. O Scribe continua sendo o padrão. Uma transcrição feita no aparelho pode ser refeita com o Scribe, sem sobrescrever a original. O `[?]` do Parakeet usaria o limiar −0,5.
- **Motivo:** com o Gemma já local, o caminho do áudio ao capítulo funcionaria sem internet.
- **Antes de aprovar:** teste técnico no S24, com áudio sintético de 5 minutos, medindo tempo e memória.
- **PRD afetado, se aprovada:** RF2, Arquitetura ("Transcrição") e a questão em aberto sobre o `whisper.rn`.

## 2026-12-25: teste técnico do Parakeet no S24

- **Resultado:** no Galaxy S24, só CPU, 4 threads, fora do app (sherpa-onnx 2.0.4 pela linha de comando, com corte nas pausas pelo Silero VAD), o Parakeet TDT v3 int8 transcreveu um áudio sintético de 5 minutos em 26 s, contando a carga do modelo, com pico de 1,1 GB de memória residente. A temperatura da bateria subiu 0,4 °C. Uma única rodada.
- **Leitura:** tempo e memória não são obstáculo. O Gemma 4 chega a 2,9 GB no app, e os dois não precisam ficar carregados juntos.
- **Falta:** integrar ao app (biblioteca nativa do sherpa-onnx, que precisa conviver com a do llama.rn, e download do modelo, cerca de 670 MB) e medir dentro dele. O gasto de bateria não foi medido: o teste é curto demais.
- **PRD afetado:** nenhum até a proposta ser aprovada.

## 2026-12-25: Parakeet aprovado para transcrição sem internet

- **Decisão:** a autora aprovou o Parakeet TDT v3 como opção no aparelho quando não há conexão, nos termos da proposta deste dia. O Scribe continua sendo o padrão.
- **Motivo:** o teste no S24 mostrou que tempo e memória não são obstáculo, e o app passa a funcionar inteiro sem internet.
- **Ainda não implementado:** integração do sherpa-onnx ao app.
- **PRD afetado:** Princípios (offline), RF2, Arquitetura (tabela de tecnologias), tabela de privacidade, Requisitos não funcionais e Questões em aberto. Já atualizados.

## 2026-12-25: como o Parakeet entra no app

- **Decisão:** módulo nativo próprio e pequeno (`modules/parakeet`) sobre a API em C do sherpa-onnx 2.0.4, com as bibliotecas oficiais baixadas no build (versão e hash fixos). O áudio é decodificado pelo MediaCodec do Android. O modelo (cerca de 670 MB) é um download opcional na Configuração. Sem internet, a tela "Sem internet" oferece transcrever no celular; a tela da transcrição oferece refazer pela internet enquanto o áudio não foi processado.
- **Motivo:** as bibliotecas de terceiros para React Native trazem dependências que não usamos (FFmpeg, libarchive, gerenciador de download), e a interface Kotlin oficial não devolve a confiança por palavra, sem a qual não há `[?]`.
- **Convivência com o llama.rn:** a API em C e o ONNX Runtime não dependem da biblioteca C++ que o llama.rn usa, e o módulo é compilado sem STL.
- **Limite conhecido:** o áudio decodificado fica inteiro na memória (cerca de 4 MB por minuto); gravações de muitas dezenas de minutos podem não caber.
- **PRD afetado:** nenhum além do já atualizado.

## 2026-12-25: Parakeet testado dentro do app no S24

- **Resultado:** build de desenvolvimento no S24, com áudio sintético de 24 s. Em modo avião, o app transcreveu com o Parakeet em cerca de 7 s. Depois, com internet, "Refazer pela internet" gravou a transcrição do Scribe sem sobrescrever a original, e o Gemma limpou e extraiu as ideias (cerca de 2 min) no mesmo processo. Sem erros nem fechamento do app. As bibliotecas do sherpa-onnx somam 28,8 MB ao APK.
- **Corrigido no teste:** o erro de uma transcrição aparecia no cartão do download; agora os downloads têm erro próprio. A tela fica ligada durante o download.
- **Observado:** ligar o modo avião interrompe o download, que recomeça o arquivo do início.
- **Falta:** áudio longo dentro do app e pico de memória durante a transcrição no app (medido só fora dele). A versão autônoma (preview, 152 MB) foi instalada no S24 depois; a transcrição sem internet ainda não foi repetida nela.
- **PRD afetado:** Arquitetura (o Parakeet deixa de constar como não implementado). Já atualizado.
