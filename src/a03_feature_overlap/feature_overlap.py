#!/usr/bin/env python3
"""Praat vs eGeMAPS: empirical agreement of conceptually matched features (group-blind, aggregate only).
Features are averaged over L/R; r_level across all recordings, r_delta for VSA1 - VSA0 within person."""
import re, sys, json
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats

PAIRS = [  # (praat, egemaps, note)
    ("f0_mean_st", "F0semitoneFrom27_5Hz_sma3nz_amean", "mean F0 in semitones; reference 100 Hz vs 27.5 Hz (constant +22.35 st offset), different pitch tracker"),
    ("f0_median_st", "F0semitoneFrom27_5Hz_sma3nz_percentile50_0", "median F0"),
    ("f0_p10_st", "F0semitoneFrom27_5Hz_sma3nz_percentile20_0", "low F0: 10th vs 20th percentile"),
    ("f0_p90_st", "F0semitoneFrom27_5Hz_sma3nz_percentile80_0", "high F0: 90th vs 80th percentile"),
    ("f0_range_st", "F0semitoneFrom27_5Hz_sma3nz_pctlrange0_2", "F0 range: p10-p90 vs p20-p80"),
    ("f0_sd_st", "F0semitoneFrom27_5Hz_sma3nz_stddevNorm", "F0 variability: SD vs coefficient of variation"),
    ("jitter_local", "jitterLocal_sma3nz_amean", "jitter: Praat global vs frame-wise mean"),
    ("shimmer_local", "shimmerLocaldB_sma3nz_amean", "shimmer: % vs dB"),
    ("hnr_mean_db", "HNRdBACF_sma3nz_amean", "harmonics-to-noise ratio"),
    ("intensity_mean_db_rel", "equivalentSoundLevel_dBp", "level: intensity dB vs equivalent sound level"),
    ("intensity_mean_db_rel", "loudness_sma3_amean", "level vs psychoacoustic loudness"),
    ("intensity_sd_db", "loudness_sma3_stddevNorm", "level variability"),
    ("speech_rate_syl_s", "loudnessPeaksPerSec", "rate: intensity-peak syllables vs loudness peaks"),
    ("pause_mean_s", "MeanUnvoicedSegmentLength", "pauses (silence-based) vs unvoiced segments"),
    ("phonation_time_s", "MeanVoicedSegmentLengthSec", "phonation vs voiced segment length"),
]

def main(feat_csv, out_dir):
    f = pd.read_csv(feat_csv, dtype={"pid": str, "date": str})
    f = f.rename(columns={c: re.sub(r"\W", "_", c) for c in f.columns if c.startswith("egemaps_")})
    keys = ["pid", "date", "wav_rank"]
    cols = sorted({p for p, _, _ in PAIRS} | {"egemaps_" + e for _, e, _ in PAIRS})
    cols = [c for c in cols if c in f.columns]
    avg = f.groupby(keys)[cols + ["duration_total_s"]].mean().reset_index()
    avg = avg[avg.duration_total_s.between(20, 70)]
    w0, w1 = (avg[avg.wav_rank == k].set_index("pid") for k in (0, 1))
    rows = []
    for p, e, note in PAIRS:
        e = "egemaps_" + e
        if p not in avg or e not in avg:
            rows.append(dict(praat=p, egemaps=e, note=note, status="missing")); continue
        ok = avg[[p, e]].dropna()
        rl = stats.spearmanr(ok[p], ok[e])[0]
        j = w0.index.intersection(w1.index)
        dp, de = (w1.loc[j, p] - w0.loc[j, p]), (w1.loc[j, e] - w0.loc[j, e])
        m = dp.notna() & de.notna()
        rd = stats.spearmanr(dp[m], de[m])[0]
        rows.append(dict(praat=p, egemaps=e.replace("egemaps_", ""), n_recordings=len(ok), rho_level=round(rl, 3),
                         n_participants=int(m.sum()), rho_delta_vsa1_vsa0=round(rd, 3), note=note))
    R = pd.DataFrame(rows)
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    R.to_csv(out / "praat_egemaps_overlap_PUBLIC.csv", index=False)
    md = ["# Praat vs eGeMAPS: matched features (PUBLIC, aggregate)", "",
          "Spearman rho over all recordings (level) and over within-person change VSA1 - VSA0 (delta). Features averaged over L/R; 20-70 s rule applied.", "",
          "| Praat | eGeMAPS | rho level | rho delta | note |", "|---|---|---:|---:|---|"]
    for r in R.to_dict("records"):
        md.append(f"| {r['praat']} | {r['egemaps']} | {r.get('rho_level', '–')} | {r.get('rho_delta_vsa1_vsa0', '–')} | {r['note']} |")
    (out / "praat_egemaps_overlap_PUBLIC.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
