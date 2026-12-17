#!/usr/bin/env bash
# Prepara o ambiente do AGENTE TP5 no VPS (separado da API). Idempotente.
# Cria o venv .venv/agent com o openai-agents SDK e deixa o .env.agent pronto p/ editar.
# Rode como o USUÁRIO DO SITE, dentro da raiz do projeto:
#   cd /home/<usuario-do-site>/fintech-api && bash deploy/setup-agent.sh
set -euo pipefail
cd "$(dirname "$0")/.."

# 1. uv (reaproveita a instalação da API, se já houver)
if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
fi
export PATH="$HOME/.local/bin:$PATH"

# 2. venv dedicado do agente (NÃO misturar com .venv/dados da API)
uv venv --python 3.13 .venv/agent

# 3. dependências do agente (openai-agents SDK + uvicorn p/ o FAQ service)
uv pip install --python .venv/agent/bin/python -r requirements-tp4-agent.txt

# 4. .env.agent (chave OpenAI + token). Na 1ª vez, cria e PARA p/ você editar.
if [ ! -f .env.agent ]; then
  cp deploy/.env.agent.example .env.agent
  echo ">> Criei .env.agent a partir do exemplo."
  echo ">> EDITE-O: OPENAI_API_KEY (chave NOVA/rotacionada) e FINTECH_API_TOKEN."
  echo ">> O token você gera na hora (expira ~15 min) — ver deploy/README-agente.md."
  exit 1
fi

echo ">> venv do agente pronto. FAQ service: sudo systemctl enable --now fintech-faq"
echo ">> Agente (demo persistente): ver deploy/README-agente.md"
