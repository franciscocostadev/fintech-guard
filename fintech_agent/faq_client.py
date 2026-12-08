"""Cliente HTTP da API de FAQ simulada, chamado via `requests` (TP5).

Separado da @function_tool para poder ser testado sem o OpenAI Agents SDK.
Segue o mesmo espírito de segurança do resto do agente: origem validada, sem
redirecionamentos, timeout fixo, resposta limitada em tamanho e validada antes
de ser devolvida ao modelo.
"""
from __future__ import annotations

import os
from urllib.parse import urlsplit

import requests

from .faq_models import FAQQuery

DEFAULT_FAQ_BASE_URL = "http://127.0.0.1:8099"
MAX_RESPONSE_BYTES = 32768
REQUEST_TIMEOUT = 5.0


class FAQUnavailable(RuntimeError):
    """Falha controlada da ferramenta de FAQ: carrega apenas um código público."""


def validate_faq_base_url(value: str) -> str:
    """Aceita somente uma origem sem credenciais/caminho/parâmetros.

    HTTPS é obrigatório fora do loopback local, como no cliente de classificação.
    """
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError as exc:
        raise FAQUnavailable("invalid_faq_base_url") from exc
    if (not parsed.hostname or parsed.username is not None or parsed.password is not None
            or parsed.path not in ("", "/") or parsed.query or parsed.fragment or port == 0):
        raise FAQUnavailable("invalid_faq_base_url")
    if parsed.scheme != "https" and not (
        parsed.scheme == "http" and parsed.hostname in ("localhost", "127.0.0.1", "::1")
    ):
        raise FAQUnavailable("invalid_faq_base_url")
    return value.rstrip("/")


def base_url_from_environment() -> str:
    return validate_faq_base_url(os.environ.get("FAQ_API_BASE_URL", DEFAULT_FAQ_BASE_URL))


def _validate_payload(payload: object, expected_category: str) -> dict:
    """Aceita somente o contrato acordado; não repassa dados arbitrários ao modelo."""
    if not isinstance(payload, dict) or set(payload) != {"category", "items"}:
        raise FAQUnavailable("invalid_response")
    if payload["category"] != expected_category or not isinstance(payload["items"], list):
        raise FAQUnavailable("invalid_response")
    items = []
    for item in payload["items"]:
        if not isinstance(item, dict) or set(item) != {"question", "answer"}:
            raise FAQUnavailable("invalid_response")
        if not isinstance(item["question"], str) or not isinstance(item["answer"], str):
            raise FAQUnavailable("invalid_response")
        items.append({"question": item["question"], "answer": item["answer"]})
    return {"category": expected_category, "items": items}


def fetch_faq(query: FAQQuery, base_url: str | None = None, timeout: float = REQUEST_TIMEOUT) -> dict:
    """Consulta a API de FAQ simulada e devolve `{category, items}` validado.

    `query` já vem validado pelo Pydantic (categoria no enum fechado). Erros de
    rede e HTTP viram `FAQUnavailable` com um código público, sem vazar corpo de
    resposta ou URL ao modelo.
    """
    origin = validate_faq_base_url(base_url) if base_url else base_url_from_environment()
    params = {"category": query.category.value}
    if query.normalized_topic:
        params["topic"] = query.normalized_topic
    try:
        response = requests.get(
            origin + "/faq", params=params, timeout=timeout,
            allow_redirects=False, headers={"Accept": "application/json"},
        )
    except requests.Timeout as exc:
        raise FAQUnavailable("timeout") from exc
    except requests.RequestException as exc:
        raise FAQUnavailable("connection_error") from exc
    if response.status_code == 404:
        raise FAQUnavailable("unknown_category")
    if response.status_code != 200:
        raise FAQUnavailable("faq_unavailable")
    if len(response.content) > MAX_RESPONSE_BYTES:
        raise FAQUnavailable("invalid_response")
    try:
        payload = response.json()
    except ValueError as exc:
        raise FAQUnavailable("invalid_response") from exc
    return _validate_payload(payload, query.category.value)
