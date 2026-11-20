UV ?= uv

.PHONY: bootstrap doctor proposal check test data-check data-restore data-inventory hf-prepare frames annotations workspace-check model-prepare html-index

bootstrap:
	$(UV) sync --frozen --extra detector

doctor:
	$(UV) run --frozen --extra detector ece253 doctor

proposal:
	$(MAKE) -C reports/proposal

check:
	$(UV) run --frozen --extra detector python scripts/check_repository.py

test:
	$(UV) run --frozen --extra detector python -m pytest -q

data-check:
	$(UV) run --frozen --extra detector ece253 data-check

data-restore:
	$(UV) run --frozen --extra detector ece253 data-restore

data-inventory:
	$(UV) run --frozen --extra detector ece253 data-inventory

hf-prepare:
	$(UV) run --frozen --extra detector ece253 hf-prepare

frames:
	$(UV) run --frozen --extra detector ece253 frames

annotations:
	$(UV) run --frozen --extra detector ece253 annotation-template

workspace-check:
	$(UV) run --frozen --extra detector ece253 workspace-check

model-prepare:
	$(UV) run --frozen --extra detector ece253 model-prepare

html-index:
	$(UV) run --frozen python scripts/build_html_index.py
