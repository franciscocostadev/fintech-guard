"""Apoio aos testes offline do TP5: provedor falso determinístico e fixtures.

Não é coletado pelo pytest (prefixo _). Reusa o padrão do test_agent.py do TP4:
Runner REAL do OpenAI Agents SDK, com `Model` falso e transporte HTTP simulado,
então nenhum teste depende de chave OpenAI ou de rede.
"""
from __future__ import annotations

import copy
import json

import httpx2 as httpx
from agents import Model
from agents.items import ModelResponse
from agents.usage import Usage
from openai.types.responses import ResponseFunctionToolCall, ResponseOutputMessage, ResponseOutputText

from fintech_agent.runtime import AgentConfig

TOKEN = "synthetic-test-token-never-valid"

PAYLOAD = {
    "task": "banking_intent_with_security", "intent": "lost_or_stolen_card", "probability": 0.7,
    "model_version": "tp4-banking77-v1",
    "security": {"task": "security_binary", "label": "benign", "probability": 0.8,
                 "probabilities": {"benign": 0.8, "threat": 0.2}, "model_version": "tp4-security-binary-v1"},
}


def config() -> AgentConfig:
    return AgentConfig("offline-fake-model", "http://127.0.0.1:8000", TOKEN)


def classify_mock_client() -> httpx.AsyncClient:
    """Cliente httpx cujo /classify responde sempre o PAYLOAD (sem rede real)."""
    def handler(request):
        return httpx.Response(200, json=PAYLOAD)
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


class ClassifyThenAnswerModel(Model):
    """Provedor falso: 1ª chamada -> tool_call classify_message; 2ª -> texto.

    Registra uma cópia de cada `input` recebido em self.calls, para os testes
    inspecionarem o que o Runner enviou (inclusive o histórico vindo da sessão).
    """

    def __init__(self):
        self.calls = []

    async def get_response(self, system_instructions, input, model_settings, tools, output_schema,
                           handoffs, tracing, **kwargs):
        self.calls.append(copy.deepcopy(input))
        call_number = len(self.calls)
        if input[-1].get("type") == "function_call_output":
            event = json.loads(input[-1]["output"])
            intent = event.get("classification", {}).get("intent", "desconhecida")
            text = f"Resposta simulada para o cliente (intenção {intent})."
            output = [ResponseOutputMessage(
                id=f"msg_{call_number}", role="assistant", status="completed", type="message",
                content=[ResponseOutputText(type="output_text", text=text, annotations=[])],
            )]
        else:
            message = next(item["content"] for item in reversed(input) if item.get("role") == "user")
            output = [ResponseFunctionToolCall(
                type="function_call", id=f"fc_{call_number}", call_id=f"call_{call_number}",
                name="classify_message", arguments=json.dumps({"text": message}), status="completed",
            )]
        return ModelResponse(output=output, usage=Usage(requests=1), response_id=f"response_{call_number}")

    async def stream_response(self, *args, **kwargs):
        raise NotImplementedError("Teste offline usa Runner.run sem streaming.")
        yield
