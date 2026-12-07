#!/usr/bin/env bash
# A03: individual cortisol trajectories at the real sampling times (~10 s).
set -euo pipefail
source "$(cd "$(dirname "$0")/.." && pwd)/config.sh"
export MPLBACKEND=Agg
HERE="$(cd "$(dirname "$0")" && pwd)"
SAMPLES="$AUDIO_PROJECT/results/a03_protocol_audit_v2/PRIVATE_cortisol_samples.csv"
SPSS="${SPSS:-$AUDIO_PROJECT/data/private_a03_metadata/Gesamt_A03_aktuell_1 - Kopie (1).zip}"
if [[ ! -f "$SPSS" ]]; then
  SPSS="$(find "$AUDIO_PROJECT/data" -maxdepth 3 -type f \( -iname 'Gesamt_A03*.zip' -o -iname 'Gesamt_A03*.sav' \) 2>/dev/null | sort | head -n1 || true)"
fi
[[ -f "$SAMPLES" ]] || { echo "missing $SAMPLES (run the Step 0 audit first)"; exit 1; }
[[ -n "$SPSS" && -f "$SPSS" ]] || { echo "SPSS file not found; set SPSS=..."; exit 1; }
OUT="$AUDIO_PROJECT/results/a03_cortisol_individual_v1"
python "$HERE/a03_cortisol_individual.py" --spss "$SPSS" --samples "$SAMPLES" --out "$OUT"
echo; echo "Send back: $OUT/cortisol_individual.png and $OUT/cortisol_individual_summary.md"
