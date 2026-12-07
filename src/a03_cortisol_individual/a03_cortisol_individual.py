#!/usr/bin/env python3
"""
A03: individual salivary cortisol trajectories at the real sampling times.

Values: SPSS Cortisol_Mittelwert_1..6 (ug/L) x 2.76 -> nmol/L. Where SPSS disagrees with the protocol's
raw duplicate entries and the two duplicates agree with each other, the protocol mean is used (decision D16).
Times: each participant's own protocol time stamp, minutes from task onset (Step 0 audit,
PRIVATE_cortisol_samples.csv); a missing time stamp takes its group's median for that sample.

Outputs (no IDs): cortisol_individual.png, cortisol_individual_summary.md
"""
import argparse, re, tempfile, warnings, zipfile
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
UG_TO_NMOL = 2.76
RESPONDER_NMOL = 1.5          # max(T2..T4) - T1, decision D3
GROUPS = ["TSST", "TEEB", "REST"]
LABEL = {"TSST": "TSST · social stress", "TEEB": "TEEB · cycling", "REST": "REST · reading"}
COL = {"TSST": "#eb6834", "TEEB": "#2a78d6", "REST": "#1baf7a"}
GREY, INK, INK2 = "#b9b8b2", "#1a1a19", "#52514e"


def norm_pid(x):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return None
    if isinstance(x, float) and x.is_integer():
        x = int(x)
    d = re.sub(r"\D", "", str(x))
    return (d.lstrip("0") or "0") if d else None


def load_spss(path):
    import pyreadstat
    path = Path(path)
    tmp = tempfile.mkdtemp()
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as z:
            sav = [n for n in z.namelist() if n.lower().endswith(".sav")][0]
            z.extract(sav, tmp); path = Path(tmp) / sav
    cols = ["participant_id", "A03", "a03_type"] + [f"Cortisol_Mittelwert_{i}" for i in range(1, 7)]
    df, _ = pyreadstat.read_sav(str(path), usecols=cols)
    df = df[df["A03"] == 1].copy()
    df["pid"] = df.participant_id.map(norm_pid)
    df["group"] = df.a03_type.map({1: "TSST", 2: "TEEB", 3: "REST"})
    return df.drop_duplicates("pid").set_index("pid")


