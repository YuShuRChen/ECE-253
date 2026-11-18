#!/bin/sh
# Rebuild the project-update deck end to end from the repo root:
#   sh reports/project-update/build_deck.sh
# Order: sketches -> result charts -> derived tables -> spec review -> render -> notes -> PDF.
set -e
R=reports/project-update
uv run --with matplotlib --with numpy python $R/figures/make_figures.py
uv run --with matplotlib python $R/figures/make_charts.py
uv run --with pyyaml python $R/make_tables.py
uv run --frozen --extra detector python $R/make_comparisons.py >/dev/null
python3 ~/.claude/skills/_shared/deck/review.py $R/deck_spec.md --root .
uv run --with python-pptx --with pillow python $R/render_deck.py
uv run --with python-pptx python $R/add_notes.py
soffice --headless --convert-to pdf --outdir $R $R/ece253-project-update.pptx >/dev/null
echo "built $R/ece253-project-update.pptx and .pdf"
