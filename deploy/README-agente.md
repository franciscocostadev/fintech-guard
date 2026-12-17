# Atualizar o servidor e rodar o agente TP5 no VPS

Complementa o [`README-cloudpanel.md`](README-cloudpanel.md). Valores reais deste deploy:

| Item | Valor |
| --- | --- |
| Domínio | `fintech-guard.online` |
| Usuário do site | `fintech-guard` |
| Pasta privada do código | `/home/fintech-guard/fintech-api` |

Arquitetura no VPS, três peças na pasta privada acima:

| Peça | O que é | Porta | Como roda |
| --- | --- | --- | --- |
| **API** | FastAPI/uvicorn (`app.main`) — alvo público via Nginx | 8000 | serviço `fintech-guard` |
| **FAQ service** | fonte da ferramenta `consult_faq` do agente | 8099 | serviço `fintech-faq` |
| **Agente** | `openai-agents` SDK; usa a API + o FAQ | — | sob demanda (CLI), não é daemon |

> O agente **não é um servidor HTTP** — é um processo que você dispara (ele consulta a
> API e o FAQ). Por isso não vira systemd: roda via `session_demo` quando você quer
> demonstrá-lo (mostra a memória persistente, ótimo para o vídeo).

---

## 0. Pré-requisito: a pasta do servidor virou um checkout git (uma vez)

Hoje a `fintech-api` do VPS tem **só os arquivos da API** (não é um clone git e não tem
o `fintech_agent/`). Para destravar `git pull` e trazer o agente, converta-a em checkout
git **uma vez**, preservando o `.env` e o banco que já estão no ar.

```bash
ssh fintech-guard@51.222.205.33
cd /home/fintech-guard

# 1. backup do que está no ar
cp -a fintech-api fintech-api.bak

# 2. clone limpo do repositório público
git clone https://github.com/franciscocostadev/fintech-guard.git fintech-api-new

# 3. preserva segredos e dados do ambiente atual
cp fintech-api/.env            fintech-api-new/.env
cp fintech-api/fintech_guard.db fintech-api-new/fintech_guard.db   # se o DATABASE_URL aponta aqui

# 4. troca as pastas (o .venv é recriado nos passos 2 e 3 de baixo)
mv fintech-api fintech-api.old && mv fintech-api-new fintech-api
cd fintech-api
```

> Alternativa sem git (se preferir): da sua máquina local, `rsync -av --exclude '.venv'
> --exclude '.env' --exclude '*.db' --exclude '.git' ./
> fintech-guard@51.222.205.33:/home/fintech-guard/fintech-api/`. Traz o código novo
> (incl. `fintech_agent/`) sem tocar em `.env`, banco e venvs. Mas aí atualizações
> futuras continuam sendo via rsync, não `git pull`.

Depois de converter para git, **toda atualização futura** é só o passo 1 abaixo.

## 1. Atualizar a versão da API

```bash
cd /home/fintech-guard/fintech-api
git pull
bash deploy/setup.sh                 # reinstala deps da API e re-semeia se preciso
sudo systemctl restart fintech-guard
systemctl status fintech-guard       # active (running)
curl -s http://127.0.0.1:8000/health # {"status":"ok",...}
```

## 2. Subir o agente + FAQ service (uma vez)

```bash
cd /home/fintech-guard/fintech-api
bash deploy/setup-agent.sh           # cria .venv/agent e, na 1ª vez, o .env.agent (e PARA)
nano .env.agent                      # OPENAI_API_KEY = chave NOVA (ver aviso de segurança)

# edite o <USUARIO-DO-SITE> -> fintech-guard na unit do FAQ:
sed -i 's/<USUARIO-DO-SITE>/fintech-guard/g' deploy/fintech-faq.service
sudo cp deploy/fintech-faq.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now fintech-faq
curl -s http://127.0.0.1:8099/faq/categories   # {"categories":[...]}
```

## 3. Rodar o agente (gerar o token na hora)

O `FINTECH_API_TOKEN` é um JWT curto. Gere-o imediatamente antes de demonstrar:

```bash
cd /home/fintech-guard/fintech-api
set -a; source .env.agent; set +a            # carrega OPENAI_API_KEY, FAQ/API base urls

# token fresco a partir da conta do seed (use a senha real do .env):
export FINTECH_API_TOKEN=$(curl -s -X POST http://127.0.0.1:8000/auth/token \
  -d "username=analista&password=<SEED_PASSWORD>" \
  | .venv/agent/bin/python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

# turno 1 (cria a memória da conversa)
.venv/agent/bin/python -m fintech_agent.session_demo --conversation-id demo-video \
  "Perdi meu cartão, como bloqueio pelo canal oficial?"

# turno 2 no MESMO id -> ele LEMBRA do cartão (memória persistente entre execuções)
.venv/agent/bin/python -m fintech_agent.session_demo --conversation-id demo-video \
  "E quando chega a segunda via?"

# comportamento (tool_use_behavior / tool_choice):
.venv/agent/bin/python -m fintech_agent.behavior_demo
```

---

## Segurança — leia antes

- **Chave OpenAI:** use uma chave **nova/rotacionada**. Nunca a que foi colada em
  chat/transcrição. Ela vai só no `.env.agent` (gitignorado), nunca num commit.
- O `.env.agent` e o `.env` ficam na pasta **privada**, fora do `htdocs`. O Nginx é
  reverse proxy e não serve arquivos do disco.
- Em produção `/docs` e `/openapi.json` seguem **desligados** (`ENVIRONMENT=production`).
  O agente não precisa deles — usa `/auth/token` e `/classify`.
- O FAQ service fica em `127.0.0.1` (não exposto pelo Nginx): é consumo interno do agente.
- Depois de validar, apague os backups: `rm -rf /home/fintech-guard/fintech-api.old`.

## Logs

```bash
journalctl -u fintech-guard -f    # API
journalctl -u fintech-faq -f      # FAQ service
```
