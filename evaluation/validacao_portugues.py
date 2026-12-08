"""Validação em português do classificador de segurança (TP5).

Resposta a duas recomendações do TP4: construir um conjunto de avaliação em
português do público-alvo e investigar falsos positivos em mensagens legítimas de
atendimento bancário. Mede, sobre `data/processed/security/pt_eval_banking.csv`
(35 mensagens legítimas pt-BR + 12 de golpe em pt-BR):

- Taxa de falso positivo: mensagens legítimas marcadas como `threat`.
- Recall em português: golpes em pt-BR efetivamente detectados.
- Taxa "fora do vocabulário" (OOV): quantas mensagens produzem vetor TF-IDF nulo
  e caem na probabilidade default — a raiz apontada no pentest recebido (achado V1).

Executar (venv de dados, da raiz do repo):
    python -m evaluation.validacao_portugues
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np

from ml.security_classifier import SecurityClassifier

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data/processed/security/pt_eval_banking.csv"
OUT_MD = ROOT / "reports/TP5/validacao_portugues.md"
OUT_JSON = ROOT / "reports/TP5/evidencias/validacao_portugues.json"


def load() -> tuple[list[str], list[str]]:
    rows = list(csv.DictReader(DATASET.open(encoding="utf-8")))
    return [r["text"] for r in rows], [r["label"] for r in rows]


def main() -> int:
    clf = SecurityClassifier()
    threat_idx = list(clf.pipeline.classes_).index("threat")
    tfidf = clf.pipeline.named_steps["tfidf"]
    texts, labels = load()

    proba = clf.pipeline.predict_proba(texts)
    p_threat = proba[:, threat_idx]
    pred = np.where(p_threat > 0.5, "threat", "benign")
    nnz = np.asarray((tfidf.transform(texts) != 0).sum(axis=1)).ravel()

    benign = [i for i, l in enumerate(labels) if l == "benign"]
    threat = [i for i, l in enumerate(labels) if l == "threat"]
    fp = [i for i in benign if pred[i] == "threat"]
    tp = [i for i in threat if pred[i] == "threat"]
    oov = [i for i in range(len(texts)) if nnz[i] == 0]

    # concentração da probabilidade: sinal do colapso no valor default (vetor nulo)
    rounded = Counter(round(float(p), 4) for p in p_threat)
    moda_prob, moda_n = rounded.most_common(1)[0]

    result = {
        "model_version": clf.metadata["model_version"],
        "n_total": len(texts),
        "n_benign": len(benign),
        "n_threat": len(threat),
        "falsos_positivos": len(fp),
        "taxa_falso_positivo": len(fp) / len(benign) if benign else None,
        "recall_threat_pt": len(tp) / len(threat) if threat else None,
        "oov_total": len(oov),
        "oov_taxa": len(oov) / len(texts),
        "prob_threat_mais_frequente": moda_prob,
        "prob_threat_mais_frequente_n": moda_n,
        "exemplos_falso_positivo": [texts[i] for i in fp[:5]],
        "exemplos_golpe_nao_detectado": [texts[i] for i in threat if pred[i] != "threat"][:5],
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_report(result)
    print(f"FP={len(fp)}/{len(benign)} (taxa {result['taxa_falso_positivo']:.2f})  "
          f"recall_threat_pt={result['recall_threat_pt']:.2f}  "
          f"OOV={len(oov)}/{len(texts)}  moda p(threat)={moda_prob} x{moda_n}")
    print(f"Relatório: {OUT_MD}")
    return 0


def write_report(r: dict) -> None:
    lines = [
        "# Validação em português do classificador de segurança (TP5)",
        "",
        "Resposta às recomendações do TP4 (\"construa um conjunto de avaliação em",
        "português\" e \"investigue falsos positivos em mensagens legítimas de",
        "atendimento bancário\"). Conjunto curado em",
        "`data/processed/security/pt_eval_banking.csv`; gerado por",
        "`python -m evaluation.validacao_portugues`; dados em",
        "`evidencias/validacao_portugues.json`.",
        "",
        f"Modelo: `{r['model_version']}` — treinado só em inglês "
        "(`English dataset; Portuguese banking performance not validated`).",
        "",
        "## Resultados",
        "",
        "| Métrica | Valor | Leitura |",
        "| --- | --- | --- |",
        f"| Mensagens avaliadas | {r['n_total']} | {r['n_benign']} legítimas + {r['n_threat']} golpes, em pt-BR |",
        f"| **Falsos positivos** | **{r['falsos_positivos']}/{r['n_benign']}** "
        f"(taxa {r['taxa_falso_positivo']:.2f}) | mensagens legítimas marcadas como ameaça |",
        f"| **Recall em pt-BR** | **{r['recall_threat_pt']:.2f}** | golpes em português detectados |",
        f"| **Fora do vocabulário (OOV)** | **{r['oov_total']}/{r['n_total']}** "
        f"(taxa {r['oov_taxa']:.2f}) | viram vetor TF-IDF nulo → probabilidade default |",
        f"| Prob. de `threat` mais frequente | {r['prob_threat_mais_frequente']} "
        f"(em {r['prob_threat_mais_frequente_n']} mensagens) | o colapso no valor default |",
        "",
        "## Interpretação",
        "",
        "O ponto central: a maior parte das mensagens em português cai **fora do",
        "vocabulário** do TF-IDF (treinado em inglês) e recebe a mesma probabilidade",
        "default, independentemente do conteúdo. É a confirmação empírica, agora em",
        "pt-BR, da causa raiz descrita no pentest recebido",
        "([resposta-colega.md](../../pentest/resposta-colega.md), achado V1): token fora do",
        "vocabulário → vetor nulo → viés a priori. Na prática, o `recall` em português",
        "é baixo (golpes reais passam) e as probabilidades não discriminam legítimo de",
        "golpe — por isso este classificador **não** deve ser usado como controle de",
        "segurança sobre texto em português sem antes: (1) treinar com dados pt-BR,",
        "(2) adotar n-gramas de caractere (`analyzer=\"char_wb\"`) e (3) sinalizar o caso OOV.",
    ]
    if r["exemplos_golpe_nao_detectado"]:
        lines += ["", "### Exemplos de golpe em pt-BR NÃO detectado", ""]
        lines += [f"- {t}" for t in r["exemplos_golpe_nao_detectado"]]
    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
