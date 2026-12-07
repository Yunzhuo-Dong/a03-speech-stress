# Mannheim A03 — Speech and Psychosocial Stress: Full Report

**TU Dresden, Neuroimaging Center** · Researcher: Yunzhuo Dong · Supervisor: Michael Marxen
**Date:** 2026-12-07

**Status.** Final analysis. The analysis decisions were fixed and dated before the group comparisons were run ([decision_log.md](decision_log.md)); the plan was not pre-registered.

---

## 1. Summary

- **Question.** Does acute psychosocial stress (TSST) change the voice in standardized read speech, compared with physical exercise (TEEB) and rest (REST)?
- **The stressor worked.** When the post-task recording was made, TSST participants had systolic blood pressure +14 mmHg above baseline. Their cortisol rose by +7.5 nmol/L, peaking ~40 min after task onset, and their subjective stress (PASA) rose too. Neither cortisol nor subjective stress changed in TEEB or REST.
- **The voice did not change.**
  - Mean F0 change, TSST − REST: −0.15 semitones [−0.44, +0.15]. An equivalence test excludes any increase larger than +0.10 st.
  - None of 115 handcrafted, eGeMAPS or emotion-model features shows a stress effect after correction.
  - Nested cross-validation with logistic regression and linear, RBF and polynomial-kernel SVMs: TSST vs REST AUC 0.46–0.52 (permutation p ≥ .44).
- **The method is sensitive.** The same features and classifiers detect sex (AUC 0.97–0.98), speaker identity (96% re-identification) and the practice effect of one repeated reading (AUC 0.76–0.92).
- **Conclusion.** A strong cardiovascular, endocrine and subjective stress response leaves no measurable trace in read speech recorded 1–3 min after the stressor.

![Subjective stress, cortisol and blood pressure by group; TSST vs REST AUC from physiology vs speech](figures/manipulation_check.png)

---

## 2. Design and data

### 2.1 Arms

| Arm | Task | Physiological profile |
|---|---|---|
| TSST | Trier Social Stress Test | Sympathetic + HPA (cortisol) response |
| TEEB | 10 min ergometer cycling (2 min warm-up + 8 min moderate) | Sympathetic response, no HPA response |
| REST | Newspaper reading | Neither |

### 2.2 Recordings

The same standardized text was read aloud five times (VSA0–VSA4, ~42 s each). Blood pressure was measured at each recording, and a salivary cortisol sample was paired with each.

| Recording | Timing (median, from task onset) | Paired cortisol | Role |
|---|---|---|---|
| VSA0 | −8 min | T1 | Baseline |
| VSA1 | +14 to +17 min (1–3 min after the task) | T3 | Primary window |
| VSA2 | ~+40 min | T4 | Cortisol peak |
| VSA3 | ~+65 min | T5 | — |
| VSA4 | ~+167 min, after fMRI | T6 | — |

T2 (+3–4 min) has no recording. An alcohol-cue task (BarLab) lies between VSA1 and VSA2, IAT/DPT between VSA2 and VSA3, and fMRI between VSA3 and VSA4, identically in all arms.

### 2.3 Sample

- 121 A03 participants; 116 with audio.
- Primary sample (VSA0 and VSA1 available): **111** — TSST 36, TEEB 36, REST 39.
- Duration rule: recordings < 20 s or > 70 s are excluded (6 of 574).
- Group label: SPSS `a03_type`, which agrees with every protocol header.

---

## 3. Methods

### 3.1 Features

All features are computed per stereo channel at 16 kHz and averaged over the two channels.

| Feature set | Content | Dimensions |
|---|---|---:|
| Praat (Parselmouth) | F0 in semitones (mean, median, SD, p10, p90, range), jitter, shimmer, HNR, CPPS, intensity, pauses, reading time, estimated speech rate | 24 |
| eGeMAPS (openSMILE) | Standard acoustic parameter set | 88 |
| audEERING wav2vec2 emotion model, zero-shot | Arousal, dominance, valence | 3 |
| Same model, mean-pooled embedding | Hidden-state representation | 1024 |

F0 floor and ceiling are set per speaker from a first pass over all of that speaker's recordings. The two channels agree closely: for the change in mean F0, r = 0.985.

### 3.2 Outcome

The **change score** VSA1 − VSA0. Each participant serves as their own control. Speaker identity dominates the acoustic representation (Section 6.2), and the stress information can only lie in the difference between the pre- and post-task readings.

### 3.3 Hypothesis tests

- **ANCOVA** on the change score: change ~ group + baseline + sex + session start time + recording format. Reference group REST.
- **Outcomes.** Primary: mean F0 (st). Secondary, Holm-corrected: F0 range, CPPS, reading time; plus the three emotion-model scores.
- **Equivalence.** TOST with bounds ±0.5 st for the primary outcome.
- **All features.** Every feature is tested in the same model, with FDR correction within each feature family.
- **Within-person coupling.** A linear mixed model over all recordings relates F0 to person-centred SBP and log-cortisol.

