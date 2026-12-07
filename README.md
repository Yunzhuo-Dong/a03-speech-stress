# Speech and Psychosocial Stress — Mannheim A03

Analysis code and results for the Mannheim A03 speech study (TU Dresden, Neuroimaging Center).

**Question.** Does acute psychosocial stress change the voice in standardized read speech, compared with physical exercise and rest?

**Answer.** No. The Trier Social Stress Test produced a strong subjective, endocrine and cardiovascular stress response. Read speech recorded 1–3 min later showed no vocal stress effect, although the same methods readily detect sex, speaker identity and practice effects.

![Subjective stress, cortisol and blood pressure by group; TSST vs REST AUC from physiology vs speech](docs/figures/manipulation_check.png)

---

## Study

| Arm | n* | Task | Physiological profile |
|---|---:|---|---|
| TSST | 36 | Trier Social Stress Test | Sympathetic + cortisol response |
| TEEB | 36 | 10 min moderate cycling | Sympathetic response only |
| REST | 39 | Newspaper reading | Neither |

\* Participants with the baseline and post-task recording (111 of 121).

- **Recordings.** Each participant read the same text aloud five times (~42 s each):
  - **VSA0**, 8 min before the task (baseline);
  - **VSA1**, 1–3 min after the task (primary window);
  - VSA2–VSA4, up to ~3 h later.
- **Physiology.** Blood pressure was measured and a salivary cortisol sample taken at each recording. Subjective stress (PASA) was rated before and after the task.

---

## Methods

- **Features** (per stereo channel at 16 kHz, then averaged over the two channels):
  - Praat: 24 features (F0 in semitones, jitter, shimmer, HNR, CPPS, intensity, pauses, reading time, speech rate);
  - eGeMAPS: 88 features;
  - audEERING wav2vec2 emotion model, zero-shot: arousal, dominance, valence and a 1024-d embedding.
- **Outcome.** The within-person change VSA1 − VSA0.
- **Hypothesis tests.**
  - ANCOVA (change ~ group + baseline + sex + session time + recording format) with equivalence testing (TOST, ±0.5 st).
  - FDR-corrected tests of all 115 features.
  - Mixed models of within-person coupling between voice, blood pressure and cortisol.
- **Classification.** Nested cross-validation by participant, repeated 10 times with permutation tests (200 permutations):
  - outer 5 folds for evaluation;
  - inner 5 folds for model selection;
  - models: logistic regression and SVMs with linear, RBF and polynomial kernels.
- **Positive controls.** Sex; recording order within each arm (practice effect of one repeated reading); late vs early session; speaker re-identification.

---

## Results

### Manipulation check: the stressor worked

| Arm | ΔSBP at VSA1 (mmHg) | Δcortisol T4 − T1 (nmol/L) | Cortisol responders† | ΔPASA stress index |
|---|---:|---:|---:|---:|
| TSST | **+13.9** | **+7.5** | **78%** | **+0.90** |
| TEEB | +9.5 | −2.2 | 27% | −0.02 |
| REST | +6.1 | −2.3 | 28% | +0.05 |

† Individual peak rise max(T2–T4) − T1 ≥ 1.5 nmol/L, at each participant's own sampling times; TSST responders mostly peak at T4 (~40 min after task onset).

### Voice: no stress effect

- **Mean F0 change, TSST − REST:** −0.15 st [−0.44, +0.15], p = .33.
  - An equivalence test excludes any increase larger than **+0.10 st** (p_TOST = .009).
- **Secondary outcomes.** F0 range, CPPS, reading time and emotion-model arousal, dominance and valence: all n.s.
- **All 115 features.** No feature survives FDR correction.
- **Within-person coupling.** F0 does not track blood pressure or cortisol across the five recordings, including at the cortisol peak (VSA2).

### Classification: stress at chance, positive controls high

![Nested CV AUC by task, feature set and model](docs/figures/nested_cv_auc.png)

Nested-CV AUC, model chosen in the inner loop (permutation p):

| Task | Praat | eGeMAPS | w2v2 scores | w2v2 embedding |
|---|---|---|---|---|
| **Stress: TSST vs REST** | **0.51** (.45) | **0.52** (.44) | **0.49** (.61) | **0.46** (.69) |
| Baseline TSST vs REST (must be chance) | 0.41 (.90) | 0.51 (.46) | 0.42 (.85) | 0.48 (.61) |
| Sex | 0.97 (.005) | 0.98 (.005) | 0.76 (.005) | 0.98 (.005) |
| Practice: VSA0 vs VSA1, REST only | 0.76 (.01) | 0.66 (.09) | 0.80 (.005) | 0.92 (.005) |
| Late session: VSA0 vs VSA4 | 0.92 (.005) | 0.78 (.005) | 0.78 (.005) | 0.93 (.005) |

