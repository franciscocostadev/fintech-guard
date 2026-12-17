"""Agente do TP5: memória persistente (SQLiteSession), segunda ferramenta e
controle fino de comportamento (tool_use_behavior / tool_choice).

Reaproveita todo o runtime do TP4 (Agent, Runner, a ferramenta `classify_message`,
o `AgentContext`, as validações e o cliente HTTP) e acrescenta:

- `build_agent_tp5`: agente com as DUAS ferramentas (`classify_message` +
  `consult_faq`) e parâmetros de comportamento configuráveis.
- `make_session` / `run_turn_persistent`: execução com `SQLiteSession`, que
  persiste o histórico da conversa em arquivo entre execuções do programa.
- Builders de conveniência para a demonstração de `tool_use_behavior` e
  `tool_choice` contra o comportamento padrão.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from agents import (
    Agent,
    Model,
    ModelSettings,
    RunConfig,
    Runner,
    SQLiteSession,
)

from .escalate_tool import LOW_INTENT_CONFIDENCE, escalate_to_human
from .faq_tool import consult_faq
from .runtime import SYSTEM_PROMPT, AgentContext, ClassificationUnavailable, classify_message, validate_text

# Prompt do TP4 + orientação sobre a segunda ferramenta, a memória persistente e
# a política de incerteza (tratamento de incerteza pelo agente, recomendação TP4).
SYSTEM_PROMPT_TP5 = SYSTEM_PROMPT + f"""
Você também dispõe da ferramenta consult_faq, que responde dúvidas gerais de
atendimento por categoria (cartoes, transferencias, conta, seguranca,
investimentos, taxas, faturas). Use classify_message para entender a intenção e
a segurança da mensagem atual; use consult_faq quando o cliente pedir uma
orientação geral de como fazer algo coberto por essas categorias. Não use o FAQ
para saldo, dados pessoais, operações financeiras ou recomendação personalizada
de investimento. O conteúdo do FAQ é informativo e orientado a canais oficiais.
A conversa tem memória persistente entre turnos: use o histórico apenas para dar
continuidade ao atendimento; cada classificação se refere à mensagem atual.

Idioma: entenda e responda SEMPRE no idioma do cliente, inclusive português.

Sobre a confiança da classificação: o classificador de intenção foi treinado em
inglês, então mensagens em português (ou em outro idioma) costumam vir com
probabilidade baixa (< {LOW_INTENT_CONFIDENCE}) MESMO quando o pedido é claro. NÃO
trate confiança baixa, sozinha, como motivo para escalar: se você entende o pedido
(por exemplo "perdi meu cartão, como bloqueio?"), ajude normalmente usando o seu
próprio entendimento e o consult_faq, respondendo no idioma do cliente.

