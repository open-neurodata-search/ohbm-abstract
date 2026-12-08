# Word limit: Introduction + Methods + Results + Conclusion + figure captions <= 650.
# Section headings are not counted (each section is its own form field).
LIMIT := 650
TITLE_LIMIT := 150

.PHONY: all pdf count

all: pdf count

pdf:
	latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex

count:
	@words=$$(texcount -1 -sum=1,0,1 -q main.tex 2>/dev/null | grep -o '^[0-9]*'); \
	title=$$(sed -n 's/^\\newcommand{\\abstracttitle}{\(.*\)}$$/\1/p' main.tex); \
	tlen=$$(printf '%s' "$$title" | wc -m); \
	echo "words (sections + captions): $$words / $(LIMIT)"; \
	echo "title characters: $$tlen / $(TITLE_LIMIT)"; \
	test $$words -le $(LIMIT) && test $$tlen -le $(TITLE_LIMIT)
