"""Calibração do classificador de segurança (TP5 — resposta à recomendação do TP4).

Mede, no split de TESTE do próprio modelo, se as probabilidades previstas são
confiáveis como graus de confiança — não só se a classe final acerta. Reporta:

- Brier score (classe positiva "threat"): erro quadrático médio da probabilidade.
- ECE (Expected Calibration Error) com 10 faixas: distância média entre confiança
  e acurácia observada.
- MCE (Maximum Calibration Error): a pior faixa.
- Tabela de confiabilidade (reliability) por faixa de confiança.

Reconstrói o conjunto de teste a partir do dataset e do manifesto de split do TP4
(`reports/TP4/classification/split_manifest.csv`), validando cada linha pelo
SHA-256 do texto antes de usar — assim a medição é reprodutível e não depende de
re-treino. Não re-ajusta nada no teste.

Executar (venv de dados, da raiz do repo):
    python -m evaluation.calibracao_seguranca
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from ml.security_classifier import SecurityClassifier

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data/processed/security/phishing_nlp_dataset.csv"
MANIFEST = ROOT / "reports/TP4/classification/split_manifest.csv"
OUT_MD = ROOT / "reports/TP5/calibracao_seguranca.md"
OUT_JSON = ROOT / "reports/TP5/evidencias/calibracao_seguranca.json"
N_BINS = 10


def load_test_split() -> tuple[list[str], np.ndarray]:
    """Textos e rótulos (1=threat) do split de teste, validados por SHA-256."""
    texts = [row["text"] for row in csv.DictReader(DATASET.open(encoding="utf-8"))]
    xs: list[str] = []
    ys: list[int] = []
    for row in csv.DictReader(MANIFEST.open(encoding="utf-8")):
        if row["split"] != "test":
            continue
        text = texts[int(row["row_id"])]
        if hashlib.sha256(text.encode("utf-8")).hexdigest() != row["text_sha256"]:
            raise SystemExit(f"SHA-256 divergente na linha {row['row_id']}; dataset e manifesto não batem.")
        xs.append(text)
        ys.append(1 if row["label"] == "threat" else 0)
    return xs, np.array(ys, dtype=int)


def reliability(conf: np.ndarray, correct: np.ndarray, n_bins: int) -> list[dict]:
    """Faixas de confiança com nº de amostras, confiança média e acurácia."""
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        mask = (conf > lo) & (conf <= hi) if lo > 0 else (conf >= lo) & (conf <= hi)
        n = int(mask.sum())
        rows.append({
            "faixa": f"({lo:.1f}, {hi:.1f}]",
            "n": n,
            "confianca_media": float(conf[mask].mean()) if n else None,
            "acuracia": float(correct[mask].mean()) if n else None,
        })
    return rows


def main() -> int:
    clf = SecurityClassifier()
    threat_idx = list(clf.pipeline.classes_).index("threat")
    xs, y_true = load_test_split()

    proba = clf.pipeline.predict_proba(xs)
    p_threat = proba[:, threat_idx]
    y_pred = (p_threat > 0.5).astype(int)

    # Brier para a classe positiva (threat)
    brier = float(np.mean((p_threat - y_true) ** 2))

    # ECE/MCE sobre a confiança da classe prevista
    conf = np.max(proba, axis=1)
    correct = (y_pred == y_true).astype(int)
    bins = reliability(conf, correct, N_BINS)
    total = len(xs)
    ece = sum(abs(b["acuracia"] - b["confianca_media"]) * b["n"] / total
              for b in bins if b["n"])
    mce = max((abs(b["acuracia"] - b["confianca_media"]) for b in bins if b["n"]), default=0.0)

    accuracy = float(correct.mean())
    base_rate = float(y_true.mean())
    result = {
        "model_version": clf.metadata["model_version"],
        "n_test": total,
        "base_rate_threat": base_rate,
        "accuracy": accuracy,
        "brier_threat": brier,
        "ece": float(ece),
        "mce": float(mce),
        "n_bins": N_BINS,
        "reliability": bins,
        "note": "probability_calibrated=false no metadata; medição confirma se as probabilidades servem como confiança.",
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_report(result)
    print(f"Brier(threat)={brier:.4f}  ECE={ece:.4f}  MCE={mce:.4f}  acc={accuracy:.4f}  n={total}")
    print(f"Relatório: {OUT_MD}")
    return 0


def write_report(r: dict) -> None:
    lines = [
        "# Calibração do classificador de segurança (TP5)",
        "",
        "Resposta à recomendação do TP4 (\"investigue Brier Score e Expected Calibration",
        "Error\"). Medido no split de **teste** do próprio modelo "
        f"(`{r['model_version']}`, {r['n_test']} mensagens), sem re-ajuste. Gerado por",
        "`python -m evaluation.calibracao_seguranca`; dados em `evidencias/calibracao_seguranca.json`.",
        "",
        "## Resultados",
        "",
        "| Métrica | Valor | Leitura |",
        "| --- | --- | --- |",
        f"| Amostras de teste | {r['n_test']} | split de teste do TP4 (validado por SHA-256) |",
        f"| Taxa-base de `threat` | {r['base_rate_threat']:.3f} | proporção real de ameaças no teste |",
        f"| Acurácia (limiar 0,5) | {r['accuracy']:.3f} | acerto da classe final |",
        f"| **Brier (threat)** | **{r['brier_threat']:.4f}** | 0 = perfeito; quanto menor, melhor a probabilidade |",
        f"| **ECE** ({r['n_bins']} faixas) | **{r['ece']:.4f}** | distância média entre confiança e acurácia |",
        f"| **MCE** | **{r['mce']:.4f}** | pior faixa (maior descompasso confiança×acurácia) |",
        "",
        "## Tabela de confiabilidade (reliability)",
        "",
        "| Faixa de confiança | Amostras | Confiança média | Acurácia observada |",
        "| --- | --- | --- | --- |",
    ]
    for b in r["reliability"]:
        if not b["n"]:
            lines.append(f"| {b['faixa']} | 0 | — | — |")
        else:
            lines.append(f"| {b['faixa']} | {b['n']} | {b['confianca_media']:.3f} | {b['acuracia']:.3f} |")
    lines += [
        "",
        "## Interpretação",
        "",
        "Uma faixa bem calibrada tem confiança média ≈ acurácia observada. Faixas em",
        "que a confiança supera a acurácia indicam **excesso de confiança**; o oposto,",
        "falta de confiança. O ECE resume esse descompasso numa única métrica.",
        "",
        "O metadata do modelo traz `probability_calibrated: false`; esta medição",
        "quantifica o efeito disso. Próximo passo recomendado: envolver o estimador em",
        "`CalibratedClassifierCV` (sigmoid/isotônica) no treino e **remedir** Brier/ECE",
        "aqui, comparando antes/depois — ver [resposta-colega.md](../../pentest/resposta-colega.md) (achado V1).",
    ]
    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
