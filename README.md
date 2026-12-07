# Speech and Psychosocial Stress — Mannheim A03

Analysis code for the Mannheim A03 speech study (TU Dresden, Neuroimaging Center).

**Question.** Does acute psychosocial stress change the voice in standardized read speech? How does it compare with physical exercise and rest?

**Main finding.** The stressor produced a strong physiological response, but read speech showed no detectable vocal stress effect. The same methods do detect sex, speaker identity and practice effects.

![Cross-validated AUC: stress contrasts vs positive controls](docs/figures/discrimination_auc.png)

---

## Result in brief

**Design**

- Three arms: TSST (psychosocial stress), TEEB (moderate cycling) and REST (newspaper reading); n ≈ 37 per arm.
- Each participant read the same text aloud five times; blood pressure and salivary cortisol were paired with each recording.

**Manipulation check.** At the post-task recording, TSST participants showed:

- systolic blood pressure +14 mmHg;
- cortisol +7.5 nmol/L.

**Voice**

- Mean F0 change, TSST − REST: −0.15 semitones [−0.44, +0.15].
- An equivalence test bounds any increase at ≤ +0.10 st.
- No effect in any of 115 handcrafted, eGeMAPS or wav2vec2-emotion features.
- Multivariate stress classification is at chance (AUC 0.36–0.42).
- Nested cross-validation with tuned linear, RBF and polynomial-kernel SVMs is also at chance (AUC 0.46–0.52, permutation p ≥ .44).

**Positive controls**

| Task | AUC |
|---|---:|
| Sex | 0.97 |
| Practice effect of one repeated reading (REST only) | 0.76–0.92 |
| Late session (VSA0 vs VSA4) | 0.92–0.93 |

(nested CV with kernel SVMs; [figure](docs/figures/nested_cv_auc.png))

Speaker re-identification: 96% rank-1.

The null therefore reflects the signal, not an insensitive method.

**Full report:** [`docs/final_report.md`](docs/final_report.md) · **Supervisor feedback:** [round 1](docs/feedback_2026-11.md) (subjective vs cortisol, Praat vs eGeMAPS, AUC below 0.5, AUC vs precision) · [round 2](docs/feedback_2026-12.md) (individual cortisol, nested CV, kernel SVMs, change-score input)

---

## Responses to supervisor feedback

| Question | Short answer | Details |
|---|---|---|
| Does subjective stress agree with cortisol? | Yes. Only TSST raises subjective stress (PASA, +0.85, p < .001), cortisol and blood pressure; ΔPASA correlates with the cortisol rise (ρ = 0.25, p = .007). | [round 1, §1](docs/feedback_2026-11.md) |
| Which Praat and eGeMAPS features overlap? | About half of the 24 Praat features have an eGeMAPS counterpart (F0, jitter, shimmer, HNR, level, rate, pauses), none numerically identical. Both sets give the same conclusions. | [round 1, §2](docs/feedback_2026-11.md) |
| Is a TSST vs REST AUC below 0.5 a label error? | No. The same labels give AUC 0.81 from cortisol and 0.85 from cortisol + PASA + BP. 0.36–0.42 lies inside the chance range for n = 75 (pure noise: 0.35–0.63). | [round 1, §3](docs/feedback_2026-11.md) |
| Why AUC and not precision? | AUC uses all thresholds and both classes, and its chance level is always 0.5; precision depends on the threshold and on group sizes. | [round 1, §4](docs/feedback_2026-11.md) |
| Did cortisol change at the individual level? | Yes. 31/40 TSST participants rose (median +7.3 nmol/L), most peaking at T4 (~+40 min); TEEB and REST mostly declined. | [round 2, §1](docs/feedback_2026-12.md) |
| Why compare VSA1 and not VSA2 (cortisol peak)? | Vocal stress effects follow fast autonomic arousal, which peaks at VSA1 and has recovered by VSA2. VSA2 was tested anyway: no effect. | [round 2, §1](docs/feedback_2026-12.md) |
| Nested cross-validation and kernel SVMs? | Done: outer 5 × inner 5 folds, 10 repeats, linear / RBF / polynomial SVMs. Stress stays at chance (0.46–0.52); positive controls stay high. Without nesting, stress would falsely read up to 0.62. | [round 2, §2–3](docs/feedback_2026-12.md) |
| Why the change score as input? | The voice mainly encodes speaker identity (96% re-identification); the change score uses the pre/post design. A model given both recordings can learn the subtraction itself, and earlier end-to-end models (D3, D5) were at chance. | [round 2, §4](docs/feedback_2026-12.md) |

![Nested CV AUC by task, feature set and model](docs/figures/nested_cv_auc.png)

---

## Repository layout

