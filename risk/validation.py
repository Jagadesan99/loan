"""How much ranking information do account and history fields add?"""
from hashlib import sha256
from pathlib import Path
import json

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score, roc_curve
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parent
NUMERIC = ["duration", "amount"]
CODES = ["status", "credit_history", "savings", "purpose", "employment_duration",
         "installment_rate", "other_debtors", "other_installment_plans", "number_credits"]
DIGEST = "3e6ce02343f93e187685f6bfe37a38e0463b5332bd095e2f307a9b9a501996f5"


def load():
    path = ROOT / "credit.asc"
    if not path.exists() or sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Fetch the pinned dataset using python fetch.py")
    frame = pd.read_csv(path, sep=r"\s+")
    if frame.credit_risk.value_counts().to_dict() != {1: 700, 0: 300}:
        raise ValueError("Unexpected label distribution")
    return frame[NUMERIC + CODES], (frame.credit_risk == 0).astype(int).to_numpy()


def estimate(x, y, folds, extended):
    features = [("scaled", StandardScaler(), NUMERIC)]
    if extended:
        features.append(("codes", OneHotEncoder(handle_unknown="ignore"), CODES))
    model = make_pipeline(ColumnTransformer(features), LogisticRegression(C=0.5))
    return cross_val_predict(model, x, y, cv=folds, method="predict_proba")[:, 1]


def prior_shift(scores, old, new):
    """Scenario only. Assume the distribution within each class stays fixed."""
    if not (0 < old < 1 and 0 < new < 1):
        raise ValueError("Rates must be strictly between zero and one")
    ratio = (new / (1 - new)) / (old / (1 - old))
    return ratio * scores / (1 - scores + ratio * scores)


def metrics(y, p):
    fpr, tpr, _ = roc_curve(y, p)
    return {"auc": round(roc_auc_score(y, p), 4),
            "ks": round(float(max(tpr - fpr)), 4),
            "brier": round(brier_score_loss(y, p), 4)}


def bootstrap(y, base, full, draws=2000):
    """Pair rows across models. Keep fitted predictions fixed during resampling."""
    rng = np.random.default_rng(39)
    strata = [np.flatnonzero(y == label) for label in (0, 1)]
    deltas = []
    for _ in range(draws):
        rows = np.concatenate([rng.choice(g, len(g)) for g in strata])
        deltas.append(roc_auc_score(y[rows], full[rows]) - roc_auc_score(y[rows], base[rows]))
    return np.quantile(deltas, [.025, .975]).round(4).tolist()


def bands(y, score):
    order = np.argsort(-score, kind="stable")
    out = []
    for i, rows in enumerate(np.array_split(order, 5), 1):
        out.append(dict(band=i, n=len(rows), bad=int(y[rows].sum()),
                        observed=round(float(y[rows].mean()), 4),
                        predicted=round(float(score[rows].mean()), 4)))
    return out


def main():
    x, y = load()
    folds = list(StratifiedKFold(5, shuffle=True, random_state=42).split(x, y))
    base = estimate(x, y, folds, False)
    full = estimate(x, y, folds, True)
    summary = {"contract_only": metrics(y, base), "extended": metrics(y, full),
               "auc_delta_interval": bootstrap(y, base, full), "bands": bands(y, full)}
    # Standardize class mix to the assumed population before averaging adjusted scores.
    scenarios = []
    for prior in [.05, .10, .20, .30]:
        shifted = prior_shift(full, y.mean(), prior)
        weights = np.where(y == 1, prior / y.mean(), (1-prior) / (1-y.mean()))
        scenarios.append(dict(assumed_rate=prior,
                              weighted_mean=round(float(np.average(shifted, weights=weights)), 4),
                              auc=round(roc_auc_score(y, shifted), 4)))
    print(json.dumps({**summary, "prior_scenarios": scenarios}, indent=2))


if __name__ == "__main__":
    main()
