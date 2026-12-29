#!/bin/bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SSL_DIR="$SCRIPT_DIR/nginx-proxy/ssl"
mkdir -p "$SSL_DIR"

openssl req -x509 -nodes -days 3650 -newkey rsa:2048 \
  -keyout "$SSL_DIR/nginx-selfsigned.key" \
  -out "$SSL_DIR/nginx-selfsigned.crt" \
  -subj "/CN=ryzen9-5090-nuno" \
  -addext "basicConstraints=critical,CA:TRUE" \
  -addext "subjectAltName=DNS:ryzen9-5090-nuno,DNS:localhost,IP:127.0.0.1"

chmod 600 "$SSL_DIR/nginx-selfsigned.key"
echo "✅ Generated self-signed cert and key in $SSL_DIR"