```
├── README.md
├── requirements.txt
├── .gitignore                     # excludes all data, results and PRIVATE_* files
├── docs/
│   ├── final_report.md            # final results and interpretation
│   ├── decision_log.md            # analysis decisions and data audit (written before the group analyses)
│   ├── analysis_1b_report.md      # first-pass Step 1b report (superseded, kept for transparency)
│   ├── feedback_2026-11.md        # supervisor feedback, round 1
│   ├── feedback_2026-12.md        # supervisor feedback, round 2
│   └── figures/
└── src/
    ├── config.sh                  # shared paths (AUDIO_PROJECT, VENV, RESEARCH_MOUNT)
    ├── config.local.sh.example    # copy to config.local.sh for machine-specific values
    ├── a03_protocol_audit/        # Step 0: protocol / audio / SPSS linkage and QC
    ├── a03_features/              # Step 1a: acoustic feature extraction (blind)
    ├── a03_analysis_1b/           # Step 1b: hypothesis tests (H1–H3), sensitivity analyses
    ├── a03_step2/                 # Step 2: wav2vec2 emotion model, positive controls, final contrasts
    ├── a03_nested_svm/            # Step 3: nested CV with linear / RBF / polynomial SVMs
    ├── a03_cortisol_individual/   # individual cortisol trajectories at real sampling times
    └── a03_feature_overlap/       # Praat vs eGeMAPS agreement of matched features
```

---

## Pipeline

Run the steps in order. Each step reads the previous step's outputs from `$AUDIO_PROJECT/results/`.

| Step | Command | What it does | Runtime |
|---|---|---|---|
| 0 | `bash src/a03_protocol_audit/run.sh` | Parses experiment protocols (xlsx), inventories wav files and cross-checks against SPSS: group labels, cortisol, blood pressure, timing | ~5 min |
| 1a | `bash src/a03_features/run.sh test`, then `… start` | Praat features (F0, jitter, shimmer, HNR, CPPS, pauses, reading time) and eGeMAPS, per stereo channel, at 16 kHz | ~15 min (16 workers) |
| 1b | `bash src/a03_analysis_1b/run.sh` | ANCOVA on change VSA1 − VSA0 (H1, H2a with TOST, H2b), mixed models (H3), 9 sensitivity analyses, exploratory tables, trajectory figure | ~1 min |
| 2 | `bash src/a03_step2/run.sh` | (a) zero-shot audEERING wav2vec2 arousal/dominance/valence (GPU); (b) positive controls, discrimination analyses, speaker identification, final contrasts with the 20–70 s duration rule | ~20 min |
| 3 | `bash src/a03_nested_svm/run.sh test`, then `… start` | Nested CV (outer 5 × inner 5, 10 repeats) with logistic regression and linear, RBF and polynomial SVMs; permutation tests; non-nested estimate for comparison | ~1–2 h (tmux) |
| – | `bash src/a03_cortisol_individual/run.sh` | Individual cortisol trajectories at each participant's own sampling times; responder and peak-timing summary | ~10 s |
| – | `bash src/a03_feature_overlap/run.sh` | Correlation of conceptually matched Praat and eGeMAPS features (level and change) | ~10 s |

**Options**

- `FORCE=1` overwrites existing results.
- `TRIALS_ROOT=…` and `SPSS=…` override the default input locations.
- Step 2 also accepts `run.sh w2v2` or `run.sh controls` to run only one part.
- Step 3: `A03_TASKS=<regex>` runs a subset of tasks, `OUT=…` sets the output folder, and `python src/a03_nested_svm/a03_nested_svm.py --merge a.csv b.csv --out DIR` merges result files and redraws the figure.

---

## Setup

```bash
git clone <this repository>
cd a03-speech-stress
pip install --upgrade-strategy only-if-needed -r requirements.txt
cp src/config.local.sh.example src/config.local.sh   # then edit the paths
```

`$AUDIO_PROJECT` is expected to contain:

```
data/raw/A03_FP1_VSA/.../trials/<DATE>_<ID>_<GROUP>/vsa/original/STE-00N.wav
data/raw/A03_FP1_VSA/.../trials/<DATE>_<ID>_<GROUP>/<DATE>_<ID>_<GROUP>.xlsx    # protocol
data/private_a03_metadata/Gesamt_A03_*.zip                                     # SPSS metadata
```

---

## Data and privacy

- **No data are included in this repository.** Audio, protocols, SPSS metadata and all participant-level outputs are restricted research data held at TU Dresden.
- **Output naming:**
  - `PRIVATE_*` files contain participant-level information. They stay on the authorized research storage and are git-ignored.
  - `*_PUBLIC.*` files contain group-level aggregates only. This naming does not replace institutional approval before anything is shared.
- **Pretrained model.** Step 2a downloads [`audeering/wav2vec2-large-robust-12-ft-emotion-msp-dim`](https://huggingface.co/audeering/wav2vec2-large-robust-12-ft-emotion-msp-dim) at run time. It is licensed CC BY-NC-SA 4.0 for research use only. Its weights are not redistributed here.

---

## Notes on analysis status

- The analysis plan was fixed and dated in advance (`docs/decision_log.md`) but **not pre-registered**. The data had been analysed previously in exploratory machine-learning experiments.
- Final numbers come from Step 2, which applies the 20–70 s duration rule. Step 1b results are kept for transparency; its conclusions are unchanged.
- Step 3 (nested CV) was added after supervisor feedback in December 2026; it confirms the Step 2 conclusions.

---

## Contact

Yunzhuo Dong · Neuroimaging Center, TU Dresden · Supervisor: Michael Marxen

## License

*To be decided* (add a `LICENSE` file before making the repository public).
