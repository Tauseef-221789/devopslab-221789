# Paper: Flight Delay Classification Without Post-Departure Information

IEEEtran journal manuscript (target journal: IEEE Access). The PDF is `Journal_Manuscript.pdf`.

## Requirements

- A TeX Live installation with `latexmk`, BibTeX and these packages: `IEEEtran`, `tikz`, `booktabs`, `flushend`,
  `stfloats`, `microtype`, plus the packages loaded in `main.tex` (`cite`, `amsmath`, `amssymb`, `graphicx`, `array`,
  `tabularx`, `multirow`, `xcolor`, `url`, `hyperref`).
- Python 3. `make_tables.py` uses only the standard library; `make_figures.py` needs pandas, numpy and matplotlib.
  Both read `../reports/*.json` (see the repository `README.md`, section 3, for the versions used in the study).

## Build

Run the two generators from the repository root, then build the PDF:

```bash
python paper/make_tables.py
python paper/make_figures.py
cd paper && latexmk -pdf main.tex && cp main.pdf Journal_Manuscript.pdf
```

`.latexmkrc` selects PDF output and runs BibTeX through `latexmk`. The generated `tables/` and `figures/` are
derived from the JSON result files in `reports/`; do not edit them by hand. The result files themselves come from
the experiments in `research/` (repository `README.md`, section 3).

## File layout

| Path | Contents |
| --- | --- |
| `main.tex` | Document class, packages, title and author block, bibliography; inputs the sections |
| `sections/` | One `.tex` file per section: abstract, introduction, related work, dataset, methodology, results, discussion, limitations and DevOps (`07b_devops.tex` is input from `07_limitations_devops.tex`), conclusion, appendix, biography (`10_bio.tex` is still a placeholder) |
| `tables/` | Generated LaTeX tables (`tab_*.tex`), written by `make_tables.py` |
| `figures/` | Generated PDF figures (`fig_*.pdf`), written by `make_figures.py` |
| `references.bib` | Bibliography |
| `make_tables.py` | Reads `../reports/*.json`, writes `tables/` |
| `make_figures.py` | Reads `../reports/*.json`, writes `figures/` |
| `.latexmkrc` | `latexmk` settings |
| `main.pdf`, `Journal_Manuscript.pdf` | Build output and the submitted copy |

LaTeX auxiliary files (`*.aux`, `*.log`, `*.out`, `*.blg`, `*.fls`, `*.fdb_latexmk`) are git-ignored.

## Word counts

Word counts quoted for the manuscript were measured with:

```bash
cd paper && texcount -merge -sub=section main.tex
```
