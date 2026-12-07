#!/usr/bin/env python3
"""
A03 Step 3: nested cross-validation with kernel SVMs (supervisor feedback, 2026-12).

Same data, tasks and preprocessing as Step 2 (positive controls):
  * recordings < 20 s or > 70 s excluded; features = mean of L and R channel values
  * change scores VSA1 - VSA0 (VSA4 - VSA0 for the late-session task)

Models (all: StandardScaler -> classifier, class_weight='balanced'):
  logreg      L2 logistic regression         C in {0.001, 0.01, 0.1, 1, 10}
  svm_linear  SVM, linear kernel             C in {0.001, 0.01, 0.1, 1, 10}
  svm_rbf     SVM, RBF (Gaussian) kernel     C in {0.1, 1, 10, 100} x gamma in {0.1, 1, 10} / n_features
  svm_poly2   SVM, polynomial kernel (d = 2) C in {0.01, 0.1, 1, 10}, gamma = 1 / n_features, coef0 = 1
  auto        the inner loop chooses among ALL of the above (model family + hyperparameters)

Nested CV (participant-level everywhere; StratifiedGroupKFold):
  outer 5 folds  -> performance estimate, never used for any choice
  inner 5 folds  -> hyperparameter (and for 'auto': model) selection by ROC-AUC, on the outer-training part only
  repeated with new random splits (A03_REPEATS, default 10)
Also reported: the NON-nested estimate (best grid score on all data), which is optimistically biased.
Permutation test (models in A03_PERM_MODELS, default auto and svm_rbf): the whole nested procedure is
re-run on permuted labels (A03_NPERM, default 200; A03_PERM_REPEATS repeats each).

Outputs (group-level only): nested_cv_results_PUBLIC.csv, nested_cv_summary_PUBLIC.json,
nested_cv_report_PUBLIC.md, nested_cv_auc_PUBLIC.png
"""
import argparse, json, os, re, shutil, tempfile, time, warnings, zipfile
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

warnings.filterwarnings("ignore")
DUR_MIN, DUR_MAX = 20.0, 70.0
W2V2 = ["w2v2_arousal", "w2v2_dominance", "w2v2_valence"]
PRAAT_SET = ["f0_mean_st", "f0_median_st", "f0_sd_st", "f0_p10_st", "f0_p90_st", "f0_range_st",
             "jitter_local", "jitter_rap", "shimmer_local", "shimmer_apq3", "hnr_mean_db", "cpps_db",
             "speech_span_s", "phonation_time_s", "n_pauses", "pause_total_s", "pause_mean_s", "pause_ratio",
             "pauses_per_min", "intensity_mean_db_rel", "intensity_sd_db", "speech_rate_syl_s",
             "articulation_rate_syl_s", "voiced_frac_of_phonation"]
KEYS = ["pid", "date", "wav_rank"]
MODELS = ["logreg", "svm_linear", "svm_rbf", "svm_poly2", "auto"]
N_OUTER = N_INNER = 5
N_REPEATS = int(os.environ.get("A03_REPEATS", 10))
N_PERM = int(os.environ.get("A03_NPERM", 200))
PERM_REPEATS = int(os.environ.get("A03_PERM_REPEATS", 2))
PERM_MODELS = [m for m in os.environ.get("A03_PERM_MODELS", "auto,svm_rbf").split(",") if m]
N_JOBS = int(os.environ.get("A03_JOBS", -2))
TASK_FILTER = os.environ.get("A03_TASKS", "")          # optional regex on task names (speed tests)


def norm_pid(x):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return None
    if isinstance(x, float) and x.is_integer():
        x = int(x)
    d = re.sub(r"\D", "", str(x))
    return (d.lstrip("0") or "0") if d else None


def load_spss(path, tmp):
    import pyreadstat
    path = Path(path)
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as z:
            sav = [n for n in z.namelist() if n.lower().endswith(".sav")][0]
            z.extract(sav, tmp); path = Path(tmp) / sav
    want = ["participant_id", "A03", "a03_type", "Geschlecht_codiert"]
    _, meta = pyreadstat.read_sav(str(path), metadataonly=True)
    df, _ = pyreadstat.read_sav(str(path), usecols=[c for c in want if c in meta.column_names])
    df = df[df["A03"] == 1].copy()
    df["pid"] = df["participant_id"].map(norm_pid)
    df["group"] = df["a03_type"].map({1: "TSST", 2: "TEEB", 3: "REST"})
    df["female"] = df["Geschlecht_codiert"]
    return df.drop_duplicates("pid").set_index("pid")


