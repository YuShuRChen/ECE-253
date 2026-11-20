TEXBIN ?= $(if $(wildcard /Library/TeX/texbin/pdflatex),/Library/TeX/texbin,/usr/bin)
BUILD := ../../tmp/pdfs
PDF := ../../output/pdf/project-proposal.pdf
TEXINPUTS := .:../../templates/icassp2027:
export TEXINPUTS
export BSTINPUTS := $(abspath ../../templates/icassp2027):

.PHONY: all
all: $(PDF)

$(PDF): proposal.tex references.bib figures/case_glare.png figures/case_blur.png figures/case_background.png ../../templates/icassp2027/spconf.sty ../../templates/icassp2027/IEEEbib.bst
	mkdir -p $(BUILD) $(dir $(PDF))
	$(TEXBIN)/pdflatex -interaction=nonstopmode -halt-on-error -output-directory=$(BUILD) -jobname=project-proposal proposal.tex
	cd $(BUILD) && BIBINPUTS="$(CURDIR):" $(TEXBIN)/bibtex project-proposal
	$(TEXBIN)/pdflatex -interaction=nonstopmode -halt-on-error -output-directory=$(BUILD) -jobname=project-proposal proposal.tex
	$(TEXBIN)/pdflatex -interaction=nonstopmode -halt-on-error -output-directory=$(BUILD) -jobname=project-proposal proposal.tex
	cp $(BUILD)/project-proposal.pdf $(PDF)
