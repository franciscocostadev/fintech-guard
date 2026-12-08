"""Demonstração de memória PERSISTENTE entre execuções (TP5, rubrica 1 e 4).

Cada execução roda UM turno e grava o histórico numa SQLiteSession em arquivo.
Rodando o programa de novo com o mesmo --conversation-id e --db, o agente
retoma o contexto anterior — feche e reabra que o histórico persiste.

Exemplos (ambiente do agente, com OPENAI_API_KEY/OPENAI_MODEL/FINTECH_API_TOKEN):
    # turno 1
    python -m fintech_agent.session_demo --conversation-id cliente-001 \
        "Perdi meu cartão, como bloqueio pelo canal oficial?"
    # feche e reabra -> turno 2 no MESMO conversation-id (lembra do cartão)
    python -m fintech_agent.session_demo --conversation-id cliente-001 \
        "E quando chega a segunda via?"
    # inspecionar o histórico guardado (NÃO precisa de chave nem rede)
    python -m fintech_agent.session_demo --conversation-id cliente-001 --show-history
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from .agent_tp5 import DEFAULT_SESSION_DB, build_agent_tp5, make_session, run_turn_persistent
from .runtime import AgentConfig, AgentContext, ClassificationUnavailable, ConfigurationError, make_client


async def show_history(conversation_id: str, db_path: Path) -> int:
    """Imprime o histórico guardado da conversa. Não chama o modelo nem a rede."""
    session = make_session(conversation_id, db_path)
    items = await session.get_items()
    print(f"conversation_id={conversation_id} | db={db_path} | itens guardados: {len(items)}")
    for index, item in enumerate(items, start=1):
        role = item.get("role") or item.get("type") or "?"
        content = item.get("content")
        if isinstance(content, list):
            content = " ".join(part.get("text", "") for part in content if isinstance(part, dict))
        text = (str(content) if content is not None else json.dumps(item, ensure_ascii=False))
        print(f"  {index:>2}. [{role}] {text[:200]}")
    return 0


async def run_one_turn(conversation_id: str, db_path: Path, message: str, reset: bool) -> int:
    config = AgentConfig.from_environment()
    agent = build_agent_tp5(config.model)
    session = make_session(conversation_id, db_path)
    if reset:
        await session.clear_session()
        print("Sessão limpa antes do turno.")
    async with make_client() as client:
        context = AgentContext(config, client)
        result, events = await run_turn_persistent(agent, context, message, session)
    stored = await session.get_items()
    intents = [e["classification"]["intent"] for e in events if e.get("status") == "ok" and "classification" in e]
    faqs = [e["faq"]["category"] for e in events if e.get("tool") == "consult_faq" and e.get("status") == "ok"]
    print(f"[{conversation_id}] usuário: {message}")
    print(f"[{conversation_id}] agente : {result.final_output}")
    if intents:
        print(f"  intenção(ões) classificada(s): {', '.join(intents)}")
    if faqs:
        print(f"  FAQ consultado(s): {', '.join(faqs)}")
    print(f"  itens agora guardados na sessão: {len(stored)} (persistem após fechar o programa)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("message", nargs="?", help="Mensagem do cliente para este turno.")
    parser.add_argument("--conversation-id", required=True, help="ID da conversa (a chave da memória persistente).")
    parser.add_argument("--db", type=Path, default=DEFAULT_SESSION_DB, help="Arquivo SQLite da sessão.")
    parser.add_argument("--show-history", action="store_true", help="Só imprime o histórico guardado (sem chave/rede).")
    parser.add_argument("--reset", action="store_true", help="Limpa a sessão antes do turno.")
    args = parser.parse_args()

    try:
        if args.show_history:
            return asyncio.run(show_history(args.conversation_id, args.db))
        if not args.message:
            print("Informe a mensagem do turno ou use --show-history.", file=sys.stderr)
            return 2
        return asyncio.run(run_one_turn(args.conversation_id, args.db, args.message, args.reset))
    except (ConfigurationError, ClassificationUnavailable) as exc:
        print("Turno não concluído: " + str(exc), file=sys.stderr)
        return 2
    except Exception:
        print("Turno não concluído: falha no provedor ou no ciclo do agente. "
              "Confira configuração, acesso ao modelo e a API /classify.", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