# ---------------------------------------------------------------- data (identical rules to Step 2)
def prepare(features, w2v2_dir, spss):
    f = pd.read_csv(features, dtype={"pid": str, "date": str})
    f["pid"] = f.pid.map(norm_pid)
    f = f.rename(columns={c: re.sub(r"\W", "_", c) for c in f.columns if c.startswith("egemaps_")})
    eg = [c for c in f.columns if c.startswith("egemaps_")]
    praat = [c for c in PRAAT_SET if c in f.columns]
    avg = f.groupby(KEYS)[praat + eg + ["duration_total_s"]].mean().reset_index()
    avg = avg.merge(f.groupby(KEYS).agg(wav_index=("wav_index", "first"), orig_sr=("orig_sr", "first")).reset_index(), on=KEYS)
    emb = []
    if w2v2_dir and (Path(w2v2_dir) / "PRIVATE_w2v2_long.csv").exists():
        w = pd.read_csv(Path(w2v2_dir) / "PRIVATE_w2v2_long.csv", dtype={"pid": str, "date": str})
        w["pid"] = w.pid.map(norm_pid)
        npz = Path(w2v2_dir) / "PRIVATE_w2v2_embeddings.npz"
        if npz.exists():
            E = np.load(npz)["emb"]
            if len(E) == len(w):
                emb = [f"emb_{i}" for i in range(E.shape[1])]
                w = pd.concat([w, pd.DataFrame(E, columns=emb, index=w.index)], axis=1)
        avg = avg.merge(w.groupby(KEYS)[W2V2 + emb].mean().reset_index(), on=KEYS, how="left")
    w2 = [c for c in W2V2 if c in avg.columns]
    nfiles = avg.groupby(["pid", "date"]).size().rename("n_files").reset_index()
    avg = avg.merge(nfiles.sort_values("n_files", ascending=False).drop_duplicates("pid"), on=["pid", "date"])
    avg["time"] = np.where(avg.n_files == 5, avg.wav_rank, avg.wav_index.where(avg.wav_index.between(0, 4)))
    avg = avg[avg.duration_total_s.between(DUR_MIN, DUR_MAX)].dropna(subset=["time"])
    avg["time"] = avg.time.astype(int)
    avg = avg[avg.pid.isin(spss.index)].drop_duplicates(["pid", "time"])
    allf = praat + eg + w2 + emb
    wide = {t: avg[avg.time == t].set_index("pid") for t in range(5)}
    P = pd.DataFrame(index=sorted(wide[0].index)).join(spss[["group", "female"]])
    P["sr96"] = (wide[0].orig_sr.reindex(P.index) == 96000).astype(int)
    B = wide[0][allf].reindex(P.index)
    D1 = wide[1][allf].reindex(P.index) - B
    D4 = wide[4][allf].reindex(P.index) - B
    sets = {"praat": praat, "egemaps": eg}
    if w2: sets["w2v2_scores"] = w2
    if emb: sets["w2v2_embedding"] = emb
    return P, B, D1, D4, sets


