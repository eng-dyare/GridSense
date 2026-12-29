"""Evaluate slowdown sensitivity on unseen machines. Run after prepare.py."""
import csv
import random
from pathlib import Path

import numpy as np
from sklearn.ensemble import IsolationForest

from prepare import TYPES, TASKS

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"
DELAYS = (0, 0.5, 1, 2, 5, 10, 20)
METHODS = ("Shared rule", "Group rules", "Shared forest", "Group forests", "Scaled rule", "History rule")


def save(name, rows):
    with (OUT / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def folds_for(group, node):
    """Balance machines within each family. Never split one machine across folds."""
    rng = random.Random(42)
    lookup = {}
    for family in TYPES:
        machines = sorted(set(node[group == family]))
        rng.shuffle(machines)
        for i, machine in enumerate(machines):
            if machine in lookup:
                raise ValueError("Node identifier occurs in multiple families")
            lookup[machine] = i % 5
    return np.array([lookup[x] for x in node])


def scores(train, x, forest, seed):
    median = np.median(train)
    if not forest:
        return x / median
    model = IsolationForest(n_estimators=150, random_state=seed, n_jobs=1)
    model.fit(train[:, None])
    result = -model.score_samples(x[:, None])
    result[x <= median] = 0
    return result


def prior_medians(times, nodes, timestamps):
    """Median of five strictly earlier observations. NaN means cold start."""
    history = {}
    baseline = np.full(len(times), np.nan)
    for i in np.argsort(timestamps, kind="stable"):
        values = history.setdefault(nodes[i], [])
        if len(values) >= 5:
            baseline[i] = np.median(values[-5:])
        values.append(times[i])
    return baseline


def detect(t, g, fold, method, prior):
    """Train on three folds, calibrate on one, test on the last. Rotate five times."""
    flags = np.zeros((len(DELAYS), len(t)), dtype=bool)
    seen = np.zeros(len(t), dtype=int)
    for k in range(5):
        train = (fold != k) & (fold != (k + 1) % 5)
        values = t.copy()
        if method in ("Scaled rule", "History rule"):
            for family in TYPES:
                mask = g == family
                values[mask] /= np.median(t[train & mask])
        if method == "History rule":
            ready = np.isfinite(prior)
            values[ready] = t[ready] / prior[ready]
        grouped = method.startswith("Group") or method == "History rule"
        for family in (TYPES if grouped else ["all"]):
            use = g == family if family != "all" else np.ones(len(t), dtype=bool)
            calibration = values[use & (fold == (k + 1) % 5)]
            test = use & (fold == k)
            inputs = np.concatenate([calibration] + [values[test] * (1+d/100) for d in DELAYS])
            rank = scores(values[use & train], inputs, "forest" in method, 42+k)
            cutoff = np.quantile(rank[:len(calibration)], 0.99, method="higher")
            flags[:, test] = rank[len(calibration):].reshape(len(DELAYS), -1) > cutoff
            seen[test] += 1
    if not np.all(seen == 1):
        raise ValueError("Missing or duplicated test prediction")
    return flags


def evaluate(rows, task):
    subset = [r for r in rows if r["task"] == task]
    n = np.array([r["node"] for r in subset])
    g = np.array([r["hardware"] for r in subset])
    t = np.array([float(r["seconds"]) for r in subset])
    if len(t) != 11135 or len(set(n)) != 505 or not np.all(np.isfinite(t) & (t > 0)):
        raise ValueError("Unexpected sample")
    fold = folds_for(g, n)
    timestamps = np.array([int(r["timestamp"]) for r in subset])
    if len(set(zip(n, timestamps))) != len(n):
        raise ValueError("Ambiguous order within a machine")
    prior = prior_medians(t, n, timestamps)
    predictions = {m: detect(t, g, fold, m, prior) for m in METHODS}
    save(task + "_predictions.csv", [
        dict(**r, fold=fold[i], **{f"{m} +{d}%": int(p[j,i])
             for m,p in predictions.items() for j,d in enumerate(DELAYS)})
        for i,r in enumerate(subset)])
    summary = []
    for m,p in predictions.items():
        for family in ("all", *TYPES):
            for k in (-1,0,1,2,3,4):
                mask = np.ones(len(t), dtype=bool)
                if family != "all":
                    mask &= g == family
                if k >= 0:
                    mask &= fold == k
                quiet = ~p[0, mask]
                for j,d in enumerate(DELAYS):
                    y = p[j, mask]
                    summary.append(dict(task=task, method=m, hardware=family,
                        fold="all" if k == -1 else k, delay=d, runs=len(y),
                        flags=int(y.sum()), pct=round(100*y.mean(), 4),
                        quiet=int(quiet.sum()), new_flags=int((quiet & y).sum()),
                        new_pct=round(100*y[quiet].mean(),4) if quiet.any() else ""))
        print(task,m,np.round(p.mean(axis=1)*100,2),flush=True)
    return summary


def main():
    OUT.mkdir(exist_ok=True)
    with (ROOT / "runs.csv").open() as f:
        rows = list(csv.DictReader(f))
    summary = [r for task in TASKS for r in evaluate(rows, task)]
    save("scores.csv", summary)
    save("summary.csv", [r for r in summary if r["hardware"] == r["fold"] == "all"])


if __name__ == "__main__":
    main()
