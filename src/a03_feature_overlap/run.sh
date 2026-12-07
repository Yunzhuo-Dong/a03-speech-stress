#!/usr/bin/env bash
# Praat vs eGeMAPS overlap check (aggregate output only; ~10 s)
set -euo pipefail
source "$(cd "$(dirname "$0")/.." && pwd)/config.sh"
HERE="$(cd "$(dirname "$0")" && pwd)"
python "$HERE/feature_overlap.py" "$AUDIO_PROJECT/results/a03_features_v1/PRIVATE_features_long.csv" "$AUDIO_PROJECT/results/a03_feature_overlap_v1"
echo; echo "Send back: $AUDIO_PROJECT/results/a03_feature_overlap_v1/praat_egemaps_overlap_PUBLIC.md"
