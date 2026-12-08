"""@function_tool `consult_faq`: FAQ bancário por categoria (TP5, rubrica 2).

Segunda ferramenta do agente, com entrada tipada por modelo Pydantic
(`FAQQuery`). O OpenAI Agents SDK gera o schema da ferramenta a partir do
modelo, então a categoria é validada contra o enum fechado antes de qualquer
chamada de rede. A chamada HTTP real fica em `faq_client.fetch_faq` (via
`requests`), executada fora do event loop com `asyncio.to_thread`.
"""
from __future__ import annotations

import asyncio
import json

from agents import RunContextWrapper, function_tool

from .faq_client import FAQUnavailable, fetch_faq
from .faq_models import FAQQuery


@function_tool
async def consult_faq(ctx: RunContextWrapper, query: FAQQuery) -> str:
    """Consulta o FAQ de atendimento bancário por categoria.

    Use para dúvidas gerais de atendimento: cartões, transferências, conta,
    segurança, investimentos, taxas e faturas. Não use para dados pessoais,
    saldo, operações financeiras ou recomendação personalizada de investimento.

    Args:
        query: Categoria do FAQ (obrigatória, conjunto fechado) e um tópico
            opcional para refinar a busca dentro da categoria.
    """
    try:
        result = await asyncio.to_thread(fetch_faq, query)
        event = {"tool": "consult_faq", "status": "ok", "faq": result}
    except FAQUnavailable as exc:
        event = {"tool": "consult_faq", "status": "unavailable", "reason": str(exc)}
    # Registra o evento no contexto do agente, quando houver (mesmo log usado por classify_message).
    events = getattr(getattr(ctx, "context", None), "events", None)
    if isinstance(events, list):
        events.append(event)
    return json.dumps(event, ensure_ascii=False, allow_nan=False)