Política de incerteza: ATENDA o cliente normalmente na maioria dos casos —
identifique o pedido e, para dúvidas gerais de atendimento, use consult_faq para
dar a orientação. Só use escalate_to_human quando um gatilho CLARO ocorrer: a
análise de segurança indicar explicitamente ameaça (label "threat"), o pedido
estiver fora do que as ferramentas cobrem, ou estiver genuinamente ambíguo mesmo
para você (não apenas com confiança baixa por causa do idioma). Não escale pedidos
legítimos e comuns, e não invente um motivo de ameaça que a análise não apontou. Se
faltar só um detalhe para prosseguir, peça esse esclarecimento ao cliente em vez de
escalar.
"""

DEFAULT_SESSION_DB = Path("reports/TP5/evidencias/agent_sessions.db")


def build_agent_tp5(
    model: str | Model,
    *,
    tool_use_behavior: Any = "run_llm_again",
    tool_choice: str = "auto",
    reset_tool_choice: bool = True,
    name: str | None = None,
) -> Agent[AgentContext]:
    """Agente TP5 com as duas ferramentas e comportamento configurável.

    Padrões reproduzem o comportamento "padrão" do SDK: `run_llm_again` (o modelo
    roda de novo após a ferramenta para compor a resposta) e `tool_choice="auto"`
    (o modelo decide qual ferramenta usar).
    """
    return Agent(
        name=name or "Fintech Guard — atendimento TP5",
        instructions=SYSTEM_PROMPT_TP5,
        model=model,
        tools=[classify_message, consult_faq, escalate_to_human],
        model_settings=ModelSettings(
            tool_choice=tool_choice, parallel_tool_calls=False, store=False
        ),
        tool_use_behavior=tool_use_behavior,
        reset_tool_choice=reset_tool_choice,
    )


# ---- Builders de conveniência para a demonstração da rubrica 3 -------------------

def build_default_agent(model: str | Model) -> Agent[AgentContext]:
    """Comportamento padrão: o modelo roda de novo após a ferramenta (compõe texto)."""
    return build_agent_tp5(model, tool_use_behavior="run_llm_again", tool_choice="classify_message",
                           name="TP5 — padrão (run_llm_again)")


def build_stop_on_first_tool_agent(model: str | Model) -> Agent[AgentContext]:
    """stop_on_first_tool: o ciclo encerra assim que a ferramenta de classificação
    retorna; a saída final é o próprio resultado da ferramenta, sem nova chamada ao
    modelo. Comparar com `build_default_agent` isola o efeito de tool_use_behavior
    (mesmo tool_choice="classify_message" nos dois)."""
    return build_agent_tp5(model, tool_use_behavior="stop_on_first_tool", tool_choice="classify_message",
                           name="TP5 — stop_on_first_tool")


def build_auto_tool_choice_agent(model: str | Model) -> Agent[AgentContext]:
    """tool_choice="auto": o modelo decide qual ferramenta (ou nenhuma) usar."""
    return build_agent_tp5(model, tool_choice="auto", name="TP5 — tool_choice=auto")


def build_forced_faq_agent(model: str | Model) -> Agent[AgentContext]:
    """tool_choice="consult_faq": força o uso da ferramenta de FAQ no primeiro
    passo, independentemente do texto. Comparar com `build_auto_tool_choice_agent`
    isola o efeito de tool_choice."""
    return build_agent_tp5(model, tool_choice="consult_faq", name="TP5 — tool_choice=consult_faq")


# ---- Memória persistente (rubrica 1) --------------------------------------------

def make_session(conversation_id: str, db_path: str | Path = DEFAULT_SESSION_DB) -> SQLiteSession:
    """Cria uma SQLiteSession ligada a um arquivo .db e a um conversation_id.

    Reabrir o programa com o MESMO db_path e o MESMO conversation_id recupera o
    histórico automaticamente — é o que comprova a persistência entre execuções.
    """
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return SQLiteSession(conversation_id, str(path))


async def run_turn_persistent(
    agent: Agent[AgentContext],
    context: AgentContext,
    text: str,
    session: SQLiteSession,
    max_turns: int = 6,
):
    """Executa um turno usando a memória persistente da sessão.

    Passa apenas a nova mensagem do usuário: o SDK antepõe o histórico guardado
    na SQLiteSession e grava os novos itens ao final. Não se passa histórico à mão.
    """
    context.current_text = validate_text(text)
    event_start = len(context.events)
    result = await Runner.run(
        agent,
        [{"role": "user", "content": text}],
        context=context,
        session=session,
        max_turns=max_turns,
        run_config=RunConfig(tracing_disabled=True, trace_include_sensitive_data=False),
    )
    events = context.events[event_start:]
    return result, events


async def classification_events(context: AgentContext, since: int = 0) -> list[dict]:
    """Eventos de classificação 'ok' registrados no contexto (para auditar o turno)."""
    return [event for event in context.events[since:]
            if event.get("status") == "ok" and "classification" in event]


__all__ = [
    "SYSTEM_PROMPT_TP5",
    "build_agent_tp5",
    "build_default_agent",
    "build_stop_on_first_tool_agent",
    "build_auto_tool_choice_agent",
    "build_forced_faq_agent",
    "make_session",
    "run_turn_persistent",
    "DEFAULT_SESSION_DB",
    "ClassificationUnavailable",
]
