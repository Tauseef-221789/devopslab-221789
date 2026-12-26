# Paper: Flight Delay Classification Without Post-Departure Information (version 2.0)

IEEEtran journal manuscript (target journal: IEEE Access). The PDF is `Journal_Manuscript.pdf`.

## Versions

- **2.0** (December 2026): revised to the course's Research Paper Guidelines; 12-page limit, new structure, supplement.
- **1**: the first complete paper, kept in `archive/v1/`.

## Requirements

- A TeX Live installation with `latexmk`, BibTeX and these packages: `IEEEtran`, `tikz`, `booktabs`, `flushend`,
  `stfloats`, `microtype`, plus `algorithms`, `algorithmicx` and the packages loaded in `main.tex` (`cite`, `amsmath`, `amssymb`, `graphicx`, `array`,
  `tabularx`, `multirow`, `xcolor`, `url`, `hyperref`).
- Python 3. `make_tables.py` uses only the standard library; `make_figures.py` needs pandas, numpy and matplotlib.
  Both read `../reports/*.json` (see the repository `README.md`, section 3, for the versions used in the study).

## Build

Run the two generators from the repository root, then build the PDF:

```bash
python paper/make_tables.py
python paper/make_figures.py
cd paper && latexmk -pdf main.tex && cp main.pdf Journal_Manuscript.pdf && cp main.pdf Journal_Manuscript_v2.pdf
cd supplement && latexmk -pdf supplement.tex
```

`.latexmkrc` selects PDF output and runs BibTeX through `latexmk`. The generated `tables/` and `figures/` are
derived from the JSON result files in `reports/`; do not edit them by hand. The result files themselves come from
the experiments in `research/` (repository `README.md`, section 3).

## File layout

| Path | Contents |
| --- | --- |
| `main.tex` | Document class, packages, title and author block, bibliography; inputs the sections |
| `sections/` | One `.tex` file per part: abstract, introduction, related work, methodology, results, discussion, conclusion, back matter (data availability, acknowledgment), glossary and appendix, biography |
| `tables/` | Generated LaTeX tables (`tab_*.tex`), written by `make_tables.py` |
| `figures/` | Generated PDF charts (`fig_*.pdf`), written by `make_figures.py`; the three diagrams are TikZ code in `sections/` |
| `supplement/` | `supplement.tex` and `supplement.pdf` (version 2.0): details that do not fit into the 12-page paper |
| `references.bib` | Bibliography |
| `make_tables.py`, `make_figures.py` | Read `../reports/*.json` and `*.jsonl`, write `tables/` and `figures/` |
| `.latexmkrc` | `latexmk` settings |
| `Journal_Manuscript.pdf` | Current paper (version 2.0) |
| `Journal_Manuscript_v2.pdf` | The same PDF under its version number |
| `archive/v1/` | Version 1: PDF, LaTeX source, tables, figures and generators, unchanged |

LaTeX auxiliary files (`*.aux`, `*.log`, `*.out`, `*.blg`, `*.fls`, `*.fdb_latexmk`) are git-ignored.

## Word counts

Word counts quoted for the manuscript were measured with:

```bash
cd paper && texcount -merge -sub=section main.tex
```