def build_tasks(P, B, D1, D4, cols):
    """name -> (X, y, groups, paired). Paired tasks: rows (d, 1) and (-d, 0) per participant."""
    T = {}
    def grp(name, g1, g0, M):
        m = P.group.isin([g1, g0])
        X = M.loc[m, cols]; ok = X.notna().all(axis=1)
        y = (P.group[m] == g1).astype(int)[ok].values
        T[name] = (X[ok].values, y, np.arange(int(ok.sum())), False)
    grp("stress: TSST vs REST (change VSA1-VSA0)", "TSST", "REST", D1)
    grp("exercise: TEEB vs REST (change VSA1-VSA0)", "TEEB", "REST", D1)
    grp("stress vs exercise: TSST vs TEEB (change)", "TSST", "TEEB", D1)
    grp("baseline TSST vs REST (VSA0, must be chance)", "TSST", "REST", B)
    X = B[cols]; ok = X.notna().all(axis=1) & P.female.notna()
    T["sex (VSA0)"] = (X[ok].values, P.female[ok].astype(int).values, np.arange(int(ok.sum())), False)
    X = B[cols]; ok = X.notna().all(axis=1)
    T["recording format 96 vs 44.1 kHz (VSA0)"] = (X[ok].values, P.sr96[ok].values, np.arange(int(ok.sum())), False)
    for name, M, mask in (("order VSA0 vs VSA1, REST (practice)", D1, P.group == "REST"),
                          ("order VSA0 vs VSA1, TEEB", D1, P.group == "TEEB"),
                          ("order VSA0 vs VSA1, TSST", D1, P.group == "TSST"),
                          ("order VSA0 vs VSA4, all (late session)", D4, P.group.notna())):
        X = M.loc[mask, cols].dropna()
        Xp = np.empty((2 * len(X), X.shape[1])); Xp[0::2], Xp[1::2] = X.values, -X.values
        T[name] = (Xp, np.tile([1, 0], len(X)), np.repeat(np.arange(len(X)), 2), True)
    if TASK_FILTER:
        T = {k: v for k, v in T.items() if re.search(TASK_FILTER, k)}
    return T


# ---------------------------------------------------------------- models
def grids(p):
    Cs = [1e-3, 1e-2, 1e-1, 1, 10]
    g = {
        "logreg": [{"clf": [LogisticRegression(class_weight="balanced", max_iter=5000)], "clf__C": Cs}],
        "svm_linear": [{"clf": [SVC(kernel="linear", class_weight="balanced")], "clf__C": Cs}],
        "svm_rbf": [{"clf": [SVC(kernel="rbf", class_weight="balanced")], "clf__C": [0.1, 1, 10, 100],
                     "clf__gamma": [s / p for s in (0.1, 1, 10)]}],
        "svm_poly2": [{"clf": [SVC(kernel="poly", degree=2, coef0=1.0, class_weight="balanced")],
                       "clf__C": [0.01, 0.1, 1, 10], "clf__gamma": [1 / p]}],
    }
    g["auto"] = [d for k in ("logreg", "svm_linear", "svm_rbf", "svm_poly2") for d in g[k]]
    return g


def describe(bp, p):
    clf = bp["clf"]
    name = "logreg" if isinstance(clf, LogisticRegression) else f"svm_{clf.kernel}"
    s = f"{name} C={bp['clf__C']:g}"
    if "clf__gamma" in bp and name == "svm_rbf":
        s += f" gamma={bp['clf__gamma'] * p:g}/p"
    return s


class PairKFold:
    """K-fold over participants for paired tasks: shuffles participants with the given seed.
    (Some scikit-learn versions ignore shuffle in StratifiedGroupKFold when every group holds both
    classes, which made all repeats of the paired tasks identical.)"""
    def __init__(self, n_splits, random_state):
        self.n_splits, self.random_state = n_splits, random_state

    def get_n_splits(self, X=None, y=None, groups=None):
        return self.n_splits

    def split(self, X, y=None, groups=None):
        ug = np.unique(groups)
        perm = np.random.default_rng(self.random_state).permutation(ug)
        fold = dict(zip(perm, np.arange(len(perm)) % self.n_splits))
        f = np.array([fold[x] for x in groups])
        for k in range(self.n_splits):
            yield np.where(f != k)[0], np.where(f == k)[0]


def splitter(paired, k, seed):
    return PairKFold(k, seed) if paired else StratifiedGroupKFold(k, shuffle=True, random_state=seed)


def pipe():
    return Pipeline([("sc", StandardScaler()), ("clf", LogisticRegression())])


def nested_once(X, y, g, grid, seed, paired=False):
    outer = splitter(paired, N_OUTER, seed)
    dec = np.full(len(y), np.nan); fold_auc, chosen = [], []
    for k, (tr, te) in enumerate(outer.split(X, y, g)):
        inner = splitter(paired, N_INNER, 10_000 + seed * 10 + k)
        gs = GridSearchCV(pipe(), grid, scoring="roc_auc", cv=inner, refit=True, n_jobs=1, error_score=np.nan)
        gs.fit(X[tr], y[tr], groups=g[tr])
        s = gs.decision_function(X[te]); dec[te] = s
        if len(np.unique(y[te])) == 2:
            fold_auc.append(roc_auc_score(y[te], s))
        chosen.append(describe(gs.best_params_, X.shape[1]))
    pred = (dec > 0).astype(int)
    sens, spec = pred[y == 1].mean(), 1 - pred[y == 0].mean()
    return dict(auc=float(np.mean(fold_auc)), auc_pooled=float(roc_auc_score(y, dec)),
                bal_acc=float((sens + spec) / 2), sens=float(sens), spec=float(spec), chosen=chosen)


