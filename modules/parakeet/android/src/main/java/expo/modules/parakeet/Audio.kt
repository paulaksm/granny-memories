package expo.modules.parakeet

import android.media.AudioFormat
import android.media.MediaCodec
import android.media.MediaExtractor
import android.media.MediaFormat
import java.nio.ByteOrder

/** Decodifica m4a, mp3, opus, wav etc. para mono, float, 16 kHz. */
object Audio {
  private const val TAXA = 16000
  private const val ESPERA_US = 10_000L

  private class Amostras {
    var dados = FloatArray(TAXA * 60)
    var n = 0
    fun juntar(v: Float) {
      if (n == dados.size) dados = dados.copyOf(n + n / 2)
      dados[n++] = v
    }
    fun pronto() = dados.copyOf(n)
  }

  /** Reamostra em fluxo: cada amostra de saída é a média das de entrada que ela cobre. */
  private class Reamostrador(private val saida: Amostras) {
    var taxa = TAXA
    private var soma = 0f
    private var quantas = 0
    private var fase = 0

    fun entrar(v: Float) {
      soma += v
      quantas++
      fase += TAXA
      while (fase >= taxa) {
        fase -= taxa
        saida.juntar(soma / quantas)
        if (fase < taxa) {
          soma = 0f
          quantas = 0
        }
      }
    }
  }

  fun ler(caminho: String): FloatArray {
    val extrator = MediaExtractor()
    var codec: MediaCodec? = null
    try {
      extrator.setDataSource(caminho)
      val faixa = (0 until extrator.trackCount).firstOrNull {
        extrator.getTrackFormat(it).getString(MediaFormat.KEY_MIME)?.startsWith("audio/") == true
      } ?: throw IllegalStateException("O arquivo não tem áudio.")
      val formato = extrator.getTrackFormat(faixa)
      extrator.selectTrack(faixa)

      val saida = Amostras()
      val reamostrador = Reamostrador(saida)
      reamostrador.taxa = formato.getInteger(MediaFormat.KEY_SAMPLE_RATE)
      var canais = formato.getInteger(MediaFormat.KEY_CHANNEL_COUNT)
      var emFloat = false

      val c = MediaCodec.createDecoderByType(formato.getString(MediaFormat.KEY_MIME)!!)
      codec = c
      c.configure(formato, null, null, 0)
      c.start()

      val info = MediaCodec.BufferInfo()
      var fimEntrada = false
      var fimSaida = false
      while (!fimSaida) {
        if (!fimEntrada) {
          val i = c.dequeueInputBuffer(ESPERA_US)
          if (i >= 0) {
            val n = extrator.readSampleData(c.getInputBuffer(i)!!, 0)
            if (n < 0) {
              c.queueInputBuffer(i, 0, 0, 0, MediaCodec.BUFFER_FLAG_END_OF_STREAM)
              fimEntrada = true
            } else {
              c.queueInputBuffer(i, 0, n, extrator.sampleTime, 0)
              extrator.advance()
            }
          }
        }
        val o = c.dequeueOutputBuffer(info, ESPERA_US)
        if (o == MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
          val f = c.outputFormat
          reamostrador.taxa = f.getInteger(MediaFormat.KEY_SAMPLE_RATE)
          canais = f.getInteger(MediaFormat.KEY_CHANNEL_COUNT)
          emFloat = f.containsKey(MediaFormat.KEY_PCM_ENCODING) &&
            f.getInteger(MediaFormat.KEY_PCM_ENCODING) == AudioFormat.ENCODING_PCM_FLOAT
        } else if (o >= 0) {
          val buffer = c.getOutputBuffer(o)!!.order(ByteOrder.nativeOrder())
          buffer.position(info.offset)
          buffer.limit(info.offset + info.size)
          val bytes = if (emFloat) 4 else 2
          while (buffer.remaining() >= bytes * canais) {
            var v = 0f
            repeat(canais) { v += if (emFloat) buffer.float else buffer.short / 32768f }
            reamostrador.entrar(v / canais)
          }
          c.releaseOutputBuffer(o, false)
          if (info.flags and MediaCodec.BUFFER_FLAG_END_OF_STREAM != 0) fimSaida = true
        }
      }
      return saida.pronto()
    } finally {
      codec?.release()
      extrator.release()
    }
  }
}
