# nginx HTTPS Reverse Proxy — RTX 5090 (WSL2)

HTTPS reverse proxy for the RTX 5090 inference stack. The 5090 inference
containers **no longer expose port 8000 on the host** — all client traffic goes
through this proxy:

```
client ──HTTPS :443──▶ nginx-https-5090-wsl2 ──/inference/... (prefix stripped)──▶ inference-server:8000
                        (development-network)                  (any 5090 inference container)
```

- `https://localhost/inference/v1/chat/completions` → `http://inference-server:8000/v1/chat/completions`
- `:80` redirects to HTTPS; everything except `/inference/` returns 404; the vulnerable `/invocations` endpoint returns 403.
- Streaming works out of the box (`proxy_buffering off`, 600 s read/send timeouts).
- The upstream is the Docker DNS name `inference-server` — every 5090 inference
  container sets `hostname: inference-server` on `development-network`, so the
  same proxy config works for any of them (one model per container at a time).

## One-time setup

```bash
./00_a_pull_nginx_image.sh    # pull nginx:latest
./00_b_generate_certs.sh      # self-signed cert in nginx-proxy/ssl/ (CN/SAN: ryzen9-5090-nuno, localhost, 127.0.0.1)
./00_c_install_ca_cert.sh     # sudo: trust the cert system-wide (update-ca-certificates)
```

`00_c_install_ca_cert.sh` matters for clients: `commonScripts/test_client.py`
uses the system CA store (`/etc/ssl/certs/ca-certificates.crt`), and curl on
Ubuntu trusts it too. Without it, use `curl -k` / `--insecure` for quick tests.

## Start / stop

```bash
./01_up.sh          # requires the external development-network (created automatically by lib.sh)
./02_down.sh
./05_a_follow_logs.sh
```

Optional overrides via `.env` (see `.env.example`): `NGINX_HTTP_PORT` (80),
`NGINX_HTTPS_PORT` (443) — change these if something else already binds 80/443
on the host.

## Client usage

```bash
# list models (alias = INFERENCE_MODEL_ALIAS of the running inference container)
curl -s https://localhost/inference/v1/models | jq .

# chat completion
curl -s https://localhost/inference/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model": "qwen4-35b-a3b", "messages": [{"role": "user", "content": "Hello!"}], "max_tokens": 64}' | jq .
```

OpenAI-compatible clients: base URL `https://localhost/inference/v1`,
API key `dummy-key` (or your `INFERENCE_API_KEY`).

## Files

| File | Purpose |
|---|---|
| `nginx.conf` | TLS termination, `/inference/` routing, `/invocations` block |
| `nginx-proxy/ssl/` | Self-signed cert + key (generated, gitignored) |
| `logs/` | nginx access/error logs (mounted into the container) |
| `03_enter_container.sh` | Bash into the running nginx container |
