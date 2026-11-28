#!/usr/bin/env bash
# SEM Next 툴체인 환경 (이 파일을 source 해서 사용)
#   source ~/Work/SEM/repo/scripts/env.sh
export JAVA_HOME="$HOME/Work/SEM/toolchain/jdk11"
export ANDROID_HOME="$HOME/Android/Sdk"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export PATH="$JAVA_HOME/bin:$ANDROID_HOME/platform-tools:$ANDROID_HOME/cmdline-tools/latest/bin:$PATH"
export GRADLE_USER_HOME="$HOME/Work/SEM/toolchain/gradle-home"
# RN 0.63 metro 는 md4 해시 사용 → OpenSSL 3 기본 provider 에서 실패 (ERR_OSSL_EVP_UNSUPPORTED)
export NODE_OPTIONS="--openssl-legacy-provider"
