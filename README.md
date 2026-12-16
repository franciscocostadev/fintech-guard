# Fintech Guard

O Fintech Guard é uma API para classificar mensagens de atendimento bancário e
sinalizar possíveis fraudes ou tentativas de engenharia social. A API usa JWT,
guarda as predições com SQLModel e verifica se o usuário pode consultar cada
registro. O endpoint `POST /classify` integra os modelos treinados (BANKING77 +
classificador de segurança), carregados na inicialização da API.

O repositório reúne a API com os controles OWASP auditados pelo OWASP ZAP e a
análise exploratória dos dados, organizada por entrega (TP1 a TP5). Veja
[Dados e EDA](#dados-e-eda).

## TP5 — mapa das entregas por item de rubrica

O TP5 tem duas frentes: o agente de atendimento, finalizado pelo Victor (Integrante A), e o pentest adversarial com a resposta ao colega, feito pelo Francisco (Integrante B). O agente está detalhado em [reports/TP5/agente_tp5.md](reports/TP5/agente_tp5.md) e o pentest em [pentest/README.md](pentest/README.md).

| Evidência obrigatória | Onde está no repositório |
| --- | --- |
| Memória persistente com `SQLiteSession` (contexto entre execuções) | [agent_tp5.py](fintech_agent/agent_tp5.py) (`make_session`/`run_turn_persistent`) · [session_demo.py](fintech_agent/session_demo.py) · [test_tp5_session.py](agent_tests/test_tp5_session.py) |
| `@function_tool` adicional com input Pydantic tipado | [faq_tool.py](fintech_agent/faq_tool.py) · [faq_models.py](fintech_agent/faq_models.py) · [faq_client.py](fintech_agent/faq_client.py) · [faq_service.py](fintech_agent/faq_service.py) (API simulada) · [test_tp5_faq.py](agent_tests/test_tp5_faq.py) |
| `tool_use_behavior` e `tool_choice` vs. padrão | [agent_tp5.py](fintech_agent/agent_tp5.py) (builders) · [behavior_demo.py](fintech_agent/behavior_demo.py) · [test_tp5_behavior.py](agent_tests/test_tp5_behavior.py) |
| Conversa com memória persistente demonstrável | [session_demo.py](fintech_agent/session_demo.py) (multi-turno, mesma `conversation-id`) · [agente_tp5.md](reports/TP5/agente_tp5.md) |
| Tratamento de incerteza (escalar p/ humano / esclarecer) | [escalate_tool.py](fintech_agent/escalate_tool.py) (`escalate_to_human` + `assess_uncertainty`) · política em [agent_tp5.py](fintech_agent/agent_tp5.py) |
| Bateria comportamental (contexto, tool indisponível, prompt injection, incerteza) | [test_tp5_comportamento.py](agent_tests/test_tp5_comportamento.py) |
| Calibração do classificador (Brier/ECE) | [calibracao_seguranca.md](reports/TP5/calibracao_seguranca.md) · [evaluation/calibracao_seguranca.py](evaluation/calibracao_seguranca.py) |
| Validação em português + falsos positivos | [validacao_portugues.md](reports/TP5/validacao_portugues.md) · [evaluation/validacao_portugues.py](evaluation/validacao_portugues.py) |
| Matriz de rastreabilidade do pentest | [relatorio-final.md](pentest/relatorio-final.md) (seção de matriz) |
| Resposta às 11 recomendações do TP4 | [resposta_recomendacoes_tp4.md](reports/TP5/resposta_recomendacoes_tp4.md) |
| Demonstrações integradas de execução (LLM real) | [reports/TP5/evidencias/demonstracoes/](reports/TP5/evidencias/demonstracoes/README.md) — memória persistente, FAQ no ciclo, contexto, `tool_use_behavior`/`tool_choice` |
| Justificativas de ferramentas (Burp) e ambiente (pentest local) | [justificativas-ferramentas-e-ambiente.pdf](pentest/justificativas-ferramentas-e-ambiente.pdf) |
| Evidência de testes do agente (offline, sem chave) | `pytest agent_tests/ -v` — **79 passed** ([test_tp5_session](agent_tests/test_tp5_session.py) · [test_tp5_behavior](agent_tests/test_tp5_behavior.py) · [test_tp5_faq](agent_tests/test_tp5_faq.py) · [test_tp5_comportamento](agent_tests/test_tp5_comportamento.py)) |
| Log de ataques de injeção (SQLmap, NoSQL/GraphQL, XSS) | [relatorio-final.md](pentest/relatorio-final.md) (seção de injeção) · [log-adversario-injecao.md](pentest/log-adversario-injecao.md) |
| Relatório técnico de pentest (seções obrigatórias, ≥3 vulns com CVSS e PoC) | [pentest/relatorio-final.md](pentest/relatorio-final.md) |
| Ataques avançados (mass assignment, race, WAF evasion, SSRF/XXE) | [relatorio-final.md](pentest/relatorio-final.md) · [log-adversario-avancado.md](pentest/log-adversario-avancado.md) |
| Resposta ao relatório recebido (causa raiz + correção por achado) | [pentest/resposta-colega.md](pentest/resposta-colega.md) |
| Alvo adversário e autorização por escrito | [registro_alvo.md](pentest/registro_alvo.md) |

## TP4 — mapa das entregas por item de rubrica

**API no ar:** https://fintech-guard.online · **Entregas do Integrante B (Francisco)** integradas à `main` em 21/11/2026 pelo [PR #8](https://github.com/franciscocostadev/fintech-guard/pull/8) (commit `006c519`).

| Item da rubrica | Onde está no repositório |
| --- | --- |
| Classificador TF-IDF + GridSearchCV | [notebook BANKING77](notebooks/TP4/banking77/01_classificacao_intencoes.ipynb) · [notebook segurança](notebooks/TP4/security/01_classificacao.ipynb) |
| Métricas: matriz de confusão, F1/classe, ROC-AUC | [figuras](reports/TP4/figures/) · [métricas BANKING77](reports/TP4/banking77/) · [classificacao.md](reports/TP4/classificacao.md) |
| Baseline (classe majoritária) + justificativa | [per_class_majority.csv](reports/TP4/banking77/per_class_majority.csv) · [classificacao_banking77.md](reports/TP4/classificacao_banking77.md) |
| `POST /classify` (JWT, intenção + probabilidade) | [classify.py](app/api/routes/classify.py) · [schemas](app/schemas/classify.py) |
| Modelo serializado + carregado no startup | [models/TP4/](models/TP4/) · [classifier.py](app/services/classifier.py) · [main.py](app/main.py) (lifespan) |
| Agente: `Agent`, `Runner`, `@function_tool` → `/classify` | [fintech_agent/runtime.py](fintech_agent/runtime.py) |
| Conversa de ≥3 turnos demonstrada | [agente_transcricao.json](reports/TP4/agente_transcricao.json) |
| ≥2 ataques JWT (jwt_tool) | [log-parcial, seção JWT](pentest/log-parcial-pentest.md) · [evidências](pentest/evidencias/jwt/) |
| Recon: Kiterunner + Nmap | [log-parcial, seção Recon](pentest/log-parcial-pentest.md) · [evidências](pentest/evidencias/recon/) |
| BOLA/BFLA/IDOR + fuzzing | [log-parcial](pentest/log-parcial-pentest.md) · [evidências](pentest/evidencias/) |
| Log parcial estruturado + hipóteses | [pentest/log-parcial-pentest.md](pentest/log-parcial-pentest.md) |
| Pentest adversário (API do colega) | [log-adversario-healthassist.md](pentest/log-adversario-healthassist.md) · [registro do alvo](pentest/registro_alvo.md) |
| Evidência de testes (`pytest tests/ -v`) | [evidencia_pytest.txt](reports/TP4/evidencia_pytest.txt) — 142 passed |
| Validação OpenAPI (contratos dos endpoints) | [openapi-validacao.md](reports/TP4/openapi-validacao.md) · [openapi.json](reports/TP4/openapi.json) |

## TP4: Dados e IA

O TP4 retoma as duas funções da proposta original: **identificar a intenção de
atendimento bancário com BANKING77** e **sinalizar conteúdo de ameaça com o dataset
de segurança**. Os modelos têm classes, probabilidades, versões e avaliações
separadas; um cliente legítimo pode estar relatando um golpe.

O [índice TP4](reports/TP4/README.md) reúne o
[notebook BANKING77 executado](notebooks/TP4/banking77/01_classificacao_intencoes.ipynb),
o [relatório das 77 intenções](reports/TP4/classificacao_banking77.md), os
[metadados do modelo bancário](models/TP4/banking77/metadata.json) e a
[conferência das 12 rubricas](reports/TP4/rubricas_TP4.md). O componente de segurança
permanece ativo, com [notebook próprio](notebooks/TP4/security/01_classificacao.ipynb),
[modelo próprio](models/TP4/security/metadata.json) e
[resultados separados](reports/TP4/classificacao.md).

O [serviço de classificação](ml/classification_service.py) carrega os dois modelos
na inicialização da API e compõe seus resultados. A integração do
[`POST /classify`](app/api/routes/classify.py) com JWT **está concluída**, assim
como a **conversa real de três turnos do agente**
([transcript](reports/TP4/agente_transcricao.json), executada com `gpt-4o-mini`) e
o **pentest** (próprio e adversário — ver o mapa acima). O
[contrato de `/classify`](reports/TP4/contrato_classify.md) e o
[guia do agente](reports/TP4/agente.md) documentam o funcionamento. Ambos os
datasets estão em inglês; o desempenho em português ainda precisa de validação própria.

## TP3: evidências para avaliação

Revisão disponível no [PR #6](https://github.com/franciscocostadev/fintech-guard/pull/6). A [execução do PR](https://github.com/franciscocostadev/fintech-guard/actions/runs/43149334149)
aprovou 95 testes no commit `8bdec52`. Confira o estado de integração e os checks da revisão mais recente na página do PR.

O [índice específico do TP3](reports/TP3/README.md) organiza os requisitos e seus arquivos.
A [conferência das 12 rubricas](reports/TP3/rubricas_TP3.md) identifica os oito itens apontados na avaliação e suas evidências.
A [revisão do feedback de 11/11/2026](reports/TP3/revisao_feedback.md) diferencia a entrega
já integrada, as melhorias desta revisão e as pendências antes do TP4.

- [Notebook executado: regressão simples e múltipla, métricas e diagnósticos](notebooks/TP3/security/01_regressao_e_transicao.ipynb).
- Pergunta de classificação: [Markdown](reports/TP3/pergunta_classificacao.md) e [PDF](reports/TP3/pergunta_classificacao.pdf).
- [Planejamento T2: TF-IDF, regressão logística e comparação com SVM](reports/TP3/planejamento_T2.md).
- [95 testes aprovados na revisão local](reports/TP3/revisao_20261111/pytest.txt) e [JUnit](reports/TP3/revisao_20261111/pytest.xml).
- [OpenAPI obtido por HTTP](reports/TP3/revisao_20261111/openapi.json) e [verificação dos cinco contratos](reports/TP3/revisao_20261111/openapi-validacao.json).
- [Auditoria de segurança do integrante B](docs/auditoria-final-tp3.md).

**Etapa adversária (TP4):** colega registrado — Gabriel (HealthAssist API) — com escopo e
regras formalizados em [`pentest/registro_alvo.md`](pentest/registro_alvo.md). O colega forneceu
o código-fonte, mas não publicou um deploy; o pentest foi conduzido sobre o código em instância
local ([log adversário](pentest/log-adversario-healthassist.md)). Caso uma URL de deploy seja
disponibilizada, o playbook deve ser reexecutado contra ela.

## Como executar

Requer Python 3.12 ou mais recente.

```bash
git clone https://github.com/franciscocostadev/fintech-guard.git
cd fintech-guard
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp .env.example .env
```

Gere uma chave para `SECRET_KEY`:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Edite `.env`, troque a chave de exemplo e confira as origens em `CORS_ORIGINS`.
Depois, crie as tabelas, as duas contas de teste e as predições sintéticas:

```bash
python -m scripts.seed
```

Inicie a API com um worker:

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1 --no-proxy-headers --no-server-header
```

Em desenvolvimento, a documentação interativa fica em
<http://127.0.0.1:8000/docs>. Em produção, a documentação e o OpenAPI ficam
desativados. As credenciais de `.env.example` são apenas para desenvolvimento;
troque-as antes de criar o usuário.

## Rotas

| Rota | Acesso | Uso |
| --- | --- | --- |
| `GET /health` | Público | Verificar a API e o banco. |
| `POST /auth/token` | Usuário e senha | Obter um JWT. |
| `GET /auth/me` | JWT | Consultar o usuário autenticado. |
| `POST /predict` | JWT | Classificar e registrar uma mensagem. A resposta traz o ID e o header `Location`. |
| `GET /predictions/{id}` | JWT | Consultar uma predição própria. |

O seed cria duas contas sintéticas com papéis diferentes, cada uma com duas
predições, para testar o isolamento entre usuários (BOLA):

| Usuário | Papel | Predições |
| --- | --- | --- |
| `analista` | analyst | 1 e 2 |
| `supervisor` | admin | 3 e 4 |

Com os valores padrão de `.env.example`, faça login em um banco recém-criado:

```bash
curl -X POST http://127.0.0.1:8000/auth/token \
  --data-urlencode 'username=analista' \
  --data-urlencode 'password=Troque@Esta#Senha123'
```

Se alterou `SEED_USERNAME`, `SEED_PASSWORD`, `SEED_ADMIN_USERNAME` ou
`SEED_ADMIN_PASSWORD` no `.env`, use esses valores.
Passe o token recebido no header `Authorization` das outras rotas. Por exemplo:

```bash
curl -X POST http://127.0.0.1:8000/predict \
  -H 'Authorization: Bearer <access_token>' \
  -H 'Content-Type: application/json' \
  -d '{"message":"Meu cartão foi bloqueado, como desbloqueio?","channel":"chat"}'
```

A resposta de `/predict` inclui o ID da predição. Consulte-o com
`GET /predictions/<id>` usando o mesmo token; outro usuário recebe `404`.

## Segurança

Os bodies de entrada rejeitam campos que não fazem parte do modelo. As consultas
e os modelos persistidos usam SQLModel; a consulta por ID também verifica o
proprietário no banco. A API envia HSTS, X-Frame-Options,
X-Content-Type-Options e Content-Security-Policy. HSTS só funciona sobre HTTPS,
portanto a implantação deve configurar TLS e redirecionamento no proxy.

CORS permite somente as origens configuradas em `CORS_ORIGINS`. O login aceita,
por padrão, cinco tentativas por endereço IP em 300 segundos; depois responde
`429` com `Retry-After`. O contador fica em memória e requer um worker. Para usar
vários processos ou réplicas, é preciso migrá-lo para um contador compartilhado.
Os detalhes e a justificativa estão em
[docs/security-controls.md](docs/security-controls.md).

As predições guardam o hash da mensagem, não o texto enviado.

## Testes, CI e auditoria

Para executar os testes:

```bash
python -m pytest tests/ -v
```

A suíte cobre API e controles de segurança, atributos da EDA e o experimento de
regressão do TP3. Os testes de segurança verificam autenticação (sem token, JWT
adulterado, expirado ou `alg: none`, usuário inativo), autorização BOLA nos dois
sentidos, validação de entradas, rate limiting, headers e CORS. A execução da
auditoria final está em
[reports/security/tp3/pytest.txt](reports/security/tp3/pytest.txt).
As dependências de desenvolvimento incluem scikit-learn e os recursos para
executar os notebooks. `requirements-tp3-dados.txt` é um alias desse mesmo conjunto.
Os resultados e o ambiente de cada validação de Dados estão em
[reports/TP3/resultado_validacao.md](reports/TP3/resultado_validacao.md).

O GitHub Actions executa a suíte a cada push e pull request
([security-tests.yml](.github/workflows/security-tests.yml)). A branch `main`
é protegida: só recebe mudanças por pull request, e o merge exige o check
`security-tests` aprovado. A regra está descrita na seção 5 da auditoria.

A [auditoria final do TP3](docs/auditoria-final-tp3.md) reúne o checklist de
segurança, o re-scan do OWASP ZAP (nenhum alerta High, Medium ou Low; cinco
informativos), a correção do finding manual AUD-01, a verificação de prontidão
e o escopo do pentest. Os relatórios ZAP do TP2 e o
[pytest do TP2](reports/security/pytest.txt) continuam como registro histórico
em [docs/zap-findings.md](docs/zap-findings.md).

- [Relatório ZAP final em HTML](reports/security/zap-tp3/report.html)
- [Relatório ZAP final em JSON](reports/security/zap-tp3/report.json)
- [Resumo da execução e cobertura](reports/security/zap-tp3/execution.json)

## Dados e EDA

O projeto usa dois conjuntos de dados, sem misturar suas classes:

| Dataset | Papel | Documentação |
| --- | --- | --- |
| BANKING77 | Classificador principal de intenções de atendimento no TP4, em inglês, com 77 categorias. As categorias não são rótulos de fraude. | [docs/dataset_banking77.md](docs/dataset_banking77.md) |
| Multiclass NLP Dataset for Phishing and Social Engineering Threat Detection (Zenodo) | Componente ativo de segurança. 603 mensagens em inglês e seis classes após a limpeza, agrupadas em benigno/ameaça no classificador TP4. Não determina a intenção pessoal do remetente. | [docs/dataset_security.md](docs/dataset_security.md) |

Os notebooks ficam separados por entrega e são versionados com as saídas da
execução:

| Entrega | Notebook | Conteúdo |
| --- | --- | --- |
| TP1 | [BANKING77](notebooks/TP1/banking77/01_eda_banking77.ipynb) | Shape, tipos, ausentes, `describe(include="all")`, limpeza e três visualizações. |
| TP1 | [Segurança](notebooks/TP1/security/01_dataset_understanding.ipynb) | Reconstrução do arquivo original, qualidade e limpeza inicial. |
| TP2 | [Validação e EDA estatística](notebooks/TP2/security/01_validacao_e_eda_estatistica.ipynb) | Auditoria dos dados, sete atributos textuais, heatmaps de correlação (Pearson e Spearman), scatter plots, boxplots e teste de Mann-Whitney com p-valor interpretado. |
| TP3 | [Regressão e transição](notebooks/TP3/security/01_regressao_e_transicao.ipynb) | Pré-processamento, regressão simples e múltipla, baseline, R²/RMSE, resíduos, Q-Q plot e limitações. |
| TP4 | [Intenções bancárias](notebooks/TP4/banking77/01_classificacao_intencoes.ipynb) | TF-IDF + regressão logística multiclasse, GridSearchCV, baseline, matriz de confusão, métricas por classe, ROC-AUC e serialização. |
| TP4 | [Conteúdo de segurança](notebooks/TP4/security/01_classificacao.ipynb) | Pipeline binário independente, GridSearchCV, baseline, métricas e limitações de detecção de ameaças. |

O relatório de EDA do TP2 (problema, dados, análise, insights principais,
limitações e próximos passos) está em
[Markdown](reports/TP2/relatorio_eda.md) e [PDF](reports/TP2/relatorio_eda.pdf).
As figuras e evidências ficam em `reports/TP1/`, `reports/TP2/`, `reports/TP3/` e `reports/TP4/`.

A [entrega de Dados do TP3](reports/TP3/README.md) reúne também a pergunta de
classificação em [Markdown](reports/TP3/pergunta_classificacao.md) e
[PDF](reports/TP3/pergunta_classificacao.pdf), o
[planejamento T2](reports/TP3/planejamento_T2.md) e os registros de validação.
No registro histórico do TP3, o alvo planejado foi o conteúdo de ameaça das
mensagens. O [adendo de arquitetura do TP4](reports/TP4/arquitetura_dupla.md)
explica a retomada das intenções bancárias como tarefa principal de atendimento,
mantendo a análise de segurança separada. Os dois classificadores supervisionados
estão treinados no TP4; a API ainda depende da integração descrita acima.

Principais resultados do TP2:

- A classe benigna tem 171 mensagens e Pretexting, a menor, 65. A avaliação do
  futuro modelo deve ser feita por classe.
- Phishing e mensagens benignas têm medianas de comprimento próximas (111 e 108
  caracteres). O Mann-Whitney deu p = 0,19, portanto não rejeitamos H₀. Phishing
  tem dispersão maior e concentra as mensagens mais longas (até 3.693 caracteres).
- Caracteres e palavras são quase redundantes (Spearman 0,96).
- Phishing e Pretexting tinham rótulos conflitantes para textos iguais; esses
  casos foram removidos e indicam classes difíceis de separar no futuro classificador.

Para executar os notebooks novamente, com as dependências de desenvolvimento
instaladas:

```bash
python -m scripts.execute_eda_notebook                 # TP1 — BANKING77
python -m scripts.execute_security_notebook --tp TP1   # TP1 — segurança
python -m scripts.execute_security_notebook            # TP2 — segurança
python -m scripts.execute_tp3_notebook                 # TP3 — regressão
python -m scripts.execute_tp4_notebook                 # TP4 — segurança
python -m scripts.execute_tp4_banking_notebook          # TP4 — intenções bancárias
```

Para reproduzir o TP4, instale `requirements-tp4-dados.txt`. O agente utiliza
um ambiente separado, conforme [guia do agente](reports/TP4/agente.md).

O DFD e a análise CIA estão em [docs/dfd.md](docs/dfd.md) e
[docs/cia.md](docs/cia.md).
