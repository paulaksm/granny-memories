// Cliente do ElevenLabs Scribe v2 (PRD, RF2). Único serviço externo: só o áudio sai do
// aparelho. A chave é digitada na Configuração e fica no armazenamento seguro.
import type { RespostaScribe } from '../harness/transcricao';

const URL_SCRIBE = 'https://api.elevenlabs.io/v1/speech-to-text';
export const MODELO_SCRIBE = 'scribe_v2';

/** Um Blob: no app, o File do expo-file-system (o fetch do Expo não aceita { uri, name, type }). */
export type ArquivoAudio = Blob;

export type FalhaScribe = 'sem-chave' | 'chave-invalida' | 'sem-rede' | 'servico';

export class ErroScribe extends Error {
  constructor(
    public tipo: FalhaScribe,
    mensagem: string,
  ) {
    super(mensagem);
  }
}

/**
 * O idioma principal do livro vai em language_code (PRD, RF2). Sem ele, o Scribe detecta o
 * idioma sozinho e, no benchmark, tomou por outro idioma 17% dos trechos curtos de pessoas
 * com 60 anos ou mais (docs/decisoes.md, 2026-12-20). Estrangeirismos soltos continuam saindo.
 */
export async function transcrever(
  arquivo: ArquivoAudio,
  chave: string | null,
  idioma: string,
  nome = 'audio.m4a',
): Promise<RespostaScribe> {
  if (!chave) throw new ErroScribe('sem-chave', 'Falta a chave da ElevenLabs na Configuração.');
  const corpo = new FormData();
  corpo.append('model_id', MODELO_SCRIBE);
  corpo.append('timestamps_granularity', 'word');
  corpo.append('tag_audio_events', 'false');
  corpo.append('language_code', idioma);
  corpo.append('file', arquivo, nome);

  let resposta: Response;
  try {
    resposta = await fetch(URL_SCRIBE, { method: 'POST', headers: { 'xi-api-key': chave }, body: corpo });
  } catch (e) {
    console.warn('[scribe] falha de rede:', String(e));
    throw new ErroScribe('sem-rede', 'Sem internet. O áudio ficou na fila.');
  }
  if (resposta.status === 401) {
    throw new ErroScribe('chave-invalida', 'A chave da ElevenLabs não foi aceita.');
  }
  if (!resposta.ok) {
    const detalhe = (await resposta.text()).slice(0, 300);
    throw new ErroScribe('servico', `Falha na transcrição (HTTP ${resposta.status}): ${detalhe}`);
  }
  return (await resposta.json()) as RespostaScribe;
}
