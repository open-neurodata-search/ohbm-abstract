# Two abstracts: main.tex (benchmark) and survey.tex (survey of the engines).
# Word limit per abstract: Introduction + Methods + Results + Conclusion + figure captions <= 650.
# Section headings are not counted (each section is its own form field).
LIMIT := 650
TITLE_LIMIT := 150
ABSTRACTS := main.tex survey.tex

.PHONY: all pdf count engines

all: engines pdf count

pdf:
	for f in $(ABSTRACTS); do latexmk -pdf -interaction=nonstopmode -halt-on-error $$f || exit 1; done

count:
	@ok=0; for f in $(ABSTRACTS); do \
	  words=$$(texcount -1 -sum=1,0,1 -q $$f 2>/dev/null | grep -o '^[0-9]*'); \
	  title=$$(sed -n 's/^\\newcommand{\\abstracttitle}{\(.*\)}$$/\1/p' $$f); \
	  tlen=$$(printf '%s' "$$title" | wc -m); \
	  echo "$$f: words (sections + captions) $$words / $(LIMIT), title characters $$tlen / $(TITLE_LIMIT)"; \
	  test $$words -le $(LIMIT) && test $$tlen -le $(TITLE_LIMIT) || ok=1; \
	done; exit $$ok

# Fig. 1 of the survey: the engines table, as a 1000 px wide PNG for the form.
engines: figures/fig2-engines.png

figures/fig2-engines.png: figures/table1.tex
	cd figures && latexmk -pdf -interaction=nonstopmode -halt-on-error table1.tex
	pdftoppm -png -singlefile -scale-to-x 1000 -scale-to-y -1 figures/table1.pdf figures/fig2-engines
