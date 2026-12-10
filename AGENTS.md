# Notes for AI agents

These notes hold for people too; they are collected here so that AI coding agents find them.
`CLAUDE.md` is a symbolic link to this file.

## Line breaks

Write LaTeX and Markdown in this repository one sentence per line; the pre-commit hooks fix most of it (`snapper` for `.tex`, `sentence-lines` for Markdown).
In PR bodies and comments, write one line per paragraph.
In a `.tex` file, put a `%` comment on a line of its own: `snapper` does not split a paragraph whose line ends in a comment.
Title, authors and keywords sit between `% snapper:off` and `% snapper:on`, so that `snapper` keeps their lines as written.

## Before committing

Run `pre-commit run --all-files` (configured in `.pre-commit-config.yaml`), and `make count` after changing the text of an abstract.
