# voting-unmixing-ph

Spectral-unmixing analysis of Philippine election results: voting archetypes
(endmembers) and their per-precinct abundances, with maps and plots at
national / region / province / municipality / clustered-precinct level.

Dashboard: https://harjonillo.github.io/voting-unmixing-ph/

## Layout

```
configs/config.ini      paths + preprocessing/unmixing parameters
data/                   mostly gitignored — provenance in data/README.md, with
                        data/README_2016_data_recovery.md (2016 source search) and
                        data/README_coalitions.md (alliance dataset)
src/
  config.py             config + path helpers
  data/                 loading.py (CSV/MATLAB/processed IO), preprocessing.py
  unmixing/             VCA, N-FINDR, MVSA, NMF, SUNSAL, HySime, noise, matching, tools
  aggregation.py        precinct -> region/province/municipality aggregation
  geo.py                shapefile loading + COMELEC<->shapefile name matching
  figures/              archetype/abundance plots + choropleth helpers
scripts/
  run_pipeline.py       CSV -> HySime -> MVSA -> SUNSAL -> data/processed/
                        (--method nmf / vca: NMF / VCA endmembers ->
                        data/processed/<year>/{nmf,vca}/)
  run_sweep.py          multi-trial sweep over p = p_min..p_max (error bars,
                        stability, lineage) -> data/processed/sweep/p{p}/
                        (--method nmf / vca as above)
  run_nndsvd.py         deterministic NNDSVD-init NMF run per p, aligned to the
                        NMF sweep (overlaid on the NMF loadings bars)
  fetch_boundaries.py   downloads municipal boundaries (GADM, optional)
  build_static.py       bakes data/processed -> site/data JSON + GeoJSON
  build_site.py         renders the static FastHTML site shell (site/index.html)
  build_coalitions.py   builds data/elections/coalitions_2013-2025.csv
notebooks/              demo notebooks (how to make each kind of plot)
web/                    static-site front end: app.js + styles.css (Plotly.js)
```

## Setup

Creating the env for the first time:
```
conda create -n voting_unmixing_ph_env -c conda-forge python=3.13 numpy scipy pandas matplotlib seaborn geopandas jupyter ipykernel openpyxl pyarrow scikit-learn
conda activate voting_unmixing_ph_env
python -m ipykernel install --user --name=voting_unmixing_ph_env
```

Populate `data/` (see `data/README.md`), then from the repo root:

```bash
python scripts/fetch_boundaries.py   # optional: municipal-level maps
python scripts/run_pipeline.py       # writes data/processed/
python scripts/run_sweep.py          # ~5 min: powers the Model-comparison tab
```

Each of `run_pipeline.py`, `run_sweep.py`, `bake_distinctness.py` and
`bake_order_sensitivity.py` takes `--method nmf` to use NMF endmembers
(notebook 10; non-negative loadings) or `--method vca` to use VCA endmembers
(the picked precincts themselves; no parameters) instead of MVSA — abundances
are SUNSAL whichever the method. The site's sidebar switches between the three.
`run_nndsvd.py --config ...` (after the NMF sweep) adds the deterministic
NNDSVD-initialized NMF result, drawn as dotted-line dots over the random-init
trials' loadings bars.

Then build the static site (see **Web deployment** below) to explore the results.

## Web deployment

Because the explorer does no on-demand computation — the heavy unmixing is
precomputed by `run_pipeline.py`/`run_sweep.py`, and only aggregation, matching
and drawing remain — it is served as a **fully static** site.

