// O pedido ao Scribe leva o idioma do livro (PRD, RF2). Sem rede: o fetch é simulado.
import { afterEach, describe, expect, jest, test } from '@jest/globals';
import { transcrever } from '../scribe';

describe('pedido ao Scribe', () => {
  const fetchOriginal = global.fetch;
  afterEach(() => {
    global.fetch = fetchOriginal;
  });

  test('manda o idioma principal em language_code', async () => {
    let corpo: FormData | undefined;
    global.fetch = jest.fn(async (_url: unknown, init?: RequestInit) => {
      corpo = init?.body as FormData;
      return new Response(JSON.stringify({ language_code: 'por', words: [] }), { status: 200 });
    }) as typeof fetch;

    await transcrever(new Blob(['x']), 'chave-falsa', 'por');

    expect(corpo?.get('language_code')).toBe('por');
    expect(corpo?.get('model_id')).toBe('scribe_v2');
  });
});
