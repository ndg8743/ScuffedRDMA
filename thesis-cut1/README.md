# Thesis

The M.S. thesis "Adaptive RDMA Middleware for Disaggregated LLM Inference over Commodity Ethernet"
(Nathan Gopee, SUNY New Paltz, December 2026).

| File | What it is |
|---|---|
| `thesis-cut1.pdf` | The thesis as a tagged PDF |
| `thesis.tex`, `thesis-macros.tex` | The main file and the macros |
| `chapters/` | The chapters, the front matter, and the appendix |
| `figures/` | The figures and tables |
| `refs.bib`, `refs-added.bib` | The bibliography |

## Build

    latexmk -lualatex thesis.tex

The text is set in Times New Roman where that font is installed and otherwise in TeX Gyre Termes.
