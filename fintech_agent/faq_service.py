"""API externa SIMULADA de FAQ bancário (apenas para a demonstração do TP5).

Servidor HTTP mínimo da biblioteca padrão (sem dependências extras) que responde
a ferramenta `consult_faq`. Não faz parte da API do Fintech Guard (escopo do
Integrante B) — é um serviço independente que representa um provedor externo de
FAQ, para o agente ter uma segunda ferramenta real para chamar via `requests`.

Executar:
    python -m fintech_agent.faq_service --host 127.0.0.1 --port 8099

Rotas (somente GET, resposta sempre JSON):
    GET /health                 -> {"status": "ok"}
    GET /faq/categories         -> {"categories": [...]}
    GET /faq?category=<cat>     -> {"category": cat, "items": [{question, answer}]}
        &topic=<palavra>        -> filtra itens por substring (opcional)
"""
from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

# Conteúdo canônico, estático e em português. Informações gerais de atendimento;
# nenhuma orientação personalizada de investimento e nenhum dado sensível.
FAQ_DATA: dict[str, list[dict[str, str]]] = {
    "cartoes": [
        {"question": "Como bloqueio um cartão perdido ou roubado?",
         "answer": "Use o app oficial em Cartões > Bloquear, ou ligue para a central 24h impressa no verso do cartão."},
        {"question": "Como solicito a segunda via do cartão?",
         "answer": "No app, em Cartões > Segunda via; a entrega segue o prazo informado na solicitação."},
        {"question": "Como desbloqueio um cartão novo?",
         "answer": "O desbloqueio é feito no app, em Cartões > Desbloquear, com os dados do cartão recebido."},
    ],
    "transferencias": [
        {"question": "Qual o limite de Pix?",
         "answer": "O limite é configurável no app, em Pix > Limites; alterações para aumento podem ter prazo de análise."},
        {"question": "Como agendo uma transferência?",
         "answer": "Em Transferências, escolha a data desejada antes de confirmar; o agendamento aparece em Transações futuras."},
        {"question": "Transferência não chegou ao destinatário, o que faço?",
         "answer": "Confira o comprovante e o status em Transações; se constar concluída e não creditada, registre um atendimento."},
    ],
    "conta": [
        {"question": "Como atualizo meus dados cadastrais?",
         "answer": "No app, em Perfil > Dados cadastrais; algumas alterações exigem reautenticação."},
        {"question": "Como encerro minha conta?",
         "answer": "Solicite o encerramento em Perfil > Encerrar conta, após quitar pendências e zerar o saldo."},
    ],
    "seguranca": [
        {"question": "Recebi uma mensagem suspeita pedindo meus dados. É golpe?",
         "answer": "O banco nunca pede senha, código ou número completo do cartão por mensagem. Não clique em links e registre o contato suspeito."},
        {"question": "Como torno minha conta mais segura?",
         "answer": "Ative a verificação em duas etapas, use senha forte e exclusiva e mantenha o app atualizado."},
    ],
    "investimentos": [
        {"question": "Quais tipos de investimento estão disponíveis?",
         "answer": "A plataforma lista produtos por categoria em Investimentos; cada produto traz prazo, risco e rentabilidade de forma informativa."},
        {"question": "O atendimento recomenda em que investir?",
         "answer": "O atendimento fornece informações gerais e educativas; recomendações personalizadas dependem de análise de perfil com um assessor habilitado."},
    ],
    "taxas": [
        {"question": "Quais são as tarifas da conta?",
         "answer": "As tarifas vigentes ficam em Perfil > Tarifas; a tabela traz cada serviço e seu valor."},
        {"question": "Existe anuidade no cartão?",
         "answer": "A anuidade, quando aplicável, consta na proposta do cartão e em Cartões > Detalhes."},
    ],
    "faturas": [
        {"question": "Onde vejo a fatura do cartão de crédito?",
         "answer": "No app, em Cartões > Faturas; é possível ver a atual e as anteriores e baixar o PDF."},
        {"question": "Como pago a fatura?",
         "answer": "Pague pelo código de barras da fatura ou por débito em conta, na data de vencimento informada."},
    ],
}

CATEGORIES = tuple(FAQ_DATA.keys())


def lookup(category: str, topic: str | None) -> list[dict[str, str]]:
    """Itens da categoria, opcionalmente filtrados por substring (case-insensitive)."""
    items = FAQ_DATA.get(category, [])
    if not topic:
        return items
    needle = topic.casefold()
    filtered = [item for item in items
                if needle in item["question"].casefold() or needle in item["answer"].casefold()]
    return filtered or items  # sem correspondência: devolve a categoria inteira


class FAQHandler(BaseHTTPRequestHandler):
    server_version = "FAQStub/1.0"

    def _send(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 (nome exigido pela BaseHTTPRequestHandler)
        parts = urlsplit(self.path)
        path = parts.path.rstrip("/") or "/"
        query = parse_qs(parts.query)
        if path == "/health":
            return self._send(200, {"status": "ok"})
        if path == "/faq/categories":
            return self._send(200, {"categories": list(CATEGORIES)})
        if path == "/faq":
            category = (query.get("category") or [""])[0]
            topic = (query.get("topic") or [None])[0]
            if not category:
                return self._send(400, {"error": "missing_category", "categories": list(CATEGORIES)})
            if category not in FAQ_DATA:
                return self._send(404, {"error": "unknown_category", "categories": list(CATEGORIES)})
            return self._send(200, {"category": category, "items": lookup(category, topic)})
        return self._send(404, {"error": "not_found"})

    def log_message(self, *args) -> None:  # silencia o log por requisição no stdout
        return


def serve(host: str = "127.0.0.1", port: int = 8099) -> ThreadingHTTPServer:
    """Cria e devolve o servidor já em escuta (sem bloquear). Chame serve_forever()."""
    return ThreadingHTTPServer((host, port), FAQHandler)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8099)
    args = parser.parse_args()
    httpd = serve(args.host, args.port)
    print(f"FAQ simulado em http://{args.host}:{args.port} (Ctrl+C para parar)")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando FAQ simulado.")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
