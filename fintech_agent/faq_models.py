"""Modelos Pydantic tipados para a ferramenta de FAQ do atendimento (TP5).

Define a taxonomia fechada de categorias de FAQ e o schema de entrada da
@function_tool `consult_faq`. O schema é gerado a partir destes modelos pelo
OpenAI Agents SDK, então a validação de tipo acontece antes de qualquer chamada
de rede.
"""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class FAQCategory(str, Enum):
    """Categorias de FAQ suportadas pelo atendimento do Fintech Guard.

    Conjunto fechado: o modelo recusa qualquer valor fora desta lista, evitando
    que o agente invente uma categoria. Os valores são usados como parâmetro
    `category` da API de FAQ simulada.
    """

    CARTOES = "cartoes"
    TRANSFERENCIAS = "transferencias"
    CONTA = "conta"
    SEGURANCA = "seguranca"
    INVESTIMENTOS = "investimentos"
    TAXAS = "taxas"
    FATURAS = "faturas"


class FAQQuery(BaseModel):
    """Entrada tipada da ferramenta de FAQ.

    `category` é obrigatória e restrita ao enum. `topic` é um texto curto e
    opcional para refinar a busca dentro da categoria; é limitado em tamanho e
    não pode conter quebras de linha, reduzindo a superfície para injeção de
    instruções vindas do conteúdo do usuário.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    category: FAQCategory = Field(
        description="Categoria do FAQ bancário a consultar (conjunto fechado)."
    )
    topic: str | None = Field(
        default=None,
        max_length=120,
        description="Palavra-chave opcional para refinar a busca dentro da categoria.",
    )

    @property
    def normalized_topic(self) -> str | None:
        if self.topic is None:
            return None
        cleaned = " ".join(self.topic.split())
        return cleaned or None
