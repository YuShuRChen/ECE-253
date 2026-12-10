TEXBIN ?= /Library/TeX/texbin
BUILD := ../../tmp/pdfs/final-report
PDF := ../../output/pdf/final-project-report.pdf
export TEXINPUTS := .:
export BSTINPUTS := $(CURDIR):

.PHONY: all clean
all: $(PDF)

$(PDF): final-report.tex references.bib spconf.sty IEEEbib.bst $(wildcard tables/*.tex) $(wildcard figures/*)
	mkdir -p $(BUILD) $(dir $(PDF))
	$(TEXBIN)/pdflatex -interaction=nonstopmode -halt-on-error -output-directory=$(BUILD) -jobname=final-project-report final-report.tex > $(BUILD)/pass1.txt
	cd $(BUILD) && BIBINPUTS="$(CURDIR):" $(TEXBIN)/bibtex final-project-report > bibtex.txt
	$(TEXBIN)/pdflatex -interaction=nonstopmode -halt-on-error -output-directory=$(BUILD) -jobname=final-project-report final-report.tex > $(BUILD)/pass2.txt
	$(TEXBIN)/pdflatex -interaction=nonstopmode -halt-on-error -output-directory=$(BUILD) -jobname=final-project-report final-report.tex > $(BUILD)/pass3.txt
	cp $(BUILD)/final-project-report.pdf $(PDF)

clean:
	rm -f $(BUILD)/final-project-report.aux $(BUILD)/final-project-report.bbl $(BUILD)/final-project-report.blg $(BUILD)/final-project-report.log $(BUILD)/final-project-report.out