- **Physiology vs speech.** The same labels separate TSST from REST by cortisol (AUC 0.80) and by cortisol + PASA + BP (0.85), but not by speech.
- **Speaker identity.** Speakers are re-identified from one reading to the next with 96% accuracy (embedding; chance 0.9%).
- **Exercise.** After cycling, speech was slower with more pausing, consistent with respiratory load, but this did not survive correction.

### Why the null is informative

1. **The stressor was active during the recording.** SBP was +14 mmHg at VSA1.
2. **Equivalence, not just non-significance.** The F0 increase is bounded at ≤ +0.10 st.
3. **The measurements are precise.** F0 baseline–post r = 0.993; inter-channel r = 0.985 for ΔF0.
4. **The method is sensitive.** It detects a single repeated reading (0.76–0.92) but not stress (0.46–0.52).
5. **Every analysis agrees.** Hypothesis tests, 115 features, five classifiers × four feature sets, a pretrained emotion model and within-person coupling are all null for stress; nine sensitivity analyses give the same answer.

**Limitations.**

- **Task.** Read speech only. Published TSST effects come mostly from the spontaneous TSST speech itself.
- **Timing.** VSA1 follows the stressor rather than occurring during it.
- **Sample size.** ~37 per arm.
- **Not pre-registered.** The analysis plan was fixed and dated in advance, but not registered.

Full report: [`docs/final_report.md`](docs/final_report.md).

---

## Repository layout

```
├── README.md
├── requirements.txt
├── .gitignore                     # excludes all data, results and PRIVATE_* files
├── docs/
│   ├── final_report.md            # full report
│   ├── decision_log.md            # analysis decisions and data audit
│   ├── feedback.md                # supervisor questions and responses
│   └── figures/
└── src/
    ├── config.sh                  # shared paths (AUDIO_PROJECT, VENV, RESEARCH_MOUNT)
    ├── config.local.sh.example    # copy to config.local.sh for machine-specific values
    ├── a03_protocol_audit/        # protocol / audio / SPSS linkage and QC
    ├── a03_features/              # acoustic feature extraction
    ├── a03_analysis_1b/           # hypothesis tests, mixed models, sensitivity analyses
    ├── a03_step2/                 # emotion model, ANCOVA, all-feature tests, speaker identification
    ├── a03_nested_svm/            # nested cross-validation with linear and kernel SVMs
    ├── a03_cortisol_individual/   # individual cortisol responses at real sampling times
    └── a03_feature_overlap/       # agreement of matched Praat and eGeMAPS features
```

---

## Pipeline

Run in order; each step reads earlier outputs from `$AUDIO_PROJECT/results/`.

| Step | Command | What it does | Runtime |
|---|---|---|---|
| 0 | `bash src/a03_protocol_audit/run.sh` | Links protocols, audio and SPSS; checks groups, cortisol, blood pressure and timing | ~5 min |
| 1 | `bash src/a03_features/run.sh test`, then `… start` | Praat and eGeMAPS features | ~15 min |
| 2 | `bash src/a03_analysis_1b/run.sh` | Mixed models (within-person coupling, time course), sensitivity analyses | ~1 min |
| 3 | `bash src/a03_step2/run.sh` | wav2vec2 emotion model; ANCOVA with TOST; all-feature tests; speaker identification | ~20 min |
| 4 | `bash src/a03_nested_svm/run.sh test`, then `… start` | Nested CV with five classifiers and permutation tests | ~1–2 h |
| – | `bash src/a03_cortisol_individual/run.sh` | Individual cortisol responses and summary | ~10 s |
| – | `bash src/a03_feature_overlap/run.sh` | Praat vs eGeMAPS agreement | ~10 s |

**Options**

- `FORCE=1` overwrites existing results.
- `TRIALS_ROOT=…` and `SPSS=…` override the default input locations.
- For step 4:
  - `A03_TASKS=<regex>` runs a subset of tasks;
  - `OUT=…` sets the output folder;
  - `python src/a03_nested_svm/a03_nested_svm.py --merge a.csv b.csv --out DIR` merges result files and redraws the figure.

---

## Setup

```bash
git clone https://github.com/Yunzhuo-Dong/a03-speech-stress.git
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

- **No data are included.** Audio, protocols, SPSS metadata and participant-level outputs are restricted research data held at TU Dresden.
- **Output naming.**
  - `PRIVATE_*` files hold participant-level information; they stay on the research storage and are git-ignored.
  - `*_PUBLIC.*` files hold group-level aggregates only. This naming does not replace institutional approval before sharing.
- **Pretrained model.** [`audeering/wav2vec2-large-robust-12-ft-emotion-msp-dim`](https://huggingface.co/audeering/wav2vec2-large-robust-12-ft-emotion-msp-dim) is downloaded at run time. It is licensed CC BY-NC-SA 4.0 for research use only; its weights are not redistributed here.

---

## Contact

Yunzhuo Dong · Neuroimaging Center, TU Dresden · Supervisor: Michael Marxen

## License

*To be decided.*
