#!/bin/sh
# Rebuild the project-update deck end to end from the repo root:
#   sh reports/project-update/build_deck.sh
set -e
R=reports/project-update
uv run --with matplotlib --with numpy python $R/figures/make_figures.py
python3 ~/.claude/skills/_shared/deck/review.py $R/deck_spec.md --root .
uv run --with python-pptx python ~/.claude/skills/_shared/deck/build.py $R/deck_spec.md \
  --manifest $R/evidence_manifest.json --root . --out $R/ece253-project-update.pptx
uv run --with python-pptx python $R/style_deck.py
uv run --with python-pptx python $R/add_notes.py
soffice --headless --convert-to pdf --outdir $R $R/ece253-project-update.pptx >/dev/null
echo "built $R/ece253-project-update.pptx and .pdf"
