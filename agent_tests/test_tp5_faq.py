"""Segunda ferramenta: FAQ por categoria com input Pydantic (TP5, rubrica 2).

As partes de modelo e cliente rodam sem o SDK (só pydantic/requests + o stub de
FAQ num thread). O teste de schema da ferramenta usa o OpenAI Agents SDK, mas não
precisa de chave nem de rede.
"""
import threading

import pytest

from fintech_agent.faq_client import FAQUnavailable, fetch_faq, validate_faq_base_url
from fintech_agent.faq_models import FAQCategory, FAQQuery
from fintech_agent.faq_service import serve


@pytest.fixture()
def faq_url():
    httpd = serve("127.0.0.1", 0)  # porta efêmera
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    host, port = httpd.server_address
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        httpd.shutdown()
        httpd.server_close()


@pytest.mark.parametrize("bad", ["cripto", "", "CARTOES", "cartões"])
def test_faq_query_rejects_category_outside_enum(bad):
    with pytest.raises(Exception):
        FAQQuery(category=bad)


def test_faq_query_accepts_enum_and_optional_topic():
    q = FAQQuery(category=FAQCategory.CARTOES)
    assert q.category is FAQCategory.CARTOES and q.topic is None
    q2 = FAQQuery(category=FAQCategory.SEGURANCA, topic="  golpe  ")
    assert q2.normalized_topic == "golpe"


def test_faq_query_rejects_oversized_topic_and_extra_fields():
    with pytest.raises(Exception):
        FAQQuery(category=FAQCategory.CONTA, topic="x" * 121)
    with pytest.raises(Exception):
        FAQQuery(category=FAQCategory.CONTA, extra="nope")


def test_fetch_faq_returns_validated_items(faq_url):
    result = fetch_faq(FAQQuery(category=FAQCategory.CARTOES), faq_url)
    assert result["category"] == "cartoes"
    assert result["items"] and all({"question", "answer"} == set(i) for i in result["items"])


def test_fetch_faq_topic_filters_within_category(faq_url):
    result = fetch_faq(FAQQuery(category=FAQCategory.SEGURANCA, topic="golpe"), faq_url)
    assert any("golpe" in i["question"].casefold() or "golpe" in i["answer"].casefold()
               for i in result["items"])


@pytest.mark.parametrize("bad", ["http://example.com", "https://u:p@x.com",
                                 "http://127.0.0.1:8099/path", "http://127.0.0.1:8099?a=1"])
def test_insecure_or_ambiguous_faq_origin_rejected(bad):
    with pytest.raises(FAQUnavailable):
        validate_faq_base_url(bad)


def test_consult_faq_tool_schema_exposes_pydantic_fields():
    # Importado aqui porque depende do SDK (agents); não precisa de chave.
    from fintech_agent.agent_tp5 import build_default_agent
    agent = build_default_agent("offline-fake-model")
    faq_tool = next(t for t in agent.tools if t.name == "consult_faq")
    schema = faq_tool.params_json_schema
    text = str(schema)
    assert "category" in text and "topic" in text


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
