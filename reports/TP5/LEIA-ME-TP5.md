# TP5 — Integrante A (Dados & IA): o que é cada arquivo e para onde vai

Escopo entregue aqui: **itens 1 a 4 da rúbrica** (agente completo). Os itens 5 a
15 (pentest de injeção, ataques avançados, relatório técnico e resposta ao
colega) são do Integrante B (Francisco).

Base: repositório alinhado do Francisco. Os arquivos abaixo **se somam** ao que
já existe — nenhum arquivo atual é sobrescrito. Ao integrar, copie cada arquivo
para o caminho correspondente no repo:

| Arquivo aqui (TP5/...) | Destino no repo |
| --- | --- |
| `fintech_agent/faq_models.py` | `fintech_agent/faq_models.py` |
| `fintech_agent/faq_service.py` | `fintech_agent/faq_service.py` |
| `fintech_agent/faq_client.py` | `fintech_agent/faq_client.py` |
| `fintech_agent/faq_tool.py` | `fintech_agent/faq_tool.py` |
| `fintech_agent/agent_tp5.py` | `fintech_agent/agent_tp5.py` |
| `fintech_agent/session_demo.py` | `fintech_agent/session_demo.py` |
| `fintech_agent/behavior_demo.py` | `fintech_agent/behavior_demo.py` |
| `agent_tests/_tp5_support.py` | `agent_tests/_tp5_support.py` |
| `agent_tests/test_tp5_session.py` | `agent_tests/test_tp5_session.py` |
| `agent_tests/test_tp5_behavior.py` | `agent_tests/test_tp5_behavior.py` |
| `agent_tests/test_tp5_faq.py` | `agent_tests/test_tp5_faq.py` |
| `reports/TP5/agente_tp5.md` | `reports/TP5/agente_tp5.md` |

> **Não copie** nenhum `fintech_agent/__init__.py` daqui — o do repo deve ser
> mantido. Estes arquivos entram no pacote `fintech_agent` existente.

## Mapa rúbrica → evidência

| # | Rubrica (resumo) | Evidência |
| --- | --- | --- |
| 1 | `SQLiteSession` persistindo entre execuções | `agent_tp5.make_session`/`run_turn_persistent`, `session_demo.py`, `test_tp5_session.py` |
| 2 | `@function_tool` adicional com input Pydantic, chamada pelo agente | `faq_models.py` + `faq_tool.py` + `faq_service.py`/`faq_client.py`, `test_tp5_faq.py` |
| 3 | `tool_use_behavior` e `tool_choice` vs. padrão | `agent_tp5.py` (builders), `behavior_demo.py`, `test_tp5_behavior.py` |
| 4 | Conversa mantendo contexto via memória persistente | `session_demo.py` (multi-turno, mesma `conversation-id`) |

## Rodar (ambiente do agente — venv separada, como no TP4)

```powershell
# testes offline (sem chave OpenAI; evidência determinística dos mecanismos)
& .venv/agent/Scripts/python.exe -m pytest agent_tests/ -v -p no:cacheprovider

# API de FAQ simulada (noutro terminal)
python -m fintech_agent.faq_service --host 127.0.0.1 --port 8099

# memória persistente (precisa das variáveis OpenAI + FINTECH_API_TOKEN)
python -m fintech_agent.session_demo --conversation-id cliente-001 "Perdi meu cartão..."
python -m fintech_agent.session_demo --conversation-id cliente-001 --show-history

# comportamento das ferramentas vs. padrão
python -m fintech_agent.behavior_demo --output reports/TP5/evidencias/behavior_demo.json
```

Detalhes completos em `reports/TP5/agente_tp5.md`.
