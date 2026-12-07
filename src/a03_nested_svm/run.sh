#!/usr/bin/env bash
# A03 Step 3: nested CV with kernel SVMs.
#   bash run.sh test     -> quick check (2 repeats, no permutations), foreground, ~5-10 min
#   bash run.sh start    -> full run in tmux session 'a03nested' (10 repeats, 200 permutations), ~1-2 h
#   bash run.sh status   -> last lines of the running job
# Overrides: A03_REPEATS, A03_NPERM, A03_PERM_REPEATS, A03_PERM_MODELS, A03_JOBS, SPSS=..., FORCE=1
set -euo pipefail

source "$(cd "$(dirname "$0")/.." && pwd)/config.sh"
export TMPDIR="$AUDIO_PROJECT/.cache/tmp"; mkdir -p "$TMPDIR" "$AUDIO_PROJECT/results"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg

HERE="$(cd "$(dirname "$0")" && pwd)"
FEATURES="$AUDIO_PROJECT/results/a03_features_v1/PRIVATE_features_long.csv"
W2V2="$AUDIO_PROJECT/results/a03_w2v2_emotion_v1"
STEP2="$AUDIO_PROJECT/results/a03_positive_controls_v1/positive_controls_summary_PUBLIC.json"
OUT="${OUT:-$AUDIO_PROJECT/results/a03_nested_svm_v1}"
SPSS="${SPSS:-$AUDIO_PROJECT/data/private_a03_metadata/Gesamt_A03_aktuell_1 - Kopie (1).zip}"
if [[ ! -f "$SPSS" ]]; then
  SPSS="$(find "$AUDIO_PROJECT/data" -maxdepth 3 -type f \( -iname 'Gesamt_A03*.zip' -o -iname 'Gesamt_A03*.sav' \) 2>/dev/null | sort | head -n1 || true)"
fi
[[ -f "$FEATURES" ]] || { echo "missing $FEATURES (run Step 1a first)"; exit 1; }
[[ -n "$SPSS" && -f "$SPSS" ]] || { echo "SPSS file not found; set SPSS=..."; exit 1; }
python -c "import sklearn, joblib, pyreadstat, matplotlib" 2>/dev/null || {
  echo "installing missing packages into audio_ml ..."; pip install --upgrade-strategy only-if-needed scikit-learn joblib pyreadstat matplotlib; }

ARGS=(--features "$FEATURES" --spss "$SPSS" --step2-summary "$STEP2")
[[ -f "$W2V2/PRIVATE_w2v2_long.csv" ]] && ARGS+=(--w2v2-dir "$W2V2") || echo "[warn] wav2vec2 outputs not found: handcrafted features only"

case "${1:-help}" in
  test)
    A03_REPEATS=2 A03_NPERM=0 python "$HERE/a03_nested_svm.py" "${ARGS[@]}" --out "$OUT/_test" 2>&1 | grep -v "^\[Parallel"
    echo "test output: $OUT/_test  (results are rough: 2 repeats, no permutations). Full run: bash run.sh start";;
  start)
    if [[ -e "$OUT/nested_cv_summary_PUBLIC.json" && "${FORCE:-0}" != "1" ]]; then echo "$OUT already has results; FORCE=1 to overwrite"; exit 1; fi
    mkdir -p "$OUT"
    printf -v Q '%q ' python "$HERE/a03_nested_svm.py" "${ARGS[@]}" --out "$OUT"
    tmux kill-session -t a03nested 2>/dev/null || true
    tmux new-session -d -s a03nested "source '$VENV/bin/activate'; export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg TMPDIR='$TMPDIR'; \
      $Q 2>&1 | tee '$OUT/run.log'; echo FINISHED; sleep 86400"
    echo "started in tmux session 'a03nested' (bash run.sh status). When finished, send back:"
    for f in nested_cv_report_PUBLIC.md nested_cv_results_PUBLIC.csv nested_cv_auc_PUBLIC.png; do echo "  $OUT/$f"; done;;
  status)
    tmux capture-pane -pt a03nested -S -15 2>/dev/null | grep -v "^$" | tail -n 8 || tail -n 8 "$OUT/run.log";;
  *) echo "usage: bash run.sh test | start | status";;
esac
