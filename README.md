# OHBM 2027 abstract

Drafts of our two OHBM 2027 poster abstracts about the
[open neurodata semantic search benchmark](https://github.com/open-neurodata-search/open-neurodata-semantic-search-bench).

- **Meeting:** Toronto, June 26–30, 2027
- **Deadline:** Monday, December 14, 2026, 11:59 p.m. EST (no exceptions)
- **Guidelines:** [OHBM 2027 Abstract Submission Guidelines](https://www.humanbrainmapping.org/files/2027-Toronto/OHBM_2027_Abstract_Submission_Guidelines_FINAL_docx_(2).pdf)
- **Submission form:** [Oxford Abstracts](https://app.oxfordabstracts.com/stages/83059/submitter) ($45 fee)

## Limits

| Field | Limit |
|---|---|
| Title | 150 characters, plain text (no all caps, special characters, sub/superscript, bold, italics) |
| Introduction + Methods + Results + Conclusion + figure captions | 650 words combined |
| Figures | optional, at most 2, each with a caption; JPEG/PNG/GIF/WEBP, ≤ 2 MB, ≤ 1000 px per side |
| References | at most 5, AMA style, numbered in citation order, superscript numbers in the text |
| Authors | up to 40, up to 4 affiliations each, one presenting author |
| Keywords | up to 10 |

References, acknowledgements and author information do not count toward the
650 words. The form also asks for a primary and a secondary category, ethics
answers, and the first author's financial disclosure. Describe completed work
only.

## Build

- `main.tex`: the paper-reuse benchmark
- `survey.tex`: the survey of semantic search engines for open neuroimaging data

```sh
make pdf     # build main.pdf and survey.pdf
make count   # check the 650-word and 150-character limits of both
```

The submission itself is plain text pasted into the form; each `.tex` file is a
working draft that makes the limits easy to check. Figure files go in `figures/`.
