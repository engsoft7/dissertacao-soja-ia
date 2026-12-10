#!/usr/bin/env bash
# Roda o Gradle e, quando ele cai ao baixar uma dependência, espera e tenta de
# novo.
#
# Em 08/12/2026 o job "imagens da loja" da publicação da versão 2.10.x caiu
# porque o Maven Central respondeu 429 (Too Many Requests) ao baixar um .jar do
# Robolectric. Nada no código estava errado: a segunda tentativa do mesmo run
# passou. Aqui uma falha de download (429, erro 5xx, tempo esgotado, conexão
# cortada) ganha mais tentativas, com espera crescente. Uma falha de compilação
# ou de teste reprova na hora, sem repetir: repetir só atrasaria o aviso.
#
# Uso (na pasta do projeto Android):
#   bash ../automacao_github/gradle_com_tentativas.sh --no-daemon bundleRelease
#
# Variáveis opcionais: GRADLE_TENTATIVAS (padrão 3), GRADLE_ESPERA (segundos
# antes da 2ª tentativa, padrão 30; dobra a cada nova), GRADLEW (padrão
# ./gradlew).
set -uo pipefail

tentativas=${GRADLE_TENTATIVAS:-3}
espera=${GRADLE_ESPERA:-30}
gradlew=${GRADLEW:-./gradlew}

# Mensagens do Gradle que indicam rede, e não código.
padrao_rede='Received status code (408|425|429|5[0-9][0-9])|Could not (GET|HEAD|download) |Read timed out|Connect(ion)? timed out|Connection reset|Remote host terminated the handshake|Premature end of Content-Length'

log=$(mktemp)
trap 'rm -f "$log"' EXIT

status=1
for ((i = 1; i <= tentativas; i++)); do
  echo "Gradle: tentativa ${i}/${tentativas}: $gradlew $*"
  "$gradlew" "$@" 2>&1 | tee "$log"
  status=${PIPESTATUS[0]}
  if [ "$status" -eq 0 ]; then
    exit 0
  fi
  if ! grep -qE "$padrao_rede" "$log"; then
    echo "Gradle falhou sem erro de download: não repete."
    exit "$status"
  fi
  if [ "$i" -lt "$tentativas" ]; then
    echo "::warning::O Gradle não conseguiu baixar uma dependência (tentativa ${i}/${tentativas}). Nova tentativa em ${espera} s."
    sleep "$espera"
    espera=$((espera * 2))
  fi
done

echo "::error::O Gradle não conseguiu baixar as dependências em ${tentativas} tentativas."
exit "$status"
