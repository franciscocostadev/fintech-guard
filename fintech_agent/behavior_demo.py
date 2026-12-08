"""Demonstração de tool_use_behavior e tool_choice vs. padrão (TP5, rubrica 3).

Roda a MESMA mensagem em quatro configurações e tabula a diferença observável:
número de chamadas ao modelo (len(result.raw_responses)), ferramenta(s) usada(s)
e o formato da saída final.

Grupo A — tool_use_behavior (mesmo tool_choice="classify_message"):
    * padrão (run_llm_again): após a ferramenta, o modelo roda de novo e COMPÕE
      uma resposta em texto  -> ~2 chamadas ao modelo.
    * stop_on_first_tool: o ciclo ENCERRA após a ferramenta; a saída final é o
      próprio JSON da ferramenta -> 1 chamada ao modelo.

Grupo B — tool_choice (mesmo tool_use_behavior padrão):
    * auto: o modelo DECIDE qual ferramenta usar.
    * consult_faq (forçado): a primeira ferramenta é sempre o FAQ.

Executar (ambiente do agente, com as variáveis de OPENAI e FINTECH_API_TOKEN):
    python -m fintech_agent.behavior_demo \
        --message "Perdi meu cartão, preciso bloquear pelo canal oficial." \
        --output reports/TP5/evidencias/behavior_demo.json
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from agents import RunConfig, Runner

from .agent_tp5 import (
    build_auto_tool_choice_agent,
    build_default_agent,
    build_forced_faq_agent,
    build_stop_on_first_tool_agent,
)
from .runtime import AgentConfig, AgentContext, ClassificationUnavailable, ConfigurationError, make_client, validate_text

DEFAULT_MESSAGE = "Perdi meu cartão, preciso bloquear pelo canal oficial."


async def _run_once(agent, context: AgentContext, text: str) -> dict:
    context.current_text = validate_text(text)
    start = len(context.events)
    result = await Runner.run(
        agent, [{"role": "user", "content": text}], context=context, max_turns=6,
        run_config=RunConfig(tracing_disabled=True, trace_include_sensitive_data=False),
    )
    events = context.events[start:]
    tools_used = [e.get("tool", "classify_message") if "tool" in e or "classification" in e else "?"
                  for e in events]
    return {
        "model_calls": len(result.raw_responses),
        "tools_used": tools_used,
        "final_output": str(result.final_output),
    }


async def run_comparison(config: AgentConfig, message: str) -> dict:
    scenarios = {
        "A_padrao_run_llm_again": build_default_agent(config.model),
        "A_stop_on_first_tool": build_stop_on_first_tool_agent(config.model),
        "B_tool_choice_auto": build_auto_tool_choice_agent(config.model),
        "B_tool_choice_forced_faq": build_forced_faq_agent(config.model),
    }
    results = {}
    async with make_client() as client:
        for key, agent in scenarios.items():
            context = AgentContext(config, client)  # contexto limpo por cenário
            results[key] = await _run_once(agent, context, message)
    return {
        "execution": "real_openai_and_http_api",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "model": config.model,
        "message": message,
        "scenarios": results,
    }


def print_table(report: dict) -> None:
    rows = report["scenarios"]
    print(f"\nMensagem: {report['message']}\nModelo: {report['model']}\n")
    print(f"{'cenário':<28} {'chamadas ao modelo':>19} {'ferramentas':<22} saída final (resumo)")
    print("-" * 100)
    for key, data in rows.items():
        out = data["final_output"].replace("\n", " ")
        out = (out[:40] + "…") if len(out) > 40 else out
        tools = ",".join(data["tools_used"]) or "(nenhuma)"
        print(f"{key:<28} {data['model_calls']:>19} {tools:<22} {out}")
    print("\nLeitura esperada: stop_on_first_tool faz 1 chamada ao modelo e devolve o JSON "
          "da ferramenta;\no padrão faz ~2 e devolve texto. Forçar tool_choice=consult_faq "
          "muda a ferramenta usada vs. auto.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--message", default=DEFAULT_MESSAGE)
    parser.add_argument("--output", type=Path, help="Arquivo JSON de evidência (opcional).")
    args = parser.parse_args()
    try:
        config = AgentConfig.from_environment()
        report = asyncio.run(run_comparison(config, args.message))
    except (ConfigurationError, ClassificationUnavailable) as exc:
        print("Demonstração não concluída: " + str(exc), file=sys.stderr)
        return 2
    except Exception:
        print("Demonstração não concluída: falha no provedor ou no ciclo do agente.", file=sys.stderr)
        return 3
    print_table(report)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"\nEvidência JSON gravada em {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