def nonnested_once(X, y, g, grid, seed, paired=False):
    gs = GridSearchCV(pipe(), grid, scoring="roc_auc", n_jobs=1, refit=False, error_score=np.nan,
                      cv=splitter(paired, N_OUTER, seed))
    gs.fit(X, y, groups=g)
    return float(gs.best_score_)


def perm_once(X, y, g, grid, i, paired):
    rng = np.random.default_rng(50_000 + i)
    if paired:      # swap the two labels of a participant's pair (= sign flip of its change vector)
        flip = rng.random(g.max() + 1) < 0.5
        yp = np.where(flip[g], 1 - y, y)
    else:
        yp = rng.permutation(y)
    return float(np.mean([nested_once(X, yp, g, grid, 900 + 7 * i + r, paired)["auc"] for r in range(PERM_REPEATS)]))


# ---------------------------------------------------------------- main
FS_ORDER = ["praat", "egemaps", "w2v2_scores", "w2v2_embedding"]


def plot_results(R, path):
    """One panel per feature set, rows = tasks, one dot per model; grey bar = 5-95% of the auto null."""
    try:
        import matplotlib; matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        col = {"logreg": "#2a78d6", "svm_linear": "#eb6834", "svm_rbf": "#1baf7a", "svm_poly2": "#eda100", "auto": "#6250d6"}
        mk = {"logreg": "o", "svm_linear": "s", "svm_rbf": "D", "svm_poly2": "^", "auto": "P"}
        order = list(dict.fromkeys(R.task.astype(str)))
        fsets = [f for f in FS_ORDER if f in set(R.feature_set)]
        fig, axes = plt.subplots(1, len(fsets), figsize=(4.2 * len(fsets) + 3, 0.42 * len(order) + 1.8), sharey=True, squeeze=False)
        for ax, fs in zip(axes[0], fsets):
            for i, t in enumerate(order):
                x = R[(R.task.astype(str) == t) & (R.feature_set == fs)]
                ref = x[x.model.astype(str) == "auto"]
                if len(ref) and "null_p05" in ref and pd.notna(ref.null_p05.iloc[0]):
                    ax.plot([ref.null_p05.iloc[0], ref.null_p95.iloc[0]], [i, i], color="#d9d7cf", lw=7, solid_capstyle="butt", zorder=0)
                for j, m in enumerate(MODELS):
                    r = x[x.model.astype(str) == m]
                    if r.empty: continue
                    ax.errorbar(r.auc_nested, i + (j - 2) * 0.13, xerr=r.auc_sd_repeats, fmt=mk[m], ms=5, color=col[m],
                                capsize=0, lw=1, label=m if i == 0 else None)
            ax.axvline(0.5, color="#52514e", lw=0.8, ls="--")
            ax.set_xlim(0.25, 1.02); ax.set_title(fs, loc="left", fontsize=10); ax.grid(axis="x", color="#e6e5e0")
            ax.set_xlabel("nested CV AUC (mean ± SD over repeats)")
            for sp in ("top", "right"): ax.spines[sp].set_visible(False)
        axes[0][0].set_yticks(range(len(order))); axes[0][0].set_yticklabels(order, fontsize=8); axes[0][0].invert_yaxis()
        axes[0][-1].legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(1.0, 1.0))
        fig.text(0.01, 0.005, "grey bar: 5–95% of the permutation null for 'auto'", fontsize=7, color="#52514e")
        fig.tight_layout(); fig.savefig(path, dpi=160); plt.close(fig)
    except Exception as ex:
        print(f"[warn] figure failed: {ex}")


