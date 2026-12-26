package expo.modules.parakeet

import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.modules.ModuleDefinition

object Nativo {
  init {
    System.loadLibrary("onnxruntime")
    System.loadLibrary("sherpa-onnx-c-api")
    System.loadLibrary("parakeet")
  }

  external fun transcrever(amostras: FloatArray, pastaModelo: String, threads: Int): ByteArray?
}

class ParakeetModule : Module() {
  override fun definition() = ModuleDefinition {
    Name("Parakeet")

    // Roda fora da thread de interface. Devolve o JSON dos trechos (ver parakeet.c).
    AsyncFunction("transcrever") { caminhoAudio: String, pastaModelo: String ->
      val json = Nativo.transcrever(Audio.ler(caminhoAudio), pastaModelo, 4)
        ?: throw IllegalStateException("Não consegui carregar o modelo de transcrição.")
      String(json, Charsets.UTF_8)
    }
  }
}
