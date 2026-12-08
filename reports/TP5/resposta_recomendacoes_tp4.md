# Resposta às recomendações do TP4

O TP4 veio com onze sugestões de aprimoramento. Este documento registra o que foi
feito sobre cada uma no TP5 e aponta a evidência. As medições novas (calibração e
validação em português) foram geradas com scripts reprodutíveis no pacote
[`evaluation/`](../../evaluation/), rodando com o venv de dados.

| # | Recomendação do TP4 | O que foi feito | Evidência |
| --- | --- | --- | --- |
| 1 | Calibração das probabilidades (Brier, ECE) | **Medido** no split de teste do modelo de segurança | [calibracao_seguranca.md](calibracao_seguranca.md) — Brier 0,0189 · ECE 0,0908 · MCE 0,4305 |
| 2 | Rejeição de intenção desconhecida (fora do domínio) | Critério de incerteza + detecção de entrada fora do vocabulário; correção de modelo proposta | [escalate_tool.py](../../fintech_agent/escalate_tool.py) (`assess_uncertainty`) · [resposta-colega.md (V1)](../../pentest/resposta-colega.md) |
| 3 | Tratamento de incerteza pelo agente (esclarecer/escalar) | **Implementado**: ferramenta `escalate_to_human` + política no prompt | [escalate_tool.py](../../fintech_agent/escalate_tool.py) · [agent_tp5.py](../../fintech_agent/agent_tp5.py) · [test_tp5_comportamento.py](../../agent_tests/test_tp5_comportamento.py) |
| 4 | Validação em português | **Conjunto curado pt-BR + medição** | [validacao_portugues.md](validacao_portugues.md) — 47 mensagens; OOV 20/47 na prob. default 0,4711 |
| 5 | Falsos positivos do classificador de segurança | **Medido** sobre mensagens legítimas de atendimento | [validacao_portugues.md](validacao_portugues.md) — falso positivo 6/35 (17%); recall pt-BR 0,42 |
| 6 | Bateria comportamental do agente | **Implementada**: contexto, indisponibilidade de tool, prompt injection, incerteza | [test_tp5_comportamento.py](../../agent_tests/test_tp5_comportamento.py) — 6 testes offline |
| 7 | Escopo do pentest: matriz de rastreabilidade | **Formalizada** (modalidade → alvo → ferramenta → evidência) | [relatorio-final.md (matriz)](../../pentest/relatorio-final.md) |
| 8 | Autorização: inexistência de função ≠ controle efetivo | Distinção explícita (sem superfície vs. controle que resistiu) | [resposta-colega.md](../../pentest/resposta-colega.md) · [relatorio-final.md](../../pentest/relatorio-final.md) |
| 9 | CVSS para fundamentar severidade | Vetor + score CVSS 3.1 por achado | [relatorio-final.md (seção c)](../../pentest/relatorio-final.md) |
| 10 | Sanitização de evidências | Tokens redigidos/truncados; chaves não versionadas | [pentest/.gitignore](../../pentest/.gitignore) · evidências |
| 11 | Consistência documental após integração | Mapa de entregas no README + limpeza das referências | [README (mapa TP5)](../../README.md) |

## Destaques das medições novas

**Calibração ([calibracao_seguranca.md](calibracao_seguranca.md)).** No teste em inglês
(in-domain) o modelo acerta tudo (acurácia 1,00) e o Brier é baixo (0,0189), mas o
**MCE de 0,43** mostra uma faixa de confiança bem descalibrada. É a ilustração
concreta do alerta do TP4: métrica alta no teste não prova confiabilidade das
probabilidades. Próximo passo: `CalibratedClassifierCV` e remedir.

**Validação em português ([validacao_portugues.md](validacao_portugues.md)).** Em
pt-BR o quadro muda: **20 das 47** mensagens caem fora do vocabulário e recebem a
**mesma** probabilidade default (0,4711) — exatamente o valor que a dupla adversária
observou na nossa API. O recall em golpes pt-BR fica em 0,42 e há 17% de falso
positivo em mensagens legítimas. Confirma, com número, por que o classificador de
segurança **não** deve ser usado como controle sobre texto em português sem antes
treinar com dados locais e adotar n-gramas de caractere.

**Incerteza no agente.** O agente agora tem `escalate_to_human` e uma política no
prompt: intenção com probabilidade baixa, suspeita de ameaça, score fora do
vocabulário ou pedido fora de escopo levam a encaminhar para um humano em vez de
adivinhar. O critério objetivo está em `assess_uncertainty`, testado sem LLM.

## O que segue em aberto (honestidade)

- A **calibração** foi medida, mas o `CalibratedClassifierCV` ainda não foi aplicado
  ao artefato em produção — é o próximo passo, não uma entrega fechada.
- O conjunto pt-BR tem 47 mensagens: serve para **demonstrar** o problema de idioma
  com número, não para treinar/validar um modelo de produção.
- A resistência a prompt injection é testada no **mecanismo** (texto tratado como
  dado, guard `message_changed`, campos extras proibidos); não substitui uma
  avaliação adversária contínua contra um LLM real.
