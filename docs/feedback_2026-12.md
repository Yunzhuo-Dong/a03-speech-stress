# A03 — Responses to supervisor feedback, round 2 (2026-12-07)

Four requests:

1. Show individual cortisol responses and when cortisol was sampled.
2. Use nested cross-validation.
3. Try kernel SVMs.
4. Explain why the input is the change score rather than letting the model learn from the raw recordings.

Requests 1–3 are answered with new analyses (`src/a03_cortisol_individual/`, `src/a03_nested_svm/`). Request 4 is answered from existing results; a direct test is proposed at the end. Full numbers are in [final_report.md](final_report.md) (sections 3.1 and 5.1).

---

## 1. Individual cortisol responses

**Sampling times** (each participant's own protocol time stamp, minutes from task onset; group medians):

| Arm | T1 | T2 | T3 | T4 | T5 | T6 |
|---|---:|---:|---:|---:|---:|---:|
| TSST | −9 | +4 | +17 | **+42** | +67 | +162 |
| TEEB | −8 | +3 | +14 | +38 | +63 | +159 |
| REST | −8 | +3 | +17 | +39 | +66 | +160 |

**Individual response** (peak rise = max(T2–T4) − T1):

| Arm | Responders (≥ 1.5 nmol/L) | Peak rise, median [IQR] (nmol/L) | Peak sample of responders (T2 / T3 / T4) |
|---|---|---|---|
| TSST | 31/40 (78%) | +7.3 [+2.6, +11.4] | 1 / 5 / 25 |
| TEEB | 11/41 (27%) | +0.1 [−1.7, +1.5] | 1 / 6 / 4 |
| REST | 11/40 (28%) | −0.4 [−2.1, +2.3] | 2 / 4 / 5 |

- **TSST.** Most participants rise, peak at T4 (~+40 min) and recover.
- **TEEB and REST.** Most participants decline along the circadian slope; their few "responders" show small rises consistent with measurement noise.
- **Subjective stress agrees** (PASA, round 1): TSST − REST +0.85 [+0.41, +1.29], p < .001; ΔPASA correlates with the cortisol rise, ρ = 0.25, p = .007.
- **Data quality.** Three protocol time stamps were mistyped (negative times for late samples). They are plotted at the group median time; the cortisol values are unaffected.
- **Not published here.** The individual-trajectory figure shows participant-level data and stays on the research disk.

### Why VSA1 and not VSA2 (the cortisol peak)?

- **Mechanism.** Acute vocal stress effects are attributed to fast autonomic changes (laryngeal muscle tension, breathing, heart rate). Cortisol is slow and acts mainly through gene expression.
- **Data.** The SBP difference TSST − REST is 7.8 mmHg at VSA1 but only ~2 mmHg at VSA2: arousal has largely recovered by the cortisol peak.
- **Design.** An alcohol-cue task (BarLab) sits between VSA1 and VSA2.
- **Pre-specified.** VSA1 was chosen before any speech result was seen (decision D13).
- **VSA2 was tested anyway and is null.**
  - Group × time mixed model, TSST − REST change to VSA2: F0 −0.09 st (p = .53), F0 range 0.00 (p = .999), CPPS −0.03 (p = .74).
  - Within persons, F0 does not track cortisol across all five recordings (p = .20); this includes VSA2 paired with T4.

---

## 2 and 3. Nested cross-validation with kernel SVMs

**Why Step 2 did not need nesting.** Its logistic regression had a fixed C = 0.1; nothing was tuned, so plain cross-validation was already unbiased. Nesting is required once hyperparameters or the model family are chosen from the data, as here.

**Design** (`src/a03_nested_svm/`):

| Model | Inner-loop grid |
|---|---|
| L2 logistic regression | C ∈ {0.001, 0.01, 0.1, 1, 10} |
| SVM, linear kernel | C ∈ {0.001, 0.01, 0.1, 1, 10} |
| SVM, RBF kernel, K = exp(−γ‖x − x′‖²) | C ∈ {0.1, 1, 10, 100} × γ ∈ {0.1, 1, 10}/p |
| SVM, polynomial kernel (degree 2), K = (γ x·x′ + 1)² | C ∈ {0.01, 0.1, 1, 10}, γ = 1/p |
| **auto** | the inner loop chooses the family *and* its hyperparameters |

- Every model: standardization fitted on training data only, then the classifier; `class_weight='balanced'`.
- γ is scaled by 1/p (p = number of features): after standardization the mean squared distance between two samples is about 2p, so one γ grid serves 3 to 1024 features.
- Outer 5 folds estimate performance only. Inner 5 folds, inside each outer training part, select by ROC-AUC. All splits by participant; 10 repeats with new splits.
- Significance: 200 label permutations, each re-running the whole nested procedure (auto and RBF-SVM).

![Nested CV AUC by task, feature set and model](figures/nested_cv_auc.png)

**Results** (auto pipeline, nested AUC, permutation p):

| Task | Praat | eGeMAPS | w2v2 scores | w2v2 embedding |
|---|---|---|---|---|
| **Stress: TSST vs REST (Δ)** | **0.51** (.45) | **0.52** (.44) | **0.49** (.61) | **0.46** (.69) |
| Sanity: TSST vs REST at baseline | 0.41 (.90) | 0.51 (.46) | 0.42 (.85) | 0.48 (.61) |
| Sex | 0.97 (.005) | 0.98 (.005) | 0.76 (.005) | 0.98 (.005) |
| Practice: VSA0 vs VSA1, REST only | 0.76 (.01) | 0.66 (.09) | 0.80 (.005) | 0.92 (.005) |
| Late session: VSA0 vs VSA4 | 0.92 (.005) | 0.78 (.005) | 0.78 (.005) | 0.93 (.005) |

1. **Kernels do not find a stress signal.** TSST vs REST ranges 0.35–0.56 over all 5 models × 4 feature sets; RBF-SVM alone 0.47–0.52, permutation p ≥ .40.
2. **The same models detect real effects.** Sex, practice, late session and recording format stay clearly above chance.
3. **Stress adds nothing beyond practice.** Detecting VSA0 vs VSA1 within each arm (Praat) works equally well in REST (0.76), TEEB (0.79) and TSST (0.81).
4. **Nesting matters.** Without it (reporting the best grid score), TSST vs REST would read 0.52–0.62, and the baseline task, whose true AUC is 0.5, would read 0.53–0.62.

A bug was found and fixed in this step: with the scikit-learn version on AICS-Neuro, the four paired "recording order" tasks reused the same fold split in all repeats. A participant-level splitter now shuffles independently of the library version. Those tasks were re-run; conclusions did not change.

---

## 4. Why the change score (VSA1 − VSA0) as input?

1. **The voice mainly encodes who is speaking.** From the same features, speaker re-identification among 111 people is 96% (w2v2 embedding) and sex AUC is 0.97. Between-person differences are far larger than any stress effect.
2. **The change score uses the design.** VSA0 is recorded before and VSA1 after the task, so the stress information can only be in their difference. Each person serves as their own control: the logic of a paired t-test or ANCOVA, and of speaker normalization in paralinguistics.
3. **A model given both recordings could learn the subtraction itself.** With [VSA0, VSA1] concatenated, a linear model reproduces the change score when its two weight vectors are opposite (w₁ = −w₀). Concatenation therefore contains the change-score model, at twice the parameters, and on 75 participants it can only match or do worse.
4. **"Let the black box learn" has been tried.**
   - D3: end-to-end networks on frame-level features of all five recordings; test AUC 0.40–0.58.
   - D5: nested CV over raw single-recording, mean and concatenated features with SVM, random forest and XGBoost; test AUC 0.44.

**Proposed direct test.** Run the nested pipeline with two more inputs, VSA1 alone and [VSA0, VSA1] concatenated, beside the change score. Expected: both at chance.