def merge_and_plot(csvs, out):
    """Merge results files (later files replace earlier rows of the same task/feature set/model) and redraw."""
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    R = pd.concat([pd.read_csv(c) for c in csvs], ignore_index=True)
    order = list(dict.fromkeys(R.task))
    R = R.drop_duplicates(["task", "feature_set", "model"], keep="last")
    R["task"] = pd.Categorical(R.task, order); R["model"] = pd.Categorical(R.model, MODELS)
    R = R.sort_values(["task", "feature_set", "model"])
    R.to_csv(out / "nested_cv_results_merged_PUBLIC.csv", index=False, float_format="%.4f")
    plot_results(R, out / "nested_cv_auc_merged_PUBLIC.png")
    print(f"[done] merged {len(csvs)} files -> {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--merge", nargs="+", default=None, help="only merge these results CSVs and redraw the figure")
    ap.add_argument("--features")
    ap.add_argument("--spss")
    ap.add_argument("--w2v2-dir", default=None)
    ap.add_argument("--step2-summary", default=None, help="positive_controls_summary_PUBLIC.json, for the fixed-C reference column")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.merge:
        return merge_and_plot(a.merge, a.out)
    if not (a.features and a.spss):
        ap.error("--features and --spss are required (unless --merge)")
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    tmp = tempfile.mkdtemp(dir=out)
    spss = load_spss(a.spss, tmp)
    P, B, D1, D4, sets = prepare(a.features, a.w2v2_dir, spss)
    shutil.rmtree(tmp, ignore_errors=True)

    jobs, meta = [], {}
    for fs, cols in sets.items():
        for tname, (X, y, g, paired) in build_tasks(P, B, D1, D4, cols).items():
            if len(np.unique(y)) < 2 or np.bincount(y).min() < 8:
                continue
            G = grids(X.shape[1])
            meta[(tname, fs)] = dict(n=int(len(np.unique(g))), n_features=int(X.shape[1]), paired=paired,
                                     n_pos=int(y.sum()) if not paired else None, n_neg=int((1 - y).sum()) if not paired else None)
            for m in MODELS:
                for r in range(N_REPEATS):
                    jobs.append((("nested", tname, fs, m, r), delayed(nested_once)(X, y, g, G[m], r, paired)))
                    jobs.append((("nonnested", tname, fs, m, r), delayed(nonnested_once)(X, y, g, G[m], r, paired)))
                if m in PERM_MODELS:
                    for i in range(N_PERM):
                        jobs.append((("perm", tname, fs, m, i), delayed(perm_once)(X, y, g, G[m], i, paired)))
    print(f"[info] feature sets {list(sets)}; {len(meta)} task x set combinations; {len(jobs)} jobs; "
          f"repeats {N_REPEATS}, permutations {N_PERM} x {PERM_REPEATS} for {PERM_MODELS}", flush=True)
    t0 = time.time()
    res = Parallel(n_jobs=N_JOBS, verbose=5, batch_size=1)(j for _, j in jobs)
    print(f"[info] compute {time.time() - t0:.0f} s", flush=True)

    acc = {}
    for (kind, t, fs, m, _), v in zip((k for k, _ in jobs), res):
        acc.setdefault((t, fs, m), {}).setdefault(kind, []).append(v)

    step2 = {}
    if a.step2_summary and Path(a.step2_summary).exists():
        md = json.load(open(a.step2_summary)).get("multivariate_discrimination", {})
        alias = {"stress: TSST vs REST": "stress: TSST vs REST", "exercise: TEEB vs REST": "exercise: TEEB vs REST",
                 "stress vs exercise": "stress vs exercise", "baseline TSST": "group at baseline", "sex": "sex",
                 "recording format": "recording format", "practice": "REST only", "order VSA0 vs VSA1, TEEB": "TEEB only",
                 "order VSA0 vs VSA1, TSST": "TSST only", "late session": "late session"}
        for mine, theirs in alias.items():
            for k, v in md.items():
                if theirs in k:
                    step2[mine] = {s: (r or {}).get("auc") for s, r in v.items()}

    rows = []
    for (t, fs, m), d in acc.items():
        ns = d["nested"]
        auc = np.array([x["auc"] for x in ns])
        chosen = Counter(c for x in ns for c in x["chosen"])
        top, topn = chosen.most_common(1)[0]
        row = dict(task=t, feature_set=fs, model=m, **meta[(t, fs)],
                   auc_nested=auc.mean(), auc_sd_repeats=auc.std(ddof=1) if len(auc) > 1 else np.nan,
                   auc_pooled=np.mean([x["auc_pooled"] for x in ns]),
                   bal_acc=np.mean([x["bal_acc"] for x in ns]), sens=np.mean([x["sens"] for x in ns]),
                   spec=np.mean([x["spec"] for x in ns]),
                   auc_nonnested_biased=np.mean(d["nonnested"]),
                   most_chosen=top, most_chosen_share=topn / sum(chosen.values()), n_distinct_choices=len(chosen))
        row["optimism_nonnested_minus_nested"] = row["auc_nonnested_biased"] - row["auc_nested"]
        if "perm" in d:
            null = np.array(d["perm"])
            row.update(perm_p=(1 + (null >= row["auc_nested"]).sum()) / (1 + len(null)),
                       null_p05=np.percentile(null, 5), null_p95=np.percentile(null, 95), n_perm=len(null))
        for key, v in step2.items():
            if t.startswith(key) or key in t:
                row["step2_fixed_logreg_auc"] = v.get(fs)
        rows.append(row)
    R = pd.DataFrame(rows)
    order = list(dict.fromkeys(k[1] for k, _ in jobs))
    R["task"] = pd.Categorical(R.task, order); R["model"] = pd.Categorical(R.model, MODELS)
    R = R.sort_values(["task", "feature_set", "model"])
    R.to_csv(out / "nested_cv_results_PUBLIC.csv", index=False, float_format="%.4f")

    settings = dict(outer_folds=N_OUTER, inner_folds=N_INNER, repeats=N_REPEATS, permutations=N_PERM,
                    perm_repeats=PERM_REPEATS, perm_models=PERM_MODELS, splitter="StratifiedGroupKFold (participant-level)",
                    inner_selection_metric="ROC-AUC", class_weight="balanced", duration_rule_s=[DUR_MIN, DUR_MAX],
                    grids={"logreg": "C 0.001-10", "svm_linear": "C 0.001-10", "svm_rbf": "C 0.1-100 x gamma {0.1,1,10}/p",
                           "svm_poly2": "C 0.01-10, gamma 1/p, coef0 1", "auto": "inner loop chooses among all"},
                    runtime_s=round(time.time() - t0))
    json.dump(dict(settings=settings, n_by_group_VSA0=P.group.value_counts().to_dict(),
                   results=json.loads(R.to_json(orient="records"))), open(out / "nested_cv_summary_PUBLIC.json", "w"), indent=1)

    # ---------------- report
    f3 = lambda v: "–" if pd.isna(v) else f"{v:.3f}"
    md = ["# A03 Step 3 — nested cross-validation with kernel SVMs (PUBLIC, group level only)", "",
          f"Outer {N_OUTER} × inner {N_INNER} participant-level folds, {N_REPEATS} repeats; inner selection by ROC-AUC; "
          f"permutation test ({N_PERM} × {PERM_REPEATS} repeats) for {', '.join(PERM_MODELS)}. Runtime {settings['runtime_s']} s.", "",
          "AUC = mean outer-fold AUC (± SD over repeats). 'Non-nested' = best grid score on all data (optimistically biased).", ""]
    for t in order:
        x = R[R.task == t]
        if x.empty: continue
        md += [f"## {t}", "", "| features | model | nested AUC | bal. acc | non-nested (biased) | perm p | null 95% | Step 2 fixed LR | most chosen (share) |",
               "|---|---|---|---|---|---|---|---|---|"]
        for r in x.itertuples():
            md.append(f"| {r.feature_set} | {r.model} | {r.auc_nested:.3f} ± {f3(r.auc_sd_repeats)} | {r.bal_acc:.3f} | "
                      f"{r.auc_nonnested_biased:.3f} | {f3(getattr(r, 'perm_p', np.nan))} | {f3(getattr(r, 'null_p95', np.nan))} | "
                      f"{f3(getattr(r, 'step2_fixed_logreg_auc', np.nan))} | {r.most_chosen} ({r.most_chosen_share:.0%}) |")
        md.append("")
    (out / "nested_cv_report_PUBLIC.md").write_text("\n".join(md) + "\n")

    plot_results(R, out / "nested_cv_auc_PUBLIC.png")
    print(f"[done] -> {out}")


if __name__ == "__main__":
    main()
