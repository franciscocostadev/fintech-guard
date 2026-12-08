"""tool_use_behavior e tool_choice vs. padrão (TP5, rubrica 3) — offline, sem chave.

Mostra a diferença observável: com stop_on_first_tool o ciclo encerra após a
ferramenta (1 chamada ao modelo, saída = JSON da ferramenta); no padrão o modelo
roda de novo e compõe texto (2 chamadas). Também confirma a configuração de
tool_choice nos builders.
"""
import asyncio

import pytest
from agents import RunConfig, Runner

from fintech_agent.agent_tp5 import (
    build_auto_tool_choice_agent,
    build_default_agent,
    build_forced_faq_agent,
    build_stop_on_first_tool_agent,
)
from fintech_agent.runtime import AgentContext

from _tp5_support import ClassifyThenAnswerModel, classify_mock_client, config

MSG = "Perdi meu cartão, preciso bloquear."


def test_stop_on_first_tool_ends_after_tool_with_single_model_call():
    async def check():
        model = ClassifyThenAnswerModel()
        agent = build_stop_on_first_tool_agent(model)
        async with classify_mock_client() as client:
            ctx = AgentContext(config(), client)
            ctx.current_text = MSG
            result = await Runner.run(
                agent, [{"role": "user", "content": MSG}], context=ctx, max_turns=6,
                run_config=RunConfig(tracing_disabled=True, trace_include_sensitive_data=False),
            )
        assert len(result.raw_responses) == 1          # não roda o modelo de novo
        assert "lost_or_stolen_card" in str(result.final_output)  # saída = JSON da ferramenta
    asyncio.run(check())


def test_default_run_llm_again_composes_text_with_two_model_calls():
    async def check():
        model = ClassifyThenAnswerModel()
        agent = build_default_agent(model)
        async with classify_mock_client() as client:
            ctx = AgentContext(config(), client)
            ctx.current_text = MSG
            result = await Runner.run(
                agent, [{"role": "user", "content": MSG}], context=ctx, max_turns=6,
                run_config=RunConfig(tracing_disabled=True, trace_include_sensitive_data=False),
            )
        assert len(result.raw_responses) == 2          # roda de novo para compor
        assert str(result.final_output).startswith("Resposta simulada")
    asyncio.run(check())


def test_tool_choice_settings_on_builders():
    model = "offline-fake-model"
    assert build_auto_tool_choice_agent(model).model_settings.tool_choice == "auto"
    assert build_forced_faq_agent(model).model_settings.tool_choice == "consult_faq"
    assert build_default_agent(model).tool_use_behavior == "run_llm_again"
    assert build_stop_on_first_tool_agent(model).tool_use_behavior == "stop_on_first_tool"


def test_both_tools_registered_on_tp5_agent():
    agent = build_default_agent("offline-fake-model")
    names = {tool.name for tool in agent.tools}
    assert {"classify_message", "consult_faq"}.issubset(names)


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
