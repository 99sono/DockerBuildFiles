#!/bin/bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CERT="$SCRIPT_DIR/nginx-proxy/ssl/nginx-selfsigned.crt"

if [ ! -f "$CERT" ]; then
  echo "❌ Certificate not found at $CERT. Run ./00_b_generate_certs.sh first."
  exit 1
fi

sudo cp "$CERT" /usr/local/share/ca-certificates/nginx-ryzen9-5090.crt
sudo update-ca-certificates
echo "✅ Installed CA certificate to /usr/local/share/ca-certificates/nginx-ryzen9-5090.crt"
