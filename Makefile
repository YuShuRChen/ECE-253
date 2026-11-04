PYTHON ?= python3

.PHONY: proposal check data-check hf-prepare

proposal:
	$(MAKE) -C proposal

check:
	$(PYTHON) scripts/check_repository.py

data-check:
	$(PYTHON) scripts/prepare_hf_dataset.py --verify-only

hf-prepare:
	$(PYTHON) scripts/prepare_hf_dataset.py