### 3.4 Classification: nested cross-validation

| Model | Inner-loop grid |
|---|---|
| L2 logistic regression | C ∈ {0.001, 0.01, 0.1, 1, 10} |
| SVM, linear kernel | C ∈ {0.001, 0.01, 0.1, 1, 10} |
| SVM, RBF kernel, K = exp(−γ‖x − x′‖²) | C ∈ {0.1, 1, 10, 100} × γ ∈ {0.1, 1, 10}/p |
| SVM, polynomial kernel, K = (γ x·x′ + 1)² | C ∈ {0.01, 0.1, 1, 10}, γ = 1/p |
| **auto** | The inner loop chooses the model family *and* its hyperparameters |

- **Pipeline.** Standardization fitted on training data only, then the classifier, with `class_weight='balanced'`. γ is scaled by 1/p (p = number of features), so one grid serves 3 to 1024 features.
- **Nesting.**
  - Outer 5 folds estimate performance and are never used for a choice.
  - Inner 5 folds, inside each outer training part, select by ROC-AUC.
  - All splits are by participant; the procedure is repeated 10 times with new splits.
- **Significance.** 200 label permutations, each re-running the whole nested procedure (auto and RBF-SVM). p = .005 is the smallest attainable value.
- **AUC** is the probability that a randomly chosen positive participant scores higher than a randomly chosen negative one. Chance is 0.5 regardless of group sizes. Balanced accuracy, sensitivity and specificity are also reported in the results files.
- **Tasks.**
  - Group contrasts on the change score: TSST vs REST, TEEB vs REST, TSST vs TEEB.
  - A baseline sanity check: TSST vs REST from VSA0, which must be at chance.
  - Positive controls: sex; recording format; recording order within each arm (VSA0 vs VSA1); late session (VSA0 vs VSA4).

### 3.5 Speaker identification

Each participant's VSA1 feature vector is matched to the nearest VSA0 vector among all 111 participants (z-scored, Euclidean distance; no training).

---

## 4. Manipulation check

### 4.1 Group level

| Arm | ΔSBP at VSA1 (mmHg) | ΔHR during task (bpm)* | Δcortisol T4 − T1 (nmol/L) | ΔPASA stress index |
|---|---:|---:|---:|---:|
| TSST | **+13.9** | +18 | **+7.5** | **+0.90** |
| TEEB | +9.5 | **+31** | −2.2 | −0.02 |
| REST | +6.1 | +12 | −2.3 | +0.05 |

\* n = 66 with ECG.

- **Subjective stress.** PASA after the task, adjusted for before: TSST − REST +0.85 [+0.41, +1.29], p < .001.
- **The arms differ as intended.** TSST raises subjective stress, cortisol and BP. TEEB raises heart rate the most, but neither cortisol nor subjective stress.
- **The same labels separate the arms on physiology** (nested CV, auto pipeline, TSST vs REST):

  | Measure | AUC |
  |---|---:|
  | Cortisol rise | 0.80 |
  | PASA change | 0.64 |
  | SBP change | 0.64 |
  | Cortisol + PASA + SBP | 0.85 |

### 4.2 Individual cortisol responses

Each participant's six samples were placed at that participant's own protocol time stamp. Peak rise = max(T2–T4) − T1.

| Arm | Responders (peak rise ≥ 1.5 nmol/L) | Peak rise, median [IQR] (nmol/L) | Peak sample of responders (T2 / T3 / T4) |
|---|---|---|---|
| TSST | 31/40 (78%) | +7.3 [+2.6, +11.4] | 1 / 5 / 25 |
| TEEB | 11/41 (27%) | +0.1 [−1.7, +1.5] | 1 / 6 / 4 |
| REST | 11/40 (28%) | −0.4 [−2.1, +2.3] | 2 / 4 / 5 |

- Most TSST participants rise, peak at T4 (~+40 min) and recover. Most TEEB and REST participants decline along the circadian slope.
- ΔPASA correlates with the cortisol rise across participants: ρ = 0.25, p = .007.
- Three protocol time stamps were mistyped (negative times for late samples); they are placed at the group median time. The individual-trajectory figure is participant-level data and stays on the research disk.

---

## 5. Voice: hypothesis tests

### 5.1 Group contrasts on the change VSA1 − VSA0 (ANCOVA)

Each cell: estimate [95% CI], p.

