cmake_minimum_required(VERSION 3.22)
project(parakeet C)

add_library(parakeet SHARED parakeet.c)
target_include_directories(parakeet PRIVATE ${SHERPA_DIR})
# Ligada pelo caminho (e não como alvo IMPORTED) para o Gradle não empacotá-la duas vezes:
# quem a põe no APK é o jniLibs do build.gradle.
target_link_libraries(parakeet ${SHERPA_DIR}/jniLibs/${ANDROID_ABI}/libsherpa-onnx-c-api.so)
target_link_options(parakeet PRIVATE "-Wl,-z,max-page-size=16384")
