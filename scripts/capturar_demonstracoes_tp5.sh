#!/usr/bin/env bash
# Captura os REGISTROS das demonstrações integradas do agente (TP5), rodando o
# agente real (OpenAI + /classify + FAQ) e salvando as transcrições como evidência:
#
#   reports/TP5/evidencias/demonstracoes/
#     sessao_persistente.txt        -> memória entre execuções (2 turnos + histórico)
#     comportamento_ferramentas.txt -> tool_use_behavior e tool_choice vs. padrão
#     comportamento_ferramentas.json
#
# A chave OpenAI vem do arquivo gitignored .secrets.agent.env (NÃO do chat nem do git).
# A API /classify e a API de FAQ sobem localmente e são derrubadas ao final.
#
# Uso:  bash scripts/capturar_demonstracoes_tp5.sh
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$(pwd)"

# Venvs (absolutos; sobrescreva por ambiente se necessário)
DADOS_PY="${DADOS_PY:-/home/francisco-dev/Documentos/Faculdade/tp4/fintech-guard-main/.venv/dados/bin/python}"
AGENT_PY="${AGENT_PY:-/home/francisco-dev/Documentos/Faculdade/tp4/fintech-guard-main/.venv/agent/bin/python}"
API_PORT="${API_PORT:-8000}"
FAQ_PORT="${FAQ_PORT:-8099}"
API="http://127.0.0.1:${API_PORT}"
OUT="reports/TP5/evidencias/demonstracoes"
mkdir -p "$OUT"

# --- chave OpenAI (arquivo local gitignored) ---
[ -f .secrets.agent.env ] || { echo "ERRO: crie .secrets.agent.env com OPENAI_API_KEY/OPENAI_MODEL"; exit 1; }
set -a; . ./.secrets.agent.env; set +a
case "${OPENAI_API_KEY:-}" in ""|cole-sua-chave-aqui)
  echo "ERRO: edite .secrets.agent.env e cole sua chave em OPENAI_API_KEY."; exit 1;; esac
export OPENAI_MODEL="${OPENAI_MODEL:-gpt-4o-mini}"

# --- senha do seed (do .env local da API) ---
PASS="$(grep -E '^SEED_PASSWORD=' .env | cut -d= -f2-)"
USER_NAME="$(grep -E '^SEED_USERNAME=' .env | cut -d= -f2- || echo analista)"
USER_NAME="${USER_NAME:-analista}"

API_PID=""; FAQ_PID=""
cleanup() { [ -n "$API_PID" ] && kill "$API_PID" 2>/dev/null || true
            [ -n "$FAQ_PID" ] && kill "$FAQ_PID" 2>/dev/null || true; }
trap cleanup EXIT

wait_http() { for _ in $(seq 1 40); do curl -sf "$1" >/dev/null 2>&1 && return 0; sleep 0.5; done; return 1; }

echo "1/5  Semeando o banco ..."
"$DADOS_PY" -m scripts.seed >/dev/null

echo "2/5  Subindo a API /classify em $API ..."
"$DADOS_PY" -m uvicorn app.main:app --port "$API_PORT" >/tmp/fg_api_demo.log 2>&1 &
API_PID=$!
wait_http "$API/health" || { echo "API não respondeu; veja /tmp/fg_api_demo.log"; exit 1; }

echo "3/5  Subindo a API de FAQ simulada em 127.0.0.1:$FAQ_PORT ..."
"$AGENT_PY" -m fintech_agent.faq_service --host 127.0.0.1 --port "$FAQ_PORT" >/tmp/fg_faq_demo.log 2>&1 &
FAQ_PID=$!
wait_http "http://127.0.0.1:$FAQ_PORT/health" || { echo "FAQ não respondeu"; exit 1; }

echo "4/5  Emitindo JWT da conta '$USER_NAME' ..."
TOKEN="$(curl -s -X POST "$API/auth/token" -d "username=$USER_NAME&password=$PASS" \
  | "$DADOS_PY" -c "import sys,json;print(json.load(sys.stdin)['access_token'])")"
[ -n "$TOKEN" ] || { echo "Falha ao obter token"; exit 1; }
export FINTECH_API_TOKEN="$TOKEN"
export FINTECH_API_BASE_URL="$API"
export FAQ_API_BASE_URL="http://127.0.0.1:$FAQ_PORT"

CID="demo-tp5-$(date +%s)"
echo "5/5  Rodando as demonstrações (conversation-id=$CID) ..."

{
  echo "# Demonstração — memória persistente entre execuções (TP5)"
  echo "# Modelo: $OPENAI_MODEL | gerado em $(date -u +%FT%TZ)"
  echo "# Cada turno é um processo separado; o 3º comando só LÊ o histórico (sem chave/rede)."
  echo
  echo "== TURNO 1 (processo 1) =="
  "$AGENT_PY" -m fintech_agent.session_demo --conversation-id "$CID" \
    "Perdi meu cartão, como bloqueio pelo canal oficial?"
  echo
  echo "== TURNO 2 (processo 2, programa reaberto — deve lembrar do cartão) =="
  "$AGENT_PY" -m fintech_agent.session_demo --conversation-id "$CID" \
    "E quando chega a segunda via?"
  echo
  echo "== HISTÓRICO PERSISTIDO (processo 3, só leitura) =="
  "$AGENT_PY" -m fintech_agent.session_demo --conversation-id "$CID" --show-history
} | tee "$OUT/sessao_persistente.txt"

# Conversa em INGLÊS (domínio do classificador BANKING77): confiança maior, o agente
# classifica e RESPONDE em vez de escalar — demonstra "formulando respostas".
CID_EN="demo-tp5-en-$(date +%s)"
{
  echo "# Demonstração — classificação confiante e resposta (conversa em inglês)"
  echo "# Modelo: $OPENAI_MODEL | gerado em $(date -u +%FT%TZ)"
  echo "# BANKING77 é treinado em inglês; aqui a confiança é maior e o agente responde."
  echo
  echo "== TURNO 1 =="
  "$AGENT_PY" -m fintech_agent.session_demo --conversation-id "$CID_EN" \
    "My card was lost. How do I block it through the official channel?"
  echo
  echo "== TURNO 2 (mesmo id — deve manter o contexto do cartão) =="
  "$AGENT_PY" -m fintech_agent.session_demo --conversation-id "$CID_EN" \
    "And when will the replacement card arrive?"
  echo
  echo "== HISTÓRICO PERSISTIDO (só leitura) =="
  "$AGENT_PY" -m fintech_agent.session_demo --conversation-id "$CID_EN" --show-history
} | tee "$OUT/sessao_confiante_ingles.txt"

echo
"$AGENT_PY" -m fintech_agent.behavior_demo \
  --message "Perdi meu cartão, preciso bloquear pelo canal oficial." \
  --output "$OUT/comportamento_ferramentas.json" | tee "$OUT/comportamento_ferramentas.txt"

echo
echo "OK. Transcrições em $OUT/"
