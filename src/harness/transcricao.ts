// Resposta do Scribe v2 -> transcricoes/raw/audio-NN.txt (docs/harness-fatia.md, etapa 2),
// e a correção mínima das palavras duvidosas (RF3 mínimo).
import { marcaTempo } from './texto';

export type PalavraScribe = {
  text: string;
  start?: number;
  end?: number;
  type?: 'word' | 'spacing' | 'audio_event' | string;
  logprob?: number;
};

export type Provedor = 'scribe' | 'parakeet';

/** O formato do Scribe; a transcrição no aparelho é convertida para ele. */
export type RespostaScribe = {
  /** Ausente nas transcrições do Scribe (inclusive as já guardadas). */
  provedor?: Provedor;
  language_code?: string;
  text?: string;
  words?: PalavraScribe[];
};

/** Pausa (s) que abre um parágrafo novo. */
export const PAUSA_PARAGRAFO = 1.5;
/**
 * Palavras do Scribe com logprob abaixo disto viram [?palavra] (probabilidade < ~82%). O limiar
 * é do provedor: o mesmo valor marca o dobro de palavras no Parakeet. Escolhido no benchmark
 * (docs/benchmark-transcricao-resultados.md, Scribe com idioma fixo, pessoas com 60 anos ou mais):
 * marca cerca de 1 palavra em 10, e 6 em cada 10 marcadas estão erradas, com 42% dos erros
 * marcados (23% com o -0,5 anterior). No S24, um nome próprio errado ("Meping" por "Mappin")
 * veio com -0,66.
 */
export const LIMIAR_DUVIDA_SCRIBE = -0.2;
/** No Parakeet, o benchmark marcou 12% das palavras com -0,5 (53% delas erradas). */
export const LIMIAR_DUVIDA_PARAKEET = -0.5;
const PALAVRAS_POR_PARAGRAFO = 120;

/** Um trecho entre pausas, como o módulo nativo devolve (modules/parakeet). Tempos em segundos. */
export type TrechoParakeet = {
  inicio: number;
  fim: number;
  tokens: string[];
  /** Início de cada token, a partir do começo do trecho. */
  tempos: number[];
  logprobs: number[];
};

const SO_PONTUACAO = /^[\p{P}\s]+$/u;

/**
 * Junta os tokens em palavras (espaço inicial abre palavra). O log-prob da palavra é a soma
 * dos tokens dela, sem a pontuação, como no benchmark (benchmark/asr/pontuar.py).
 */
export function respostaDoParakeet(trechos: TrechoParakeet[]): RespostaScribe {
  const words: PalavraScribe[] = [];
  for (const t of trechos) {
    let atual: PalavraScribe | null = null;
    t.tokens.forEach((token, i) => {
      const momento = t.inicio + (t.tempos[i] ?? 0);
      const lp = SO_PONTUACAO.test(token) ? 0 : (t.logprobs[i] ?? 0);
      if (atual === null || /^[ ▁]/.test(token)) {
        const texto = token.replace(/^[ ▁]+/, '');
        if (words.length > 0) words.push({ text: ' ', type: 'spacing' });
        atual = { text: texto, start: momento, end: momento, type: 'word', logprob: lp };
        words.push(atual);
      } else {
        atual.text += token;
        atual.logprob = (atual.logprob ?? 0) + lp;
      }
      atual.end = Math.min(t.fim, momento + 0.08);
    });
  }
  return { provedor: 'parakeet', words };
}

export type Paragrafo = { inicio: number; texto: string };

export function paragrafosDoScribe(resp: RespostaScribe): Paragrafo[] {
  type Aberto = { inicio: number; partes: string[]; palavras: number };
  const paragrafos: Paragrafo[] = [];
  const abertos: Aberto[] = [];
  let fimAnterior: number | null = null;
  const limiar = resp.provedor === 'parakeet' ? LIMIAR_DUVIDA_PARAKEET : LIMIAR_DUVIDA_SCRIBE;

  for (const p of resp.words ?? []) {
    const atual: Aberto | undefined = abertos[abertos.length - 1];
    if (p.type === 'spacing') {
      atual?.partes.push(' ');
      continue;
    }
    const inicio: number = p.start ?? fimAnterior ?? 0;
    const pausa = fimAnterior !== null && inicio - fimAnterior >= PAUSA_PARAGRAFO;
    const longo =
      atual !== undefined &&
      atual.palavras >= PALAVRAS_POR_PARAGRAFO &&
      /[.!?…]$/.test(atual.partes.join('').trim());
    let destino = atual;
    if (destino === undefined || pausa || longo) {
      destino = { inicio, partes: [], palavras: 0 };
      abertos.push(destino);
    }
    const duvidosa = p.type !== 'audio_event' && p.logprob !== undefined && p.logprob < limiar;
    destino.partes.push(duvidosa ? `[?${p.text}]` : p.text);
    destino.palavras += 1;
    fimAnterior = p.end ?? inicio;
  }

  for (const a of abertos) {
    const texto = a.partes.join('').replace(/\s+/g, ' ').trim();
    if (texto) paragrafos.push({ inicio: a.inicio, texto });
  }
  if (paragrafos.length === 0 && resp.text?.trim()) {
    paragrafos.push({ inicio: 0, texto: resp.text.trim() });
  }
  return paragrafos;
}

export function paragrafosParaTexto(paragrafos: Paragrafo[]): string {
  return paragrafos.map((p) => `[${marcaTempo(p.inicio)}] ${p.texto}`).join('\n\n') + '\n';
}

/** Lê "[mm:ss] texto" separados por linha em branco. */
export function lerParagrafos(texto: string): { marca: string; texto: string }[] {
  return texto
    .split(/\n\s*\n/)
    .map((b) => b.trim())
    .filter(Boolean)
    .map((b) => {
      const m = /^\[(\d{1,2}:\d{2}(?::\d{2})?)\]\s*([\s\S]*)$/.exec(b);
      return m ? { marca: m[1], texto: m[2].trim() } : { marca: '', texto: b };
    });
}

const DUVIDA = /\[\?([^\]]*)\]/g;

export type Duvida = { indice: number; palavra: string; paragrafo: number };

export function listarDuvidas(texto: string): Duvida[] {
  const duvidas: Duvida[] = [];
  lerParagrafos(texto).forEach((p, paragrafo) => {
    for (const m of p.texto.matchAll(DUVIDA)) {
      duvidas.push({ indice: duvidas.length, palavra: m[1], paragrafo });
    }
  });
  return duvidas;
}

/** Troca a n-ésima marca [?...] pela palavra corrigida. As outras marcas ficam. */
export function corrigirDuvida(texto: string, indice: number, correcao: string): string {
  let n = -1;
  return texto.replace(DUVIDA, (marca) => {
    n += 1;
    return n === indice ? correcao.trim() : marca;
  });
}
