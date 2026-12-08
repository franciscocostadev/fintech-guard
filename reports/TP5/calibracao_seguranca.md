# Calibração do classificador de segurança (TP5)

Resposta à recomendação do TP4 ("investigue Brier Score e Expected Calibration
Error"). Medido no split de **teste** do próprio modelo (`tp4-security-binary-v1`, 120 mensagens), sem re-ajuste. Gerado por
`python -m evaluation.calibracao_seguranca`; dados em `evidencias/calibracao_seguranca.json`.

## Resultados

| Métrica | Valor | Leitura |
| --- | --- | --- |
| Amostras de teste | 120 | split de teste do TP4 (validado por SHA-256) |
| Taxa-base de `threat` | 0.717 | proporção real de ameaças no teste |
| Acurácia (limiar 0,5) | 1.000 | acerto da classe final |
| **Brier (threat)** | **0.0189** | 0 = perfeito; quanto menor, melhor a probabilidade |
| **ECE** (10 faixas) | **0.0908** | distância média entre confiança e acurácia |
| **MCE** | **0.4305** | pior faixa (maior descompasso confiança×acurácia) |

## Tabela de confiabilidade (reliability)

| Faixa de confiança | Amostras | Confiança média | Acurácia observada |
| --- | --- | --- | --- |
| (0.0, 0.1] | 0 | — | — |
| (0.1, 0.2] | 0 | — | — |
| (0.2, 0.3] | 0 | — | — |
| (0.3, 0.4] | 0 | — | — |
| (0.4, 0.5] | 0 | — | — |
| (0.5, 0.6] | 2 | 0.570 | 1.000 |
| (0.6, 0.7] | 6 | 0.653 | 1.000 |
| (0.7, 0.8] | 8 | 0.741 | 1.000 |
| (0.8, 0.9] | 25 | 0.860 | 1.000 |
| (0.9, 1.0] | 79 | 0.970 | 1.000 |

## Interpretação

Uma faixa bem calibrada tem confiança média ≈ acurácia observada. Faixas em
que a confiança supera a acurácia indicam **excesso de confiança**; o oposto,
falta de confiança. O ECE resume esse descompasso numa única métrica.

O metadata do modelo traz `probability_calibrated: false`; esta medição
quantifica o efeito disso. Próximo passo recomendado: envolver o estimador em
`CalibratedClassifierCV` (sigmoid/isotônica) no treino e **remedir** Brier/ECE
aqui, comparando antes/depois — ver [resposta-colega.md](../../pentest/resposta-colega.md) (achado V1).
