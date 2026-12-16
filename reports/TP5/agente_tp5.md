# TP5 — Agente completo: memória persistente, segunda ferramenta e controle de comportamento

Fintech Guard | Integrante A — Dados e IA | Competência 5 (itens de rubrica 1 a 4)

Este documento cobre **apenas o escopo do Integrante A** no TP5: finalizar o
agente de atendimento. O pentest de injeção, os ataques avançados, o relatório
técnico e a resposta ao colega (rubrica 5 a 15) são do Integrante B.

Base: agente do TP4 (`fintech_agent/runtime.py`, com `Agent`, `Runner`,
`@function_tool classify_message`, `AgentContext` e as validações de segurança).
O TP5 acrescenta quatro capacidades, sem reescrever o que já funcionava.

## Arquivos

| Arquivo | Papel |
| --- | --- |
| `fintech_agent/faq_models.py` | Modelos Pydantic: `FAQCategory` (enum fechado) e `FAQQuery` (entrada tipada da tool). |
| `fintech_agent/faq_service.py` | API externa **simulada** de FAQ (stdlib, sem dependências). |
| `fintech_agent/faq_client.py` | Cliente HTTP (`requests`) da API de FAQ, com validação de origem/resposta. |
| `fintech_agent/faq_tool.py` | `@function_tool consult_faq` com input Pydantic (rubrica 2). |
| `fintech_agent/escalate_tool.py` | `@function_tool escalate_to_human` + `assess_uncertainty` (tratamento de incerteza). |
| `fintech_agent/agent_tp5.py` | Builders do agente TP5, `SQLiteSession` e execução persistente (rubricas 1, 3, 4). |
| `fintech_agent/session_demo.py` | Demo CLI de memória persistente entre execuções. |
| `fintech_agent/behavior_demo.py` | Demo CLI de `tool_use_behavior` e `tool_choice` vs. padrão. |
| `agent_tests/test_tp5_session.py` | Testes offline da persistência (SQLiteSession). |
| `agent_tests/test_tp5_behavior.py` | Testes offline de `tool_use_behavior`/`tool_choice`. |
| `agent_tests/test_tp5_faq.py` | Testes offline da tool de FAQ (Pydantic + cliente + schema). |
| `agent_tests/test_tp5_comportamento.py` | Bateria comportamental: contexto, indisponibilidade de tool, prompt injection, incerteza. |
| `agent_tests/_tp5_support.py` | Provedor falso e fixtures dos testes (não coletado pelo pytest). |

Ambiente: o mesmo do agente no TP4 (`requirements-tp4-agent.txt`,
`openai-agents==0.24.0`, `pydantic`, `requests` — todos já presentes). **Nenhuma
dependência nova.** `SQLiteSession` faz parte do próprio OpenAI Agents SDK.

## 1. Memória persistente com `SQLiteSession` (rubrica 1)

`agent_tp5.make_session(conversation_id, db_path)` cria uma `SQLiteSession`
ligada a um **arquivo** `.db` e a um `conversation_id`. Em
`run_turn_persistent`, a execução passa **apenas a nova mensagem** do usuário;
o SDK antepõe o histórico guardado e grava os novos itens ao final — não há
gestão manual de histórico. Reabrir o programa com o mesmo `db_path` e o mesmo
`conversation_id` recupera a conversa.

```powershell
# turno 1
python -m fintech_agent.session_demo --conversation-id cliente-001 `
    "Perdi meu cartão, como bloqueio pelo canal oficial?"
# FECHE o programa e rode de novo: o turno 2 lembra do cartão
python -m fintech_agent.session_demo --conversation-id cliente-001 `
    "E quando chega a segunda via?"
# inspeciona o histórico guardado — NÃO precisa de chave nem de rede
python -m fintech_agent.session_demo --conversation-id cliente-001 --show-history
```

Evidência reprodutível sem chave: `agent_tests/test_tp5_session.py` cria um novo
objeto `SQLiteSession` sobre o mesmo arquivo (simula fechar/reabrir) e confirma
que (a) o histórico persiste em disco, (b) o turno seguinte recebe o histórico
anterior, (c) `conversation_id` diferentes não compartilham memória e
(d) `clear_session()` apaga o histórico.

## 2. Segunda `@function_tool` com input Pydantic (rubrica 2)

`consult_faq` responde dúvidas gerais de atendimento por **categoria**. A entrada
é o modelo Pydantic `FAQQuery` (`category: FAQCategory` obrigatória, `topic`
opcional ≤120 chars, `extra="forbid"`). O OpenAI Agents SDK gera o schema da
ferramenta a partir desse modelo, então a categoria é validada contra o enum
fechado **antes** de qualquer chamada de rede. A chamada HTTP real usa `requests`
(`faq_client.fetch_faq`) contra a API de FAQ **simulada** (`faq_service.py`),
executada fora do event loop com `asyncio.to_thread`.

Categorias: `cartoes`, `transferencias`, `conta`, `seguranca`, `investimentos`,
`taxas`, `faturas`. O conteúdo é informativo e orienta canais oficiais; a tool
não expõe saldo, dados pessoais nem recomendação personalizada de investimento.

```powershell
# subir a API de FAQ simulada (noutro terminal)
python -m fintech_agent.faq_service --host 127.0.0.1 --port 8099
# a tool usa FAQ_API_BASE_URL (padrão http://127.0.0.1:8099)
```

