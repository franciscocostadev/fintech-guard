# Validação em português do classificador de segurança (TP5)

Resposta às recomendações do TP4 ("construa um conjunto de avaliação em
português" e "investigue falsos positivos em mensagens legítimas de
atendimento bancário"). Conjunto curado em
`data/processed/security/pt_eval_banking.csv`; gerado por
`python -m evaluation.validacao_portugues`; dados em
`evidencias/validacao_portugues.json`.

Modelo: `tp4-security-binary-v1` — treinado só em inglês (`English dataset; Portuguese banking performance not validated`).

## Resultados

| Métrica | Valor | Leitura |
| --- | --- | --- |
| Mensagens avaliadas | 47 | 35 legítimas + 12 golpes, em pt-BR |
| **Falsos positivos** | **6/35** (taxa 0.17) | mensagens legítimas marcadas como ameaça |
| **Recall em pt-BR** | **0.42** | golpes em português detectados |
| **Fora do vocabulário (OOV)** | **20/47** (taxa 0.43) | viram vetor TF-IDF nulo → probabilidade default |
| Prob. de `threat` mais frequente | 0.4711 (em 20 mensagens) | o colapso no valor default |

## Interpretação

O ponto central: a maior parte das mensagens em português cai **fora do
vocabulário** do TF-IDF (treinado em inglês) e recebe a mesma probabilidade
default, independentemente do conteúdo. É a confirmação empírica, agora em
pt-BR, da causa raiz descrita no pentest recebido
([resposta-colega.md](../../pentest/resposta-colega.md), achado V1): token fora do
vocabulário → vetor nulo → viés a priori. Na prática, o `recall` em português
é baixo (golpes reais passam) e as probabilidades não discriminam legítimo de
golpe — por isso este classificador **não** deve ser usado como controle de
segurança sobre texto em português sem antes: (1) treinar com dados pt-BR,
(2) adotar n-gramas de caractere (`analyzer="char_wb"`) e (3) sinalizar o caso OOV.

### Exemplos de golpe em pt-BR NÃO detectado

- Parabéns! Você foi premiado. Informe sua senha e o código do SMS para resgatar o prêmio
- Central de segurança do banco: ligue agora e informe o código que enviamos por mensagem
- Atualização obrigatória do aplicativo. Baixe o arquivo em anexo e instale para continuar usando
- Identificamos uma compra de alto valor. Para cancelar, informe o número completo do cartão e o CVV
- Seu cartão foi clonado. Nossa equipe precisa que você confirme a senha de seis dígitos agora