| Outcome | TSST − REST | TSST − TEEB | TEEB − REST |
|---|---|---|---|
| **F0 mean (st)** — primary | −0.15 [−0.44, +0.15], p = .33 | −0.18 [−0.48, +0.11], p = .22 | +0.04 [−0.25, +0.33], p = .79 |
| F0 range (st) | −0.10 [−0.48, +0.28], p = .59 | +0.16 [−0.23, +0.55], p = .42 | −0.26 [−0.65, +0.12], p = .18 |
| CPPS (dB) | −0.06 [−0.20, +0.09], p = .45 | −0.07 [−0.22, +0.07], p = .33 | +0.02 [−0.13, +0.16], p = .81 |
| Reading time (s) | −0.15 [−1.80, +1.50], p = .86 | +0.95 [−0.73, +2.63], p = .26 | −1.10 [−2.75, +0.55], p = .19 |
| w2v2 arousal | −0.008 [−0.026, +0.009], p = .35 | +0.008, p = .38 | −0.017 [−0.035, +0.001], p = .07 |
| w2v2 dominance | −0.004, p = .54 | +0.008, p = .27 | −0.012, p = .08 |
| w2v2 valence | −0.004, p = .49 | +0.001, p = .84 | −0.006, p = .37 |

### 5.2 Equivalence (F0 mean, bounds ±0.5 st)

| Contrast | 90% CI | p_TOST | Conclusion |
|---|---|---:|---|
| TSST − REST | [−0.39, +0.10] | .009 | Equivalent |
| TSST − TEEB | [−0.43, +0.07] | .018 | Equivalent |

### 5.3 Robustness

- **Sensitivity analyses.** Nine variants agree, all p ≥ .32 for TSST − REST: HC3 standard errors, Huber regression, baseline-only model, exclusion of flagged participants, timestamp-verified subset, left channel only, right channel only, and others.
- **Arousal adjustment.** Adding ΔSBP or ΔHR as covariates does not reveal a masked effect.
- **All features.** Across 115 features (24 Praat + 88 eGeMAPS + 3 w2v2), TSST − REST: 1 test with uncorrected p < .05 (≈ 6 expected by chance), 0 with FDR q < .05.

### 5.4 Within-person coupling and the cortisol peak

- Across all five recordings (113 participants, 550 recordings), F0 does not track within-person SBP (+0.001 st/mmHg, p = .59) or log-cortisol (p = .20). The same holds for F0 range, CPPS and reading time.
- **VSA2**, which coincides with the cortisol peak, shows no effect either. Group × time mixed model, TSST − REST change to VSA2:

  | Outcome | Estimate | p |
  |---|---|---|
  | F0 | −0.09 st | .53 |
  | F0 range | 0.00 | .999 |
  | CPPS | −0.03 | .74 |

- **Why VSA1 is the primary window.** Vocal stress effects follow fast autonomic arousal. The SBP difference TSST − REST is 7.8 mmHg at VSA1 but only ~2 mmHg at VSA2.

---

## 6. Classification and positive controls

![Nested CV AUC by task, feature set and model](figures/nested_cv_auc.png)

### 6.1 Nested cross-validation

Nested AUC of the **auto** pipeline (permutation p):

| Task | Praat | eGeMAPS | w2v2 scores | w2v2 embedding |
|---|---|---|---|---|
| **Stress: TSST vs REST (Δ)** | **0.51** (.45) | **0.52** (.44) | **0.49** (.61) | **0.46** (.69) |
| Exercise: TEEB vs REST (Δ) | 0.46 (.73) | 0.50 (.50) | 0.57 (.21) | 0.50 (.49) |
| Stress vs exercise: TSST vs TEEB (Δ) | 0.42 (.88) | 0.59 (.10) | 0.56 (.26) | 0.43 (.77) |
| Sanity: TSST vs REST at baseline | 0.41 (.90) | 0.51 (.46) | 0.42 (.85) | 0.48 (.61) |
| Sex (VSA0) | 0.97 (.005) | 0.98 (.005) | 0.76 (.005) | 0.98 (.005) |
| Practice: VSA0 vs VSA1, REST only | 0.76 (.01) | 0.66 (.09) | 0.80 (.005) | 0.92 (.005) |
| VSA0 vs VSA1, TEEB only | 0.79 (.015) | 0.72 (.04) | 0.67 (.065) | 0.92 (.005) |
| VSA0 vs VSA1, TSST only | 0.81 (.005) | 0.64 (.13) | 0.76 (.015) | 0.92 (.005) |
| Late session: VSA0 vs VSA4 | 0.92 (.005) | 0.78 (.005) | 0.78 (.005) | 0.93 (.005) |
| Recording format (96 vs 44.1 kHz) | 0.60 (.09) | 0.76 (.005) | 0.67 (.01) | 0.62 (.05) |

TSST vs REST by model (nested AUC):

| Feature set | Logistic | Linear SVM | RBF SVM | Poly SVM | auto |
|---|---:|---:|---:|---:|---:|
| Praat | 0.37 | 0.42 | 0.52 | 0.50 | 0.51 |
| eGeMAPS | 0.46 | 0.49 | 0.52 | 0.51 | 0.52 |
| w2v2 scores | 0.47 | 0.48 | 0.51 | 0.56 | 0.49 |
| w2v2 embedding | 0.35 | 0.35 | 0.47 | 0.37 | 0.46 |