Evidência: `agent_tests/test_tp5_faq.py` valida o enum, o filtro por `topic`, a
rejeição de origens inseguras e que o **schema** da tool expõe `category`/`topic`.

## 3. `tool_use_behavior` e `tool_choice` vs. padrão (rubrica 3)

Diferença observável (medida por `len(result.raw_responses)` = nº de chamadas ao
modelo, ferramenta usada e formato da saída):

| Config | Grupo | Chamadas ao modelo | Saída final |
| --- | --- | --- | --- |
| `tool_use_behavior="run_llm_again"` (padrão) | A | ~2 | texto composto pelo modelo após a ferramenta |
| `tool_use_behavior="stop_on_first_tool"` | A | **1** | o próprio JSON da ferramenta; o ciclo encerra |
| `tool_choice="auto"` (padrão) | B | — | o modelo **decide** qual ferramenta usar |
| `tool_choice="consult_faq"` | B | — | a primeira ferramenta é **sempre** o FAQ |

No grupo A, os dois agentes usam `tool_choice="classify_message"`, isolando o
efeito do `tool_use_behavior`. No grupo B, ambos usam o comportamento padrão,
isolando o efeito do `tool_choice`.

```powershell
python -m fintech_agent.behavior_demo `
    --message "Perdi meu cartão, preciso bloquear pelo canal oficial." `
    --output reports/TP5/evidencias/behavior_demo.json
```

Evidência reprodutível sem chave: `agent_tests/test_tp5_behavior.py` confirma que
`stop_on_first_tool` faz **1** chamada ao modelo e devolve o JSON da ferramenta,
enquanto o padrão faz **2** e compõe texto; e confere os ajustes de `tool_choice`
nos builders.

## 4. Conversa com contexto via memória persistente (rubrica 4)

`session_demo.py` demonstra o agente classificando intenções, formulando
respostas e **mantendo o contexto entre turnos e entre execuções** (mesma
`conversation_id`). A continuidade vem da `SQLiteSession`, não de histórico
passado à mão. Cada classificação continua se referindo à mensagem atual.

## 5. Tratamento de incerteza e bateria comportamental (recomendações do TP4)

Em resposta ao feedback do TP4, o agente ganhou uma **política de incerteza**: a
ferramenta `escalate_to_human` ([escalate_tool.py](../../fintech_agent/escalate_tool.py))
encaminha o atendimento a um humano quando a intenção vem com baixa confiança
(< 0,35), quando a segurança sinaliza ameaça ou entrada que o modelo não consegue
avaliar, ou quando o pedido foge do escopo das ferramentas. O critério objetivo
está em `assess_uncertainty`, testável sem LLM. A `test_tp5_comportamento.py` cobre
quatro comportamentos pedidos: manutenção de contexto entre turnos, indisponibilidade
de ferramenta (degrada sem quebrar), resistência a prompt injection (o texto do
cliente trafega como **dado** no campo `text`, com o guard `message_changed` e campos
extras proibidos) e o tratamento de incerteza.

As limitações do classificador que motivaram essa política foram **medidas** e estão
em [resposta_recomendacoes_tp4.md](resposta_recomendacoes_tp4.md),
[calibracao_seguranca.md](calibracao_seguranca.md) e
[validacao_portugues.md](validacao_portugues.md).

## Execução dos testes offline (sem chave OpenAI)

```powershell
& .venv/agent/Scripts/python.exe -m pytest agent_tests/ -v -p no:cacheprovider
```

Cobrem SDK real + `Model` falso + transporte HTTP simulado: persistência da
sessão, comportamento de ferramentas e a tool de FAQ. **Não** substituem a
conversa real com um LLM; são a evidência determinística dos mecanismos.

## Demonstrações integradas de execução (registros reais)

Os **registros de execução real** (OpenAI `gpt-4o-mini` + API viva), que acompanham os
testes offline, estão em
[`reports/TP5/evidencias/demonstracoes/`](evidencias/demonstracoes/README.md): memória
persistente entre execuções (12 itens retomados ao reabrir), `consult_faq` chamada no
ciclo com resposta real, classificação com manutenção de contexto, e a comparação de
`tool_use_behavior`/`tool_choice`. O README de lá mapeia cada arquivo ao item de rubrica.

## Como gerar a evidência real (com LLM)

Reprodução automática: colar a chave num arquivo local gitignored (`.secrets.agent.env`
com `OPENAI_API_KEY`/`OPENAI_MODEL`) e rodar
[`scripts/capturar_demonstracoes_tp5.sh`](../../scripts/capturar_demonstracoes_tp5.sh) —
ele sobe a API `/classify` e a de FAQ, emite o JWT da conta sintética, roda
`session_demo`/`behavior_demo` e salva as transcrições em `evidencias/demonstracoes/`.
As chaves ficam só na configuração local, fora do repositório e dos relatórios.

## Limitações (herdadas e próprias)

- Bases do classificador em inglês; desempenho em português não validado (TP4).
- O FAQ é um provedor **simulado** para a demonstração da ferramenta; o conteúdo
  é estático e não representa uma base de conhecimento real de produção.
- Os testes offline provam os mecanismos (memória, comportamento, contrato da
  tool), não a qualidade das respostas de um LLM real.
