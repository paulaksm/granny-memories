import { requireNativeModule } from 'expo';

/** Caminhos sem "file://". Devolve o JSON de TrechoParakeet[] (src/harness/transcricao.ts). */
export function transcreverNoAparelho(caminhoAudio: string, pastaModelo: string): Promise<string> {
  // Carregado só na hora do uso: os testes e um build antigo não têm o módulo.
  const nativo = requireNativeModule<{ transcrever(a: string, p: string): Promise<string> }>('Parakeet');
  return nativo.transcrever(caminhoAudio, pastaModelo);
}
