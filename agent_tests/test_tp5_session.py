"""Memória persistente com SQLiteSession (TP5, rubrica 1) — offline, sem chave.

Prova que o histórico persiste em arquivo e é retomado quando a sessão é reaberta
(simula fechar e reabrir o programa criando um novo objeto SQLiteSession sobre o
mesmo arquivo e o mesmo conversation_id).
"""
import asyncio
import json

import pytest

from fintech_agent.agent_tp5 import build_agent_tp5, make_session, run_turn_persistent
from fintech_agent.runtime import AgentContext

from _tp5_support import ClassifyThenAnswerModel, classify_mock_client, config

MSG1 = "Perdi meu cartão, como bloqueio pelo canal oficial?"
MSG2 = "E quando chega a segunda via?"


def test_sqlite_session_persists_history_between_sessions(tmp_path):
    async def check():
        db = tmp_path / "sessions.db"
        model = ClassifyThenAnswerModel()
        agent = build_agent_tp5(model)
        async with classify_mock_client() as client:
            # Turno 1 numa sessão
            session1 = make_session("cliente-persist", db)
            await session1.clear_session()
            ctx1 = AgentContext(config(), client)
            result1, events1 = await run_turn_persistent(agent, ctx1, MSG1, session1)
            stored_after_turn1 = await session1.get_items()
            assert len(stored_after_turn1) >= 2  # usuário + saída(s) do modelo
            assert any(e["status"] == "ok" for e in events1)

            # "Fecha e reabre": NOVO objeto de sessão sobre o MESMO arquivo e id
            session2 = make_session("cliente-persist", db)
            reopened = await session2.get_items()
            assert reopened == stored_after_turn1  # histórico persistiu em disco

            # Turno 2 — o Runner deve antepor o histórico guardado
            calls_before = len(model.calls)
            ctx2 = AgentContext(config(), client)
            await run_turn_persistent(agent, ctx2, MSG2, session2)
            first_input_of_turn2 = model.calls[calls_before]
            assert MSG1 in json.dumps(first_input_of_turn2, ensure_ascii=False)
            assert len(await session2.get_items()) > len(stored_after_turn1)
    asyncio.run(check())


def test_distinct_conversation_ids_do_not_share_memory(tmp_path):
    async def check():
        db = tmp_path / "sessions.db"
        model = ClassifyThenAnswerModel()
        agent = build_agent_tp5(model)
        async with classify_mock_client() as client:
            session_a = make_session("conta-A", db)
            session_b = make_session("conta-B", db)
            await session_a.clear_session()
            await session_b.clear_session()
            ctx = AgentContext(config(), client)
            await run_turn_persistent(agent, ctx, MSG1, session_a)
            # B não enxerga o histórico de A (mesmo arquivo, id diferente)
            assert await session_b.get_items() == []
    asyncio.run(check())


def test_clear_session_removes_persisted_history(tmp_path):
    async def check():
        db = tmp_path / "sessions.db"
        model = ClassifyThenAnswerModel()
        agent = build_agent_tp5(model)
        async with classify_mock_client() as client:
            session = make_session("cliente-reset", db)
            ctx = AgentContext(config(), client)
            await run_turn_persistent(agent, ctx, MSG1, session)
            assert len(await session.get_items()) >= 2
            await session.clear_session()
            assert await session.get_items() == []
    asyncio.run(check())


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