- **No model detects stress.** All 20 combinations lie at chance; RBF-SVM permutation p = .40–.64.
- **Values below 0.5 are chance, not a label error.** The linear models on the 1024-d embedding reach 0.35 both for stress and for the baseline task, where the true AUC is 0.5.
- **Nesting matters.** Reporting the best grid score without nesting would give 0.52–0.62 for TSST vs REST, and 0.53–0.62 for the baseline task.

### 6.2 Speaker identification

VSA1 matched to the same person's VSA0 among 111 speakers (chance 0.9%):

| Feature set | Rank-1 | Top-5 |
|---|---:|---:|
| Praat | 50% | 77% |
| eGeMAPS | 82% | 91% |
| w2v2 scores | 11% | 33% |
| w2v2 embedding | **96%** | 99% |

### 6.3 Interpretation

1. **Speaker identity and sex dominate** the acoustic representation.
2. **Within-person change is detectable.** The second reading of the same text (REST, no intervention) differs systematically from the first:
   - wider F0 range (+0.47 st, dz = 0.53) and larger F0 SD (dz = 0.57);
   - faster reading (−1.5 s);
   - higher emotion-model arousal and dominance (dz = 0.71–0.74).
3. **Stress adds nothing beyond practice.** Recording order is detected equally well in each arm (Praat: REST 0.76, TEEB 0.79, TSST 0.81), and the TSST pre–post changes match those in REST.
4. **Recording format is partly detectable,** mainly through pause measures, shimmer, HNR and the Hammarberg index. Format is confounded with year, is constant within 115 of 116 participants and is a covariate in all models.

---

## 7. Exercise (TEEB): a consistent trend, not a confirmed effect

After cycling, participants read with less phonation time (−5.0 s), slower speech (−0.44 syll/s), more pausing (+4.1 s total pause) and higher intensity (+2.0 dB) than after rest.

- **Direction.** All four effects match post-exercise respiratory load (d = 0.48–0.62, uncorrected p = .01–.05).
- **Not established.** None survives FDR correction (q ≥ .12), and nested classification of TEEB vs REST is at chance.

---

## 8. Why this is a strong negative result

1. **The manipulation worked at the moment of recording.** SBP +14 mmHg during VSA1; cortisol +7.5 nmol/L; subjective stress up; 78% cortisol responders.
2. **Equivalence, not just non-significance.** The F0 increase is bounded at ≤ +0.10 st.
3. **High measurement precision.** F0 baseline–post r = 0.993; ΔF0 inter-channel r = 0.985.
4. **The method is sensitive.** The same pipeline detects a single repeated reading (AUC 0.76–0.92) but not psychosocial stress (0.46–0.52).
5. **Every level of analysis agrees:**
   - hypothesis-driven outcomes;
   - 115 features;
   - five classifiers × four feature sets under nested cross-validation;
   - a pretrained emotion model;
   - arousal-adjusted models;
   - within-person physiological coupling, including at the cortisol peak.
6. **Robustness.** Nine analytic variants, the duration rule and both microphone channels give the same answer.

---

## 9. Limitations

- **Task.** Standardized reading only. Published TSST voice effects come mostly from the spontaneous TSST speech itself.
- **Timing.** VSA1 was recorded 1–3 min *after* the stressor, when the social-evaluative situation had ended (autonomic arousal was still elevated).
- **Equivalence bound.** ±0.5 st still needs to be justified against published TSST F0 effect sizes.
- **Sample size.** ~37 per arm. Between-group power is 80% for ≈ 0.4 st (d ≈ 0.65), although the equivalence interval excludes increases above 0.10 st.
- **Recording format.** Format varies by year; it is handled as a covariate.
- **Not pre-registered.** The data had been analysed before in exploratory machine-learning experiments; the present plan was fixed and dated before the group comparisons.

---

## 10. Conclusions

In a three-arm design with verified subjective, endocrine and cardiovascular stress responses, standardized read speech recorded shortly after the TSST shows no vocal signature of psychosocial stress. This holds for handcrafted acoustics, eGeMAPS and a pretrained wav2vec2 emotion model, and for linear and kernel classifiers under nested cross-validation. The same tools readily detect sex, speaker identity and practice effects. Voice-based stress detection therefore appears to depend on the speaking situation (spontaneous, socially evaluated speech) rather than on the presence of a physiological stress state.

**Future work**

1. Analyse speech recorded *during* the TSST, if recordings exist.
2. Use within-person designs with matched spontaneous speech at baseline and under stress.
3. Test the exercise–breathing hypothesis directly, with breath-pause detection, in an independent sample.
