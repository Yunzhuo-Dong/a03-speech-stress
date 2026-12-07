# A03 — Responses to supervisor feedback, round 1 (2026-11-17)

Four questions came up after the presentation. Analyses 1 and 3 were run on the SPSS metadata (group-level results only). Analysis 2 has a short script, `src/a03_feature_overlap/`.

![Manipulation check and label check](figures/manipulation_check.png)

---

## 1. Does subjective stress agree with cortisol? (manipulation check)

**Subjective measure.** The only in-session subjective stress measure in the dataset is the **PASA** (Primary Appraisal Secondary Appraisal; Gaab, 2009). It was given twice: before the task and in the post-task questionnaire block (please confirm exact timing with the study team).

- The **stress index** is primary appraisal (threat + challenge) minus secondary appraisal (self-concept of ability + control expectancy). Higher values mean more stress.
- The other repeated scales (VAS, AUQ) measure alcohol craving, not stress. STAI and PANAS were collected only at the screening session.

### 1.1 Group means

| Arm | PASA before | PASA after | ΔPASA | Δcortisol, peak − T1 (nmol/L) | ΔSBP at VSA1 (mmHg) | ΔHR (bpm) |
|---|---:|---:|---:|---:|---:|---:|
| TSST | −2.06 | −1.16 | **+0.90** | **+6.9** (T4 − T1) | **+14.1** | +18.3 |
| TEEB | −1.85 | −1.91 | −0.02 | −2.3 | +9.2 | **+31.4** |
| REST | −2.06 | −2.01 | +0.05 | −2.3 | +6.1 | +12.3 |

ANCOVA on PASA after the task, adjusted for PASA before the task:

| Contrast | Estimate [95% CI] | p |
|---|---|---|
| TSST − REST | +0.85 [+0.41, +1.29] | < .001 |
| TSST − TEEB | +0.89 [+0.45, +1.33] | < .001 |
| TEEB − REST | −0.04 | .86 |

PASA subscales, change in TSST vs REST:

| Subscale | Change in TSST | p (vs REST) |
|---|---|---|
| Threat | +0.61 | .023 |
| Challenge | +0.56 | .002 |
| Self-concept of ability | −0.51 | .009 |
| Control expectancy | — | .67 (n.s.) |

### 1.2 Convergence of the three response systems

- **Arm-level convergence.** Subjective stress, cortisol and blood pressure all rise in TSST only. TEEB raises heart rate and BP but neither subjective stress nor cortisol. This pattern is exactly what the design intends: TSST = psychosocial stress, TEEB = physical arousal.
- **Individual level, whole sample** (Spearman):
  - ΔPASA ~ Δcortisol: ρ = 0.25, p = .007
  - ΔPASA ~ AUCi: ρ = 0.27, p = .003
  - ΔPASA ~ ΔSBP: ρ = 0.19, p = .04
- **Individual level, within TSST only:** ρ ≈ 0.06–0.12, n.s. The weak within-condition coupling of subjective and endocrine stress responses is a well-known phenomenon (e.g. Campbell & Ehlert, 2012, *Psychoneuroendocrinology*; verify citation). It does not weaken the manipulation check, which rests on the group effects.

**Conclusion for the report.** The TSST induced psychosocial stress on all three levels measured: subjective appraisal, HPA axis and cardiovascular. The vocal null result therefore cannot be attributed to a failed manipulation.

---

## 2. Which Praat and eGeMAPS features overlap?

Both toolkits measure some of the same constructs, but **no pair is numerically identical**. They differ in pitch tracker, reference value, percentiles, units and segmentation.

### 2.1 Conceptual matches

| Construct | Praat (ours) | eGeMAPS | Main difference |
|---|---|---|---|
| Mean F0 | `f0_mean_st` | `F0semitoneFrom27.5Hz_amean` | Reference 100 Hz vs 27.5 Hz (constant +22.35 st offset); different pitch tracker |
| Median F0 | `f0_median_st` | `F0semitone…_percentile50` | Pitch tracker |
| Low / high F0 | `f0_p10_st`, `f0_p90_st` | `…percentile20`, `…percentile80` | Different percentiles |
| F0 range | `f0_range_st` (p10–p90) | `…pctlrange0-2` (p20–p80) | Different percentiles |
| F0 variability | `f0_sd_st` (SD) | `…stddevNorm` (coefficient of variation) | Different statistic |
| Jitter | `jitter_local` | `jitterLocal_amean` | Global vs frame-wise mean |
| Shimmer | `shimmer_local` (%) | `shimmerLocaldB_amean` (dB) | Unit |
| HNR | `hnr_mean_db` | `HNRdBACF_amean` | Algorithm |
| Level | `intensity_mean_db_rel` | `equivalentSoundLevel_dBp`, `loudness_amean` | dB vs psychoacoustic loudness |
| Rate | `speech_rate_syl_s` | `loudnessPeaksPerSec` | Syllable nuclei vs loudness peaks |
| Pauses / phonation | `pause_mean_s`, `phonation_time_s` | `MeanUnvoicedSegmentLength`, `MeanVoicedSegmentLengthSec` | Silence-based vs voicing-based segmentation |

### 2.2 Features unique to one toolkit

| Toolkit | Features |
|---|---|
| **Praat only** | CPPS, reading time (speech span), number of pauses, pause ratio, articulation rate |
| **eGeMAPS only** | Formants F1–F3 (frequency, bandwidth, amplitude), spectral slope, alpha ratio, Hammarberg index, H1–H2 and H1–A3, spectral flux, MFCC 1–4 |