`scripts/build_static.py` pre-computes every selection (year × level ×
weighting, endmember loadings, and the per-p sweep detail) into JSON +
simplified GeoJSON under `site/data/`; `scripts/build_site.py` renders the page
shell (`site/index.html`) with [FastHTML](https://fastht.ml); styling is plain CSS (`web/styles.css`).
The browser loads only the files for the current view and draws them with
Plotly.js — **no server and no Pyodide**, so a first visit pulls ~½ MB.
`.github/workflows/deploy-static.yml` builds and publishes `site/` to GitHub
Pages on every push to `main` (set **Settings → Pages → Source = "GitHub
Actions"** once). Published at `harjonillo.github.io/voting-unmixing-ph/`.

Build and test locally (needs the conda env below plus `python-fasthtml`):

```bash
pip install python-fasthtml                       # once, into the env
python scripts/build_static.py --out site/data --verify   # bake JSON + GeoJSON (--verify checks parity with a fresh in-process aggregation)
python scripts/build_site.py   --out site                 # render the FastHTML shell
cd site && python -m http.server 8000             # open http://localhost:8000 (needs internet for the Plotly CDN and Google Fonts)
```

Rebuild `site/data` whenever the pipeline/sweep outputs change; rebuild the
shell whenever `web/app.js`, `web/styles.css`, or `scripts/build_site.py`
change. `site/` is generated (gitignored) and rebuilt in CI from the committed
`data/processed/` + `data/shapefiles/` trees.

> An earlier Streamlit app (`app/`) served the same explorer dynamically; it was
> archived (removed from the working tree — recoverable from git history) once the
> static site reached parity.

## Notebooks

Every notebook runs on all five elections (2013, 2016, 2019, 2022, 2025), each
from its own `configs/config_{year}.ini`. None of them reads `configs/config.ini`
any more (a 2025-only config with the old thresholds).

| notebook | shows |
|---|---|
| `01_data_overview` | sources, coverage against the canvass, overseas/absentee returns, the two filters, summary table |
| `02_unmixing_pipeline` | noise estimation, HySime, MVSA, SUNSAL and reconstruction diagnostics per year; checks that it reproduces the saved pipeline runs |
| `03_archetype_plots` | candidate loadings, party/alliance mixing, abundance distributions (site figures); loading spectra, reconstruction, noise floor |
| `04_maps` | abundance, dominant-archetype, SD and turnout maps (site figures); region/province/municipality joins |
| `05_model_comparison` | archetype lineage and RMSE vs p (site figures); stability vs p, loadings ± SD over trials |
| `06_candidate_sensitivity` | how the fit shifts when each top candidate's row is dropped and the pipeline re-run; walk-through for one year, summary for all |
| `07_cross_year_sanity_checks` | side-by-side per-year summary stats (counts, turnout, top vote-getters) to sanity-check the inputs |
| `08_archetype_uniqueness` | distinctness metric prototypes on one year; distinctness vs p for all years (site figure) |
| `09_randomizing_precinct_order` | order vs seed sensitivity, with abundance consistency, on one year; the site's order-sensitivity figure for all years |
| `10_nmf_nndsvd_init` | deterministic NNDSVD-init NMF vs the random-init sweep: frozen zeros under `mu`, fit and archetype agreement, `nndsvda`/`nndsvdar`/`cd` alternatives; NMF loadings with the NNDSVD overlay (site figure) |
| `11_pure_precincts` | pixel purity as the unmixing papers assess it: each method's assumption (VCA, MVSA, NMF), precincts outside the estimated simplex (Li et al. 2015), and maximum-abundance purity, per year, normalization and p; the three purity cards (site figures) |
| `12_model_selection_tables` | tables behind the choice of p and the MVSA vs NMF comparison, from the baked outputs |
| `13_negative_loadings` | where MVSA's negative loadings are and what they carry (see its status note; notebook 15 has the current reading) |
| `14_normalization_mixing` | which precinct normalizations preserve the linear mixing model (toy data) |
| `15_negative_loadings_interpretation` | how to read negative loadings: archetypes as an affine basis, MVSA vs NMF |
| `16_endmember_projections` | endmembers in the precinct cloud (PCA, UMAP), toy and real; the site's cloud figure for all years |

### Print figures

`src/figures/site_figures.py` redraws the static site's figures with matplotlib
from the site's baked data (`site/data`; run `python scripts/build_static.py`
first), in the site's colors, at journal sizes (3.54 in or 7.48 in wide, 7 to 8 pt
text). The notebooks above call it and save each figure to
`figures/<notebook>/<name>.pdf` (vector, fonts embedded) and `.png` (600 dpi).

## Notes

- Region maps are built by dissolving the **province** shapefile with the
  data's own province→region assignment, so post-2024 regions (BARMM, NIR)
  render correctly despite the older shapefiles.
- Normalization of the vote matrix is configurable
  (`[preprocessing] normalization`): `valid_ballots`, `actual_voters`,
  `vote_sum`, `row_max`, `none`. Per-ballot runs (2019/2022 `valid_ballots`,
  2013/2016/2025 `actual_voters`) give loadings in votes per ballot and abundances as
  shares of ballots; `vote_sum` gives both as shares of votes. Every year has
  both. `row_max` is not an exact
  linear mixing model (notebook 14) and is kept only to reproduce old runs.
  Every script takes `--normalization` to override the config; `vote_sum` runs
  are written to a `vote_sum/` subfolder, and the site switches between the two.
- **NMF with NNDSVD initialization (`run_nndsvd.py`): caveat for the paper.**
  With the KL loss, sklearn only offers the multiplicative-update (`mu`) solver,
  which can never move entries that start at 0. So 18–46% of the NNDSVD loadings
  stay pinned at the init's zeros, and its RMSE is 0.4–7.4% above the random-init
  trials' mean. The archetypes still largely agree with the random-init
  consensus. Filling the zeros first (`--init nndsvda`) brought the RMSE to within
  1% of the random-init mean in the 2016 test.
  Details, numbers and the rerunnable comparison: `notebooks/10_nmf_nndsvd_init`.