def build(spss, samples):
    rows, n_replaced = [], 0
    s = samples.copy()
    s["pid"] = s.pid.map(norm_pid)
    s = s.drop_duplicates(["pid", "sample"]).set_index(["pid", "sample"])
    for pid, r in spss.iterrows():
        for k in range(1, 7):
            v = r[f"Cortisol_Mittelwert_{k}"]
            t = np.nan
            if (pid, k) in s.index:
                p = s.loc[(pid, k)]
                t = p.rel_onset
                d1, d2 = p.get("dup1"), p.get("dup2")
                if pd.notna(d1) and pd.notna(d2) and pd.notna(v):
                    m = (d1 + d2) / 2
                    if abs(m - v) > 0.05 and m > 0 and abs(d1 - d2) / m < 0.5:
                        v = m; n_replaced += 1
            rows.append(dict(pid=pid, group=r.group, sample=k, t=t, nmol=v * UG_TO_NMOL if pd.notna(v) else np.nan))
    L = pd.DataFrame(rows).sort_values(["pid", "sample"]).reset_index(drop=True)
    med = L.groupby(["group", "sample"]).t.median()
    gm = pd.Series(L.set_index(["group", "sample"]).index.map(med), index=L.index)
    L["t_original"] = L.t
    L["t_flag"] = np.where(L.t.isna(), "missing", "")
    # 1) implausible: > 30 min (T6: > 60 min) from the group median for that sample
    tol = np.where(L["sample"] == 6, 60, 30)
    far = (L.t_flag == "") & ((L.t - gm).abs() > tol)
    L.loc[far, "t_flag"] = "far_from_group_median"
    L.loc[L.t_flag != "", "t"] = gm[L.t_flag != ""]
    # 2) what is left out of order within a person (after step 1)
    prev = L.groupby("pid").t.shift(1)
    bad = (L.t_flag == "") & prev.notna() & (L.t <= prev)
    L.loc[bad, "t_flag"] = "out_of_order"
    L.loc[bad, "t"] = gm[bad]
    return L, n_replaced


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spss", required=True)
    ap.add_argument("--samples", required=True, help="Step 0: PRIVATE_cortisol_samples.csv")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    spss = load_spss(a.spss)
    L, n_replaced = build(spss, pd.read_csv(a.samples, dtype={"pid": str}))
    L[L.t_flag != ""][["pid", "group", "sample", "t_original", "t", "t_flag"]].to_csv(out / "PRIVATE_time_flags.csv", index=False)

    W = L.pivot(index="pid", columns="sample", values="nmol")
    grp = spss.group.reindex(W.index)
    rise = W[[2, 3, 4]].max(axis=1) - W[1]
    peak = W[[2, 3, 4]].idxmax(axis=1)
    resp = rise >= RESPONDER_NMOL

    # ---------------- figure (full page width, 7.2 in)
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FixedLocator, NullLocator
    plt.rcParams.update({"font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9, "xtick.labelsize": 7,
                         "ytick.labelsize": 7, "legend.fontsize": 8, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.edgecolor": INK2, "xtick.color": INK2,
                         "ytick.color": INK2, "axes.labelcolor": INK, "savefig.dpi": 400, "savefig.bbox": "tight",
                         "pdf.fonttype": 42})
    fig = plt.figure(figsize=(7.2, 3.0))
    outer = fig.add_gridspec(1, 2, width_ratios=[3.1, 1], wspace=0.3)
    inner = outer[0, 0].subgridspec(1, 3, wspace=0.07)
    axes = [fig.add_subplot(inner[0, 0])]
    axes += [fig.add_subplot(inner[0, i], sharey=axes[0], sharex=axes[0]) for i in (1, 2)]
    yt = [2, 5, 10, 20, 50]
    for ax, g in zip(axes, GROUPS):
        ids = grp.index[grp == g]
        ax.axvspan(0, 12, color="#ecebe6", lw=0, zorder=0)
        for pid in ids:
            d = L[L.pid == pid].sort_values("sample").dropna(subset=["nmol"])
            r = bool(resp.get(pid, False))
            ax.plot(d.t, d.nmol, color=COL[g] if r else GREY, lw=0.6, alpha=0.55 if r else 0.7, zorder=2 if r else 1)
        m = L[L.group == g].groupby("sample").agg(t=("t", "median"), y=("nmol", "median"))
        ax.plot(m.t, m.y, color=INK, lw=1.6, marker="o", ms=3.5, mfc="white", mec=INK, mew=1.0, zorder=4)
        n, nr = int(len(ids)), int(resp[grp == g].sum())
        ax.set_title(f"{LABEL[g]}\n{nr}/{n} responders", loc="left")
        ax.set_yscale("log")
        ax.yaxis.set_major_locator(FixedLocator(yt)); ax.yaxis.set_minor_locator(NullLocator())
        ax.set_yticklabels([str(v) for v in yt])
        ax.set_xticks([0, 60, 120, 180]); ax.set_xlim(-25, 190)
    for ax in axes[1:]:
        plt.setp(ax.get_yticklabels(), visible=False)
    axes[0].set_ylabel("salivary cortisol (nmol/L, log)")
    axes[1].set_xlabel("minutes from task onset")
    axes[0].text(6, axes[0].get_ylim()[1], "task", ha="center", va="top", fontsize=7, color=INK2)
    lo = min(L.nmol.min() * 0.85, 1.5)
    axes[0].set_ylim(lo, L.nmol.max() * 1.15)

    # panel 4: individual rise, strip + median
    ax = fig.add_subplot(outer[0, 1])
    rng = np.random.default_rng(0)
    for i, g in enumerate(GROUPS):
        v = rise[grp == g].dropna()
        x = i + rng.uniform(-0.16, 0.16, len(v))
        ax.scatter(x, v, s=9, color=np.where(v >= RESPONDER_NMOL, COL[g], GREY), edgecolor="none", zorder=2)
        ax.plot([i - 0.28, i + 0.28], [v.median()] * 2, color=INK, lw=1.6, zorder=3)
    ax.axhline(RESPONDER_NMOL, color=INK2, lw=0.8, ls="--", zorder=1)
    ax.axhline(0, color=INK2, lw=0.6, zorder=1)
    ax.set_xticks(range(3)); ax.set_xticklabels(GROUPS)
    ax.set_xlim(-0.55, 2.55)
    ax.set_ylabel("peak rise from T1 (nmol/L)")
    ax.set_title("Peak rise\nmax(T2–T4) − T1", loc="left")
    ax.text(2.55, RESPONDER_NMOL, " 1.5", va="center", ha="left", fontsize=7, color=INK2)
    fig.savefig(out / "cortisol_individual.png")

    # ---------------- summary (aggregates only)
    tmed = L.groupby(["group", "sample"]).t.median().unstack()
    lines = ["# A03 — individual cortisol responses (aggregate summary, no IDs)", "",
             f"Values: SPSS means x {UG_TO_NMOL} (nmol/L); {n_replaced} values taken from protocol duplicates (D16). "
             f"Times: own protocol time stamp; replaced by the group median: {int((L.t_flag == 'missing').sum())} missing, "
             f"{int((L.t_flag == 'far_from_group_median').sum())} > 30 min (T6: 60 min) from the group median, "
             f"{int((L.t_flag == 'out_of_order').sum())} out of order (of {len(L)}; list in PRIVATE_time_flags.csv).", "",
             "## Sampling time, minutes from task onset (median)", "", "| group | T1 | T2 | T3 | T4 | T5 | T6 |", "|---|---|---|---|---|---|---|"]
    lines += [f"| {g} | " + " | ".join(f"{tmed.loc[g, k]:+.0f}" for k in range(1, 7)) + " |" for g in GROUPS]
    lines += ["", "## Individual response: peak rise max(T2..T4) − T1", "",
              "| group | n | responders (≥ 1.5 nmol/L) | median rise [IQR] (nmol/L) | peak at T2 / T3 / T4 (responders) |", "|---|---|---|---|---|"]
    for g in GROUPS:
        v = rise[grp == g].dropna(); rr = resp[grp == g] & rise[grp == g].notna()
        pk = peak[(grp == g) & resp].value_counts()
        lines.append(f"| {g} | {len(v)} | {int(rr.sum())} ({rr.sum() / len(v):.0%}) | {v.median():+.1f} [{v.quantile(.25):+.1f}, {v.quantile(.75):+.1f}] | "
                     f"{int(pk.get(2, 0))} / {int(pk.get(3, 0))} / {int(pk.get(4, 0))} |")
    (out / "cortisol_individual_summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\n[done] -> {out}")


if __name__ == "__main__":
    main()
