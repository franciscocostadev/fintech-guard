"""Tratamento de incerteza pelo agente (TP5 — recomendação do TP4).

Dá ao agente uma saída explícita quando ele NÃO deve adivinhar: pedir
esclarecimento ao cliente ou encaminhar para um atendente humano. A decisão é do
modelo, guiada pela política no prompt (ver `agent_tp5.SYSTEM_PROMPT_TP5`), mas o
critério quantitativo fica aqui, em `assess_uncertainty`, para ser testável sem
LLM e reutilizável.

Dois gatilhos objetivos, derivados das limitações medidas do classificador
(ver reports/TP5/validacao_portugues.md e calibracao_seguranca.md):

- intenção com probabilidade < LOW_INTENT_CONFIDENCE (classificação frágil);
- análise de segurança sinalizando ameaça ou entrada fora do vocabulário
  (probabilidade não informativa).
"""
from __future__ import annotations

import json

from agents import RunContextWrapper, function_tool

# Limiar de "confiança muito baixa" na intenção. Calibrado para o classificador
# BANKING77 (77 classes), NÃO escolhido de forma arbitrária: predições corretas em
# domínio (inglês) observadas ficam em ~0,30-0,40 (ex.: lost_or_stolen_card 0,32,
# card_arrival 0,38), enquanto entrada fora de domínio (português) colapsa para
# ~0,03, perto do palpite uniforme (1/77 ≈ 0,013). 0,15 separa os dois regimes:
# deixa passar a predição confiante e escala só o que está perto do aleatório.
# Ver reports/TP5/evidencias/demonstracoes/ e validacao_portugues.md.
LOW_INTENT_CONFIDENCE = 0.15
# Probabilidade default do modelo para entrada fora do vocabulário (vetor TF-IDF
# nulo); ver reports/TP5/validacao_portugues.md. Score ~nesse valor = não informativo.
OOV_DEFAULT_THREAT_PROB = 0.4711
OOV_TOLERANCE = 0.01


def assess_uncertainty(classification: dict) -> dict:
    """Decide se o agente deveria escalar/pedir esclarecimento, e por quê.

    Recebe o bloco `classification` do evento de classify_message
    (`{"intent", "probability", "security": {...}}`). Retorna
    `{"uncertain": bool, "reasons": [...], "recommended_action": ...}`.
    """
    reasons: list[str] = []
    intent_prob = classification.get("probability")
    if isinstance(intent_prob, (int, float)) and intent_prob < LOW_INTENT_CONFIDENCE:
        reasons.append(f"intencao_baixa_confianca(<{LOW_INTENT_CONFIDENCE})")

    security = classification.get("security") or {}
    if security.get("label") == "threat":
        reasons.append("seguranca_sinalizou_ameaca")
    threat_prob = (security.get("probabilities") or {}).get("threat")
    if isinstance(threat_prob, (int, float)) and abs(threat_prob - OOV_DEFAULT_THREAT_PROB) <= OOV_TOLERANCE:
        reasons.append("seguranca_fora_do_vocabulario(score_nao_informativo)")

    action = "escalate_or_clarify" if reasons else "proceed"
    return {"uncertain": bool(reasons), "reasons": reasons, "recommended_action": action}


@function_tool
async def escalate_to_human(ctx: RunContextWrapper, reason: str, summary: str) -> str:
    """Encaminha o atendimento a um atendente humano quando o agente está incerto.

    Use quando a intenção vier com baixa confiança, quando a análise de segurança
    indicar ameaça ou entrada que o modelo não consegue avaliar, ou quando o pedido
    estiver fora do que as ferramentas cobrem. Não invente resposta nesses casos.

    Args:
        reason: Motivo objetivo do encaminhamento (ex.: baixa confiança, suspeita
            de golpe, pedido fora de escopo).
        summary: Resumo curto e neutro do pedido do cliente para o atendente, sem
            dados sensíveis.
    """
    event = {
        "tool": "escalate_to_human",
        "status": "escalated",
        "reason": reason,
        "summary": summary,
    }
    events = getattr(getattr(ctx, "context", None), "events", None)
    if isinstance(events, list):
        events.append(event)
    # Mensagem ao cliente: encaminhamento transparente, sem adivinhação.
    message = ("Para garantir um atendimento seguro, vou encaminhar você a um "
               "atendente humano. Se preferir, pode me dar mais detalhes do seu pedido.")
    return json.dumps({"customer_message": message, **event}, ensure_ascii=False, allow_nan=False)


__all__ = ["escalate_to_human", "assess_uncertainty", "LOW_INTENT_CONFIDENCE", "OOV_DEFAULT_THREAT_PROB"]
