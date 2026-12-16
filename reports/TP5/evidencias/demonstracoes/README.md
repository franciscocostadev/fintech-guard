# Demonstrações integradas de execução do agente (TP5)

Registros de **execução real** do agente (OpenAI `gpt-4o-mini` + API `/classify` viva +
API de FAQ simulada), em resposta ao retorno da avaliação ("faltam os registros das
demonstrações integradas"). Não são os testes offline (que provam os mecanismos sem
chave): são transcrições de uma conversa real, com as chamadas de ferramenta e o
histórico persistido.

Gerados por [`scripts/capturar_demonstracoes_tp5.sh`](../../../../scripts/capturar_demonstracoes_tp5.sh)
(a chave OpenAI vem de um arquivo local gitignored, nunca do repositório).

## Mapa: item de rubrica → onde está demonstrado

| Item de rubrica | Arquivo | O que a execução mostra |
| --- | --- | --- |
| SQLiteSession com histórico persistindo entre execuções (fechar e reabrir) | [`sessao_persistente.txt`](sessao_persistente.txt) · [`sessao_confiante_ingles.txt`](sessao_confiante_ingles.txt) | Cada turno é um **processo separado**; o 3º comando só **lê** o histórico de disco. Resultado: **12 itens** guardados e retomados na reabertura, mesmo `conversation_id`. |
| `@function_tool` adicional com input Pydantic, chamada pelo agente no ciclo | [`sessao_confiante_ingles.txt`](sessao_confiante_ingles.txt) · [`comportamento_ferramentas.txt`](comportamento_ferramentas.txt) | No turno 1 o agente chama `consult_faq` (categoria `cartoes`) e responde com o conteúdo do FAQ. No cenário `B_tool_choice_forced_faq`, a ferramenta de FAQ é forçada. |
| Agente classificando intenções, formulando respostas e mantendo contexto | [`sessao_confiante_ingles.txt`](sessao_confiante_ingles.txt) | Intenção `lost_or_stolen_card` (0,32) → resposta real: "To block your lost card... **Cartões > Bloquear**... call the 24-hour service center". Turno 2 mantém o contexto do cartão. |
| `tool_use_behavior` e `tool_choice` vs. comportamento padrão | [`comportamento_ferramentas.txt`](comportamento_ferramentas.txt) · [`comportamento_ferramentas.json`](comportamento_ferramentas.json) | `stop_on_first_tool` = **1** chamada ao modelo (saída = JSON da ferramenta); padrão `run_llm_again` = **2** (compõe texto); `tool_choice=consult_faq` força o FAQ vs. `auto`. |

## Nota sobre o tratamento de incerteza (recomendação do TP4)

Estas execuções também exercitam a política de incerteza. O limiar de baixa confiança
foi **calibrado por métrica**, não arbitrado: nestas mesmas corridas, predições corretas
em domínio (inglês) ficaram em ~0,30–0,40 (`lost_or_stolen_card` 0,32, `card_arrival`
0,38), enquanto entrada fora de domínio (português) colapsou para ~0,03, perto do palpite
uniforme (1/77 ≈ 0,013). O limiar `LOW_INTENT_CONFIDENCE` foi ajustado de 0,35 para
**0,15**, que separa os dois regimes: o agente **atende** o pedido confiante (turno 1 em
inglês, com FAQ) e **escala** só o que está perto do aleatório ou fora do escopo das
ferramentas (ex.: status de entrega da segunda via). Ver
[`fintech_agent/escalate_tool.py`](../../../../fintech_agent/escalate_tool.py).

## Como regerar

```bash
# 1) colar a chave OpenAI no arquivo local (gitignored):
#    .secrets.agent.env  ->  OPENAI_API_KEY=... / OPENAI_MODEL=gpt-4o-mini
# 2) rodar (sobe API /classify + FAQ, emite token, roda os demos e salva aqui):
bash scripts/capturar_demonstracoes_tp5.sh
```
