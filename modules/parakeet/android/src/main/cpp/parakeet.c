/* Parakeet TDT sobre a API C do sherpa-onnx: corta o áudio nas pausas (Silero VAD),
 * transcreve cada trecho e devolve JSON com os tokens e o log-prob de cada um.
 * A API Kotlin oficial não expõe os log-probs, e sem eles não há marca [?]. */
#include <jni.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "c-api.h"

#define JANELA_VAD 512
#define TAXA 16000

typedef struct { char *p; size_t n, cap; int falhou; } Texto;

static void juntar(Texto *t, const char *s, size_t n) {
  if (t->falhou) return;
  if (t->n + n + 1 > t->cap) {
    size_t cap = (t->n + n + 1) * 2;
    char *p = realloc(t->p, cap);
    if (!p) { t->falhou = 1; return; }
    t->p = p;
    t->cap = cap;
  }
  memcpy(t->p + t->n, s, n);
  t->n += n;
  t->p[t->n] = 0;
}

static void por(Texto *t, const char *s) { juntar(t, s, strlen(s)); }

static void por_numero(Texto *t, double v) {
  char b[32];
  snprintf(b, sizeof b, "%.4f", v);
  por(t, b);
}

static void por_cadeia(Texto *t, const char *s) {
  por(t, "\"");
  for (; *s; s++) {
    unsigned char c = (unsigned char)*s;
    if (c == '"' || c == '\\') { juntar(t, "\\", 1); juntar(t, s, 1); }
    else if (c < 0x20) { char b[8]; snprintf(b, sizeof b, "\\u%04x", c); por(t, b); }
    else juntar(t, s, 1);
  }
  por(t, "\"");
}

static void transcrever_trechos(const SherpaOnnxOfflineRecognizer *rec,
                                const SherpaOnnxVoiceActivityDetector *vad, Texto *saida, int *n) {
  while (!SherpaOnnxVoiceActivityDetectorEmpty(vad)) {
    const SherpaOnnxSpeechSegment *seg = SherpaOnnxVoiceActivityDetectorFront(vad);
    const SherpaOnnxOfflineStream *fluxo = SherpaOnnxCreateOfflineStream(rec);
    SherpaOnnxAcceptWaveformOffline(fluxo, TAXA, seg->samples, seg->n);
    SherpaOnnxDecodeOfflineStream(rec, fluxo);
    const SherpaOnnxOfflineRecognizerResult *r = SherpaOnnxGetOfflineStreamResult(fluxo);

    if ((*n)++) por(saida, ",");
    por(saida, "{\"inicio\":");
    por_numero(saida, (double)seg->start / TAXA);
    por(saida, ",\"fim\":");
    por_numero(saida, (double)(seg->start + seg->n) / TAXA);
    por(saida, ",\"tokens\":[");
    for (int i = 0; i < r->count; i++) {
      if (i) por(saida, ",");
      por_cadeia(saida, r->tokens_arr[i]);
    }
    por(saida, "],\"tempos\":[");
    for (int i = 0; r->timestamps && i < r->count; i++) {
      if (i) por(saida, ",");
      por_numero(saida, r->timestamps[i]);
    }
    por(saida, "],\"logprobs\":[");
    for (int i = 0; r->ys_log_probs && i < r->count; i++) {
      if (i) por(saida, ",");
      por_numero(saida, r->ys_log_probs[i]);
    }
    por(saida, "]}");

    SherpaOnnxDestroyOfflineRecognizerResult(r);
    SherpaOnnxDestroyOfflineStream(fluxo);
    SherpaOnnxDestroySpeechSegment(seg);
    SherpaOnnxVoiceActivityDetectorPop(vad);
  }
}

/* Devolve o JSON em bytes UTF-8 (NewStringUTF não aceita UTF-8 comum), ou NULL em falha. */
JNIEXPORT jbyteArray JNICALL Java_expo_modules_parakeet_Nativo_transcrever(
    JNIEnv *env, jobject obj, jfloatArray amostras, jstring pasta, jint threads) {
  (void)obj;
  const char *dir = (*env)->GetStringUTFChars(env, pasta, NULL);
  char encoder[1024], decoder[1024], joiner[1024], tokens[1024], silero[1024];
  snprintf(encoder, sizeof encoder, "%s/encoder.int8.onnx", dir);
  snprintf(decoder, sizeof decoder, "%s/decoder.int8.onnx", dir);
  snprintf(joiner, sizeof joiner, "%s/joiner.int8.onnx", dir);
  snprintf(tokens, sizeof tokens, "%s/tokens.txt", dir);
  snprintf(silero, sizeof silero, "%s/silero_vad.onnx", dir);
  (*env)->ReleaseStringUTFChars(env, pasta, dir);

  SherpaOnnxOfflineRecognizerConfig c;
  memset(&c, 0, sizeof c);
  c.feat_config.sample_rate = TAXA;
  c.feat_config.feature_dim = 80;
  c.model_config.transducer.encoder = encoder;
  c.model_config.transducer.decoder = decoder;
  c.model_config.transducer.joiner = joiner;
  c.model_config.tokens = tokens;
  c.model_config.model_type = "nemo_transducer";
  c.model_config.num_threads = threads;
  c.model_config.provider = "cpu";
  c.decoding_method = "greedy_search";

  SherpaOnnxVadModelConfig v;
  memset(&v, 0, sizeof v);
  v.silero_vad.model = silero;
  v.silero_vad.threshold = 0.5f;
  v.silero_vad.min_silence_duration = 0.5f;
  v.silero_vad.min_speech_duration = 0.25f;
  v.silero_vad.max_speech_duration = 25.0f; /* o benchmark só mediu trechos de até 30 s */
  v.silero_vad.window_size = JANELA_VAD;
  v.sample_rate = TAXA;
  v.num_threads = 1;
  v.provider = "cpu";

  const SherpaOnnxOfflineRecognizer *rec = SherpaOnnxCreateOfflineRecognizer(&c);
  if (!rec) return NULL;
  const SherpaOnnxVoiceActivityDetector *vad = SherpaOnnxCreateVoiceActivityDetector(&v, 60);
  if (!vad) {
    SherpaOnnxDestroyOfflineRecognizer(rec);
    return NULL;
  }

  jsize total = (*env)->GetArrayLength(env, amostras);
  jfloat *a = (*env)->GetFloatArrayElements(env, amostras, NULL);
  Texto saida = {0};
  int n = 0;
  por(&saida, "[");
  for (jsize i = 0; i + JANELA_VAD <= total; i += JANELA_VAD) {
    SherpaOnnxVoiceActivityDetectorAcceptWaveform(vad, a + i, JANELA_VAD);
    transcrever_trechos(rec, vad, &saida, &n);
  }
  SherpaOnnxVoiceActivityDetectorFlush(vad);
  transcrever_trechos(rec, vad, &saida, &n);
  por(&saida, "]");

  (*env)->ReleaseFloatArrayElements(env, amostras, a, JNI_ABORT);
  SherpaOnnxDestroyVoiceActivityDetector(vad);
  SherpaOnnxDestroyOfflineRecognizer(rec);

  jbyteArray bytes = NULL;
  if (!saida.falhou && (bytes = (*env)->NewByteArray(env, (jsize)saida.n)))
    (*env)->SetByteArrayRegion(env, bytes, 0, (jsize)saida.n, (const jbyte *)saida.p);
  free(saida.p);
  return bytes;
}