### 2.3 Summary

About half of the 24 Praat features have an eGeMAPS counterpart. eGeMAPS adds mainly spectral and formant information, while Praat adds CPPS and timing measures. The two sets agree in the conclusions:

- Both detect sex (AUC 0.97) and recording-order effects.
- Neither detects stress.

So the stress null does not depend on the toolkit.

**Empirical check.** `src/a03_feature_overlap/` computes the correlation of each matched pair, both across recordings and for the within-person change VSA1 − VSA0. It outputs aggregates only; run it on AICS-Neuro and add the table here.

---

## 3. Why is the TSST vs REST AUC (0.36–0.42) below 0.5? Are the labels wrong?

### 3.1 The labels are correct

1. **Four sources agree.** Group labels were cross-checked between folder name, protocol header and SPSS `a03_type`, and all agree. The only conflicts involved the unused SPSS variable `Group`.
2. **The same labels separate the groups on every non-speech measure.** These use the identical classifier and cross-validation as the speech analysis:

   | Measure (TSST vs REST) | Cross-validated AUC |
   |---|---:|
   | Cortisol rise | **0.81** |
   | PASA change | 0.70 |
   | SBP change | 0.67 |
   | Heart-rate change (n = 44) | 0.61 |
   | Cortisol + PASA + SBP | **0.85** |

   If TSST and REST had been swapped, these AUCs would be ≈ 0.15–0.30.
3. **The pipeline itself works.** The same speech pipeline gives correct, highly significant results for sex (0.97), recording order (0.78–0.94) and speaker identity (96%).

### 3.2 Why a value below 0.5 is not "inverse prediction"

- **Chance is a distribution, not a point.** In cross-validation the classifier relearns the direction in every fold. When there is no signal, the out-of-fold AUC fluctuates around 0.5. We simulated pure-noise data with the exact design (36 vs 39 participants, 24 or 88 features, same classifier and CV):

  | Features | Mean AUC | 90% range | Share of noise datasets with AUC ≤ 0.36 |
  |---|---:|---|---:|
  | 24 | 0.49 | 0.35–0.63 | 8% |
  | 88 | 0.50 | 0.38–0.63 | 2% |

  So 0.36–0.42 lies inside the range expected when there is no information. It sits at the low end, but within it.
- **The permutation test says the same.** With shuffled labels, the 95th percentile of the null AUC is ≈ 0.63. The observed values have permutation p = 0.85–0.96, i.e. they fall well inside the null distribution.
- **The four speech feature sets are not four independent results.** They come from the same participants and the same fold splits, so one unlucky draw pulls all four down together.
- **The baseline control also falls below 0.5.** Classifying TSST vs REST from the baseline recording VSA0 (before any manipulation, so the true AUC must be 0.5) gives 0.35–0.51. This shows the same sub-0.5 fluctuation with no possible label problem.
- **Below-chance AUC needs a stable signal to be meaningful.** A truly reversed effect would mean TSST *lowers* vocal arousal consistently. A classifier would then learn that direction and reach AUC > 0.5, not < 0.5. A value below 0.5 under CV indicates that the direction learned in training does not hold in held-out data, i.e. no stable signal.

**One-sentence answer.** The labels are verified, because the same labels give AUC 0.81–0.85 from cortisol and subjective stress. Speech AUCs of 0.36–0.42 are within the chance range for n = 75 (pure noise gives 0.35–0.63) and are not significantly different from 0.5 (permutation p > .85).

---

## 4. How is AUC computed, and why AUC instead of precision?

### 4.1 Computation

1. Each held-out participant gets a continuous score from the classifier: the decision value of the logistic regression, computed in 5-fold participant-level CV.
2. The ROC curve plots sensitivity against 1 − specificity for **every** possible threshold on that score.
3. **AUC** is the area under this curve. Equivalently:

   > AUC = P(score of a random TSST participant > score of a random REST participant)

   This equals the Mann–Whitney U statistic divided by n_TSST × n_REST.
4. Interpretation: 0.5 = chance, 1.0 = perfect separation.
5. We repeat the 5-fold split 20 times and average the AUC, then compare it with 300 label permutations.

### 4.2 Why not precision

- **Precision needs a threshold.** It changes with the cut-off, and with near-constant scores (as in D1–D3) it is unstable or undefined. AUC evaluates the ranking over all thresholds.
- **Precision depends on prevalence.** A trivial classifier that calls everyone "TSST" has precision = 36/75 = 0.48 and recall = 1.0. The chance level of precision therefore changes with group sizes; for AUC it is always 0.5.
- **Precision describes only one class.** It ignores how many REST participants are correctly rejected. AUC uses both classes symmetrically, which fits a two-group experimental comparison.
- **AUC is the standard in this literature**, which makes the results comparable (e.g. Drimalla et al. report ROC-AUC).

If threshold-based metrics are wanted, report **balanced accuracy, sensitivity and specificity** at a fixed threshold alongside AUC. For the stress contrast these are at chance as well. The script can add them in one line.

---

## 5. Files

| File | Content |
|---|---|
| `figures/manipulation_check.png` | (A) PASA, (B) cortisol and (C) SBP by group over time; (D) TSST vs REST AUC from physiology and subjective stress vs from speech |
| `src/a03_feature_overlap/` | Script for the empirical Praat ↔ eGeMAPS correlation (aggregate output) |
