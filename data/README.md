# Data provenance

Everything in this folder is **gitignored** (except the READMEs and the files named
as committed below). Rebuild it as follows.

## Election returns: current state (updated 2026-12-05)

One file per election, `elections/<year>_senators_complete.csv`: one row per clustered
precinct, one column per senatorial candidate. The facts below are computed in
**`notebooks/01_data_overview.ipynb`** (section numbers in brackets) and, for the
comparison with COMELEC's records, in **[`README_comelec_pop.md`](README_comelec_pop.md)**.
The sections further down this file are the original audit notes for 2016 and 2013;
where they disagree with this section, this section is right.

### Sources and columns (notebook 01 §1)

| year | source | size columns in the file |
|---|---|---|
| 2013 | COMELEC workbook of electronically transmitted results, 17 regional sheets (`2013_per_precincts_senators.xls`, outside the repo) → `scripts/prepare_2013_csv.py` | one voter count, stored as `information.numberOfRegisteredVoters` but probably voters who voted (§8) |
| 2016 | election-night transparency-server file republished by NAMFREL (`results_nle2016_05092016_1950.txt`, outside the repo) → `scripts/prepare_2016_csv.py`; place names from COMELEC's 2016 Project of Precincts (`scripts/scrape_2016_pop.py`) | one voter count = voters who voted, `information.numberOfActuallyVoters` (§7) |
| 2019 | COMELEC results-website files, from the GitHub archive `aahilario/nle2019-raw` (branch `nle2019`) | registered voters, voters who voted, valid ballots, over- and under-votes |
| 2022 | same archive, branch `nle2022` | same as 2019 |
| 2025 | COMELEC results-website files, from the GitHub archive `blubits/2025-ph-election-results` (copied from `../2025-PH-elections/data/`) | same as 2019; the valid-ballot column is not a ballot count (notebook 13) |

Provenance, as known on 2026-12-05:

- **2013 and 2016** were archived by the adviser several years ago; where they were
  downloaded from is not recorded. For 2016 the recollection is NAMFREL, by scraping,
  with some corrupted files. The 2013 workbook's file metadata is dated 2013-07-08.
- **2019, 2022, 2025** come from the GitHub archives above. By their own descriptions
  these copy COMELEC's public results websites (`2019electionresults.comelec.gov.ph`,
  `2025electionresults.comelec.gov.ph`), not the transparency servers. For 2025,
  COMELEC Resolution No. 11080 says the central server is the source of the results
  website.

Not recorded yet: the commit of each GitHub archive, and the script that turned the
2019 and 2022 archives into the CSVs.

### Coverage against COMELEC records (notebook 01 §2; `README_comelec_pop.md`)

Local precincts only. "Retrieved" = precincts with at least one senatorial vote in our
file. COMELEC precincts are from the Project of Precincts (2013: a GMA News report,
no COMELEC source; quoted in `README_comelec_pop.md`); COMELEC voters are voters who
voted in the turnout statistics.

| year | COMELEC precincts | retrieved | % | COMELEC voters | retrieved | % |
|---|---|---|---|---|---|---|
| 2013 | 77,829 | 59,679 | 76.7 | 40,214,324 | 31,571,616 | 78.5 |
| 2016 | 92,509 | 22,986 | 24.8 | 44,549,848 | 11,354,508 | 25.5 |
| 2019 | 85,776 | 85,114 | 99.2 | 46,937,139 | 46,665,678 | 99.4 |
| 2022 | 106,174 | 105,033 | 98.9 | 55,290,821 | 54,726,921 | 99.0 |
| 2025 | 93,287 | 92,487 | 99.1 | 57,070,411 | 56,692,639 | 99.3 |

- The comparison with the Project of Precincts is built by `scripts/pull_comelec_pop.py`
  and documented in `README_comelec_pop.md`. It is not in notebook 01 yet; notebook 01
  §2 holds the older check against the official canvass (first-ranked senator's votes).
- **2013 (§8):** 18,151 of the 77,830 listed precincts have no votes. They are read as
  precincts whose counting machines did not transmit. This is inferred from the
  counts agreeing with news reports, not from a precinct-by-precinct match: "about
  18,000 of the 78,000 Precinct Count Optical Scan (PCOS) machines — or 23 percent —
  had transmission problems"
  ([GMA News, 23 May 2013](https://www.gmanetwork.com/news/topstories/nation/309756/18-000-pcos-machines-suffered-transmission-woes-brillantes/story/)), and the unofficial count stood at "59,528 of
  78,166 ERs" on 16 May
  ([GMA News, 16 May 2013](https://www.gmanetwork.com/news/topstories/nation/308678/ppcrv-asks-comelec-for-manually-uploaded-data/story/)) against our 59,679 with returns. They are
  **not** empty placeholder rows, as the 2013 notes below say. The 77,829 and 78,166
  totals differ by 337, unexplained (notebook 01 §8).
- **2016 (§7):** the file is an early release (last return stamped 18:37 on election
  night). Its presidential shares are within 2.1 percentage points of the full count.
- **2019–2025:** about 1% of listed precincts have no returns, concentrated in Lanao del
  Sur and Sulu. The reason is not established. In 2019, 630 returns with votes have no
  location in the file (§3).
- The gaps are uneven by region in 2013 and 2016 (§7, §8).

### What is analysed (notebook 01 §3 to §6)

- **Local precincts only** (§3): overseas and local absentee returns are excluded
  (`excluded_regions` in the configs; 2019's have no geography and are dropped by
  `load_complete`).
- **Filters** (§4, §5), same thresholds in every year: precincts without returns are
  dropped first, then a candidate needs a 25th-percentile count of at least 10 votes per
  precinct, then a precinct needs at least 10 votes over the kept candidates. Since
  2026-12-01 the first step also covers 2013, whose precincts without returns are rows
  of zeros rather than blank rows (`src/data/preprocessing.py`).
- **Result** (§6):

| year | precincts listed → retrieved → kept | candidates on ballot → kept | votes kept | normalization (config) |
|---|---|---|---|---|
| 2013 | 77,830 → 59,679 → 59,678 | 33 → 25 | 97.5% | per vote (`vote_sum`) |
| 2016 | 22,986 → 22,986 → 22,985 | 50 → 32 | 95.4% | per ballot (`actual_voters`) since 2026-12-05; per-vote runs kept under `vote_sum/` |
| 2019 | 85,116 → 85,114 → 85,113 | 62 → 32 | 94.9% | per ballot (`valid_ballots`) |
| 2022 | 105,033 → 105,033 → 105,033 | 64 → 34 | 92.6% | per ballot (`valid_ballots`) |
| 2025 | 93,287 → 92,487 → 92,486 | 66 → 42 | 96.4% | per ballot (`actual_voters`) |

- Open items are listed in notebook 01 §9: 2013's voter column needs a direct check
  before 2013 is run per ballot; 590 of 3,576 Bangsamoro precincts have no returns
  in 2025. (Fixed 2026-12-05: `sen_col_start` for 2019 is now 16, so all 62
  candidates are read; it used to skip the first one, who falls below the filter
  anyway, and the kept set is unchanged.)
- Party and coalition labels: notebook 01 §10 and `README_coalitions.md`.

## Coalition / alliance dataset (curated, committed)

`elections/coalitions_2013-2025.csv` — each senatorial candidate's **coalition/alliance**
(the grouping *over* parties: Team PNoy, UNA, Otso Diretso, Hugpong, Alyansa, DuterTen, …)
for all five Senate cycles, keyed to the exact vote-CSV candidate labels. Unlike the rest of
this folder it is **hand-built from news sources and committed** (an explicit `.gitignore`
exception). Full provenance, per-year rosters, sources and caveats:
**[`README_coalitions.md`](README_coalitions.md)**. Rebuild: `python scripts/build_coalitions.py`.
The static site reads it (via `scripts/build_static.py`) to offer an alliance grouping
alongside the party barplots.

## Election areas-of-concern / watchlist dataset (curated, committed)

`elections/areas_of_concern_2013-2025.csv` — cities/municipalities tagged as COMELEC/PNP
election-security hotspots (2013–16 watchlist categories; 2019–25 green/yellow/orange/red;
placements under COMELEC control), one row per place × category × source × snapshot date,
keyed to the exact vote-CSV `PROVINCE`/`CITY_MUNICIPALITY` labels. Compiled from news
(COMELEC does not publish these lists as documents); complete only for 2025 (PCIJ table).
Hand-built and **committed** (explicit `.gitignore` exception). Sources, schema and caveats:
**[`README_areas_of_concern.md`](README_areas_of_concern.md)**.

## Copied from `../2025-PH-elections/data/`

| file | description |
|---|---|
| `2025_senators_complete.csv` | Per clustered precinct: geography, turnout stats, votes per senatorial candidate (2025 NLE). |
| `2025_senators_filtered.csv` | Same, filtered version used by older notebooks. |
| `2025_clustered_precincts_*.txt` | Precinct ID lists (all / local / overseas). |
| `results_hannahtest/` | MATLAB unmixing outputs (N-FINDR pre-estimate spectra + coefficients), kept for cross-checking. |

## Copied from `BSthesis-main-2` (previous advisee's shapefiles)

- `shapefiles/regions/Regions.shp` (+ sidecars)
- `shapefiles/provinces/Provinces.shp` (+ sidecars)

## Downloaded

- `shapefiles/municipalities.geojson` — municipal/city boundaries
  (see `scripts/fetch_boundaries.py`; optional, the app falls back to
  region/province maps if this file is missing).

## Generated

- `processed/` — outputs of `scripts/run_pipeline.py`
  (`endmembers.csv`, `abundances.parquet`, `meta.json`). The static-site build
  (`scripts/build_static.py`) reads only these + the shapefiles.

## 2016 — `elections/results_nle2016_05092016_1950.txt`

Two 2016 exports of the same election-night transmission feed exist outside the
repo. The **larger, current one** is
`results_nle2016_05092016_1950.txt` (pipe-delimited, ~390 MB, ~4.97 M rows); it
supersedes the older, truncated `results_nle2016_05122016_1545.csv`. Audited
2026-09-17. **The senator votes are built into the pipeline and geocoded**
(below). The feed itself has no place names; geography is recovered separately
from COMELEC's 2016 Project of Precincts (see *Geography* below). 2016 remains a
**partial** source (~25% coverage) — not a complete national result. For the full
account of why the complete national feed could not be recovered, see
[`README_2016_data_recovery.md`](README_2016_data_recovery.md).

### What it is
A raw election-night **transmission feed in long/tidy form** — one row per
*(precinct, candidate)* reading — not the wide per-precinct table the pipeline
expects. No header row. All contests are mixed together (president, VP, senator,
party-list, and local races) and must be filtered by contest code. In-row
timestamps run to **2016-05-09 18:37** (election night), i.e. **partial
returns**.

### Schema (10 pipe-delimited columns, unlabeled)
| # | example | meaning | confidence |
|---|---|---|---|
| 1 | `10030074` | precinct / VCM id — 8-digit, numeric only, no geography | high |
| 2 | `00399009` | contest code — **`00399009` = SENATOR** | high |
| 3 | `SOTTO, VICENTE (NPC)` | candidate `SURNAME, NAME (PARTY)` | high |
| 4 | `099` | candidate code | high |
| 5 | `199` | **votes for this candidate in this precinct** | high |
| 6 | `46` | ballot position / sequence no. (1–50) | medium |
| 7 | `535` | **voters who actually voted** in the precinct (equals the presidential returns' count in every precinct; notebook 01 §7). Read as ≈ registered voters until 2026-12-01. | high |
| 8 | `2318` | per-(precinct,contest) constant (≈ total senator votes) | low |
| 9 | `8` | small per-contest integer | low |
| 10 | `05/09/2016 17:07:49` | transmission timestamp | high |

Contest row counts: party-list `01199009` 2.64 M, **senator `00399009` 1.15 M**,
VP `00299009` 138 k, president `00199009` 138 k, then many local contests. The
senator national tally reproduces the real 2016 top tier (Villanueva, Drilon,
Sotto, Gordon, Lacson, Hontiveros, Pangilinan, Zubiri, Gatchalian, Pacquiao,
Recto, de Lima), so the feed is parsed correctly.

### Coverage — larger than the old file, but still partial (~25%)
- **22,986** precincts carry senator data (22,970 with the full 50-candidate
  slate; a handful partial). That is **~25%** of the ~92,509 clustered precincts
  nationally — a large election-night snapshot, **not** complete national
  results.
- No longer truncated at 2²⁰: the old `…_1545.csv` was capped at exactly
  1,048,576 rows (4,834 senator precincts, ~5%). This file is ~4.75× larger.
- **The two files are not complementary — do not merge them.** The old CSV
  stored precinct ids as integers, dropping leading zeros; once those are
  restored (zero-pad to 8 digits) its senator precincts are a **strict subset**
  of this feed (0 precincts unique to the old file). So this file alone is the
  source; the old one adds nothing.

### How it differs from `2019/2022/2025_senators_complete.csv`
| aspect | `*_senators_complete.csv` | this 2016 file |
|---|---|---|
| shape | **wide** — 1 row/clustered precinct, 1 column/senator | **long** — 1 row/(precinct, candidate) |
| delimiter / header | comma, named header | **pipe, no header** |
| geography | `REGION … BARANGAY` names | **numeric precinct id only** |
| turnout / valid-ballot cols | `information.*`, `statistic.*` | voters who voted only (col 7); no registered voters or valid ballots |
| contests | senators only | **all races mixed** (filter by contest code) |
| normalization input | `information.numberOfValidBallot` | col 7, voters who voted (`actual_voters` since 2026-12-05; `vote_sum` before that, `row_max` until 2026-11-09) |

### Geography — recovered from the 2016 Project of Precincts
The feed carries only an 8-digit precinct id. `scripts/scrape_2016_pop.py` builds
a `precinct → REGION, PROVINCE, CITY_MUNICIPALITY, BARANGAY` lookup
(`data/elections/2016_precinct_geo.csv`) from COMELEC's public 2016 POP. That page
looks click-only but is served as **static HTML fragments** (no API/JS needed):

    html-scripts/2016NLE/province2016.html                          (province list)
    php-sys-generated/2016NLE/pop-2016nle/prov_<P>/prov_list<P>2016.html   (municipalities)
    php-sys-generated/2016NLE/pop-2016nle/prov_<P>/mun_<M>/mun_pop<M>2016.html  (precinct table)

The precinct table gives barangay + cluster number, and the feed's id decodes as
**`province(2) + municipality-within-province(2) + cluster-number(4)`** (verified:
ABRA/BANGUED cluster 3 → `01 01 0003` → `01010003`; matches the 2019 CSV's
`CLUSTERED_PRECINCT` `1010001` with its leading zero dropped). REGION is not on the
POP page — it is joined from the 2013 CSV's province→region map (same ARMM/CARAGA
era), NCR by code, with two special provinces (Cotabato City, Isabela City) fixed
in `REGION_OVERRIDES`. NCR / big cities are split into legislative districts on the
POP page with cluster numbers that don't key uniquely to the feed, so those ids are
**filled from the 2019 CSV** instead. Net: **97.9%** of the feed's precincts get
geography (22,016 from POP + 482 from 2019); the ~2% remainder stay `PLACEHOLDER`.
The lookup joins the shapefiles about as well as 2019 (municipality match ~0.95).

### DONE — `2016_senators_complete.csv` built, geocoded, and run
`scripts/prepare_2016_csv.py` + `configs/config_2016.ini` produce and consume a
2016 dataset, mirroring the 2013 setup:

- **CSV** (`data/elections/2016_senators_complete.csv`, 22,986 precincts × 50
  candidates), built by `scripts/prepare_2016_csv.py --geo-lookup
  data/elections/2016_precinct_geo.csv`: filters the feed to contest `00399009`,
  pivots long→wide, joins geography, and writes the 2013-style schema
  (`REGION, PROVINCE, CITY_MUNICIPALITY, BARANGAY, CLUSTERED_PRECINCT,
  information.numberOfActuallyVoters`, then 50 `N. ` candidate columns,
  `sen_col_start = 6`). Precinct ids are kept zero-padded to 8 digits. col 7 is
  the number of voters who voted and is the per-ballot denominator. It was stored as
  `information.numberOfRegisteredVoters` until 2026-12-05; on that date the header of
  the existing CSV was renamed in place, which gives the same file as rerunning the
  script.
  The ~2% of precincts without a POP/2019 match keep `PLACEHOLDER` geography and
  drop out of the province/municipality maps (like other years' unmatched rows).
- **Pipeline, row_max era** (superseded 2026-11-09: 2016 now uses `vote_sum`,
  see notebook 14; numbers below are from the old run) (`config_2016.ini`,
  `normalization = row_max`, `n_archetypes =
  4`): all 50 candidates and all 22,986 precincts pass the filters; HySime
  `kf = 6`; reconstruction RMSE ≈ 0.084 (row_max scale). The four archetypes are
  politically coherent: an LP/administration bloc (Drilon, De Lima, Pangilinan),
  an independents bloc (Gordon, Zubiri, Tolentino), the broad national leaders
  (Sotto, Villanueva, Lacson), and an Eastern-Visayas regional signature
  (Romualdez, Petilla). `n_archetypes = 4` matches 2013 for cross-year
  comparability.
- **Sweep** (`scripts/run_sweep.py --config configs/config_2016.ini`): run for
  p2–p7 (now possible — the municipal aggregation has real geography).
- **Sanity checks**: 2016 is wired into `notebooks/07_cross_year_sanity_checks`
  (`YEARS` includes `2016`); its region section now shows real regions plus a
  small `PLACEHOLDER` bucket.

**Caveats for 2016:** ~25% national coverage (an election-night snapshot, so the
leaderboard *ranking* is provisional, and whole big cities like Manila/QC that
transmitted after ~18:37 are absent); no turnout layer (the file has voters who
voted but no registered voters); and ~2% of precincts geographically unplaced. A complete national feed would supersede it.

## Preliminary report — `2013_per_precincts_senators.xls`

Located outside the repo at
`research_hyperspectral_unmixing/datasets/elections/2013_per_precincts_senators.xls`.
A genuine legacy Excel binary (OLE2 `.xls`, 26 MB, authored 2013-07-08).
Inspected 2026-09-14. **This one is close to the pipeline format and usable
with moderate cleaning** — unlike the 2016 file.

### What it is
A **wide, per-precinct senator table**, already the right shape (one row per
precinct, one column per candidate). Split across **17 sheets, one per region**
(`Region 1`…`Region 12`, `ARMM`, `CARAGA`, `CAR`, `NCR`); concatenating them
gives one national table. Precinct-level granularity (not clustered precincts).

### Structure (consistent across all 17 sheets: 39 columns)
- 6 leading columns: `Region`, `Province`, `Municipality/City`, `Barangay`,
  `Precinct Code`, `Total Registered Voters`.
- 33 candidate columns — the full 2013 senatorial slate (`ALCANTARA, SAMSON
  (SJS)` … `ZUBIRI, MIGZ (UNA)`), header format `SURNAME, NAME (PARTY)`.
- Combined: **77,830 precinct rows**; precinct codes essentially unique
  (77,829/77,830, one duplicate). No subtotal/total rows — an earlier count of
  "98 TOTAL-like rows" was a false positive from barangays named "… GRANDE".

### How it compares to `2019/2022/2025_senators_complete.csv`
| aspect | `*_senators_complete.csv` | this 2013 file |
|---|---|---|
| shape | wide, 1 row/clustered precinct | **wide, 1 row/precinct** ✓ same idea |
| file layout | single CSV | **17 region sheets** (concatenate) |
| header | yes | **yes** ✓ |
| geography | `REGION … BARANGAY` | `Region … Barangay` ✓ (rename to match) |
| candidate cols | `N. SURNAME NAME (PARTY)` | `SURNAME, NAME (PARTY)` (no rank prefix) |
| normalization input | `information.numberOfValidBallot` | **only `Total Registered Voters`** (proxy) |
| turnout / valid-votes stats | present | **absent** |
| granularity | clustered precincts | individual precincts |

### Data-quality notes
- **Superseded (see the top section and notebook 01 §8):** the ~18,150 rows without
  votes are precincts whose returns were not transmitted, not placeholders, and the
  kept precincts are a regionally uneven sample. The original note follows.
- **~18,150 rows (23%) are empty placeholder precincts** — no votes *and* no
  registered voters (the two blanks overlap on 18,149 rows). These are not
  precincts with missing data; among the ~59,700 vote-bearing precincts,
  registered voters is essentially complete (only 8 zeros). So the earlier
  framing of "23% missing registration" was really just these empty rows, which
  the pipeline drops on its own (total votes < 1). They ARE geographically
  skewed — as a share of each region's rows: ARMM ~65%, Region IX / CAR ~38%,
  Region II / X ~30%, down to NCR ~9%. That skew is why a registration-based
  normalization was rejected (it would have thinned ARMM/Mindanao/CAR); `vote_sum`
  (`row_max` until 2026-11-09) sidesteps it, and because the skew lives entirely in dropped empty rows the
  retained precincts and their maps are not biased by it.
- Blank candidate cells = 0 votes (filled with 0 when building the CSV).
- Only `Total Registered Voters` is available as a size/denominator (it is probably
  the number of voters who voted: its national sum is 78.5% of COMELEC's voters who
  voted, close to the 76.7% of precincts with returns; notebook 01 §8) — no
  valid-ballot or turnout stats — so `normalization = valid_ballots` has no
  analog; the build uses `vote_sum` (`row_max` until 2026-11-09; notebook 14) —
  self-contained, keeps every real precinct.
- Vote values range 0–975; per-precinct senator-vote sum ÷ registered voters has
  median ≈ 7.65 (a ballot allows up to 12 senator votes) — consistent with real
  per-precinct senator votes.

### Region/province naming vs the newer years
2013's geography strings do not match the 2019/2022/2025 conventions, which
matters because `src/geo.py` matches on normalized names and the site derives
region polygons from the data's own province→region map. What differs and how
`scripts/prepare_2013_csv.py` reconciles it:

- **Region codes are dotted / spaced**: `N.C.R.`, `C.A.R`, `A.R.M.M`,
  `Region IV - A`. The other years use `NCR`, `CAR`, `BARMM`, `REGION IV-A`.
  The builder upper-cases, strips periods, and tightens `" - "`→`"-"`, giving
  `NCR / CAR / ARMM / REGION IV-A / …`.
- **NCR is the load-bearing one**: `src/geo.py:canonical_province` maps a
  province to `METROPOLITAN MANILA` *only when the region normalizes to `NCR`*.
  Raw `N.C.R.` normalizes to `N C R` (≠ `NCR`), which would silently drop all of
  Metro Manila from the province/region maps — hence the explicit fix.
- **NCR province strings**: 2013 uses the long `NATIONAL CAPITAL REGION - MANILA`
  form (same as 2019); 2025 uses `NCR - MANILA`. Both resolve via the region-based
  NCR rule, so no per-string mapping is needed, but the municipality-level
  Manila-district dissolve (keyed on `PROVINCE == "NCR - MANILA"`) doesn't fire
  for 2013 — same behavior as 2019.
- **Region set differs by era**: 2013 has `ARMM` (not `BARMM`) and labels Caraga
  `CARAGA` (the others use `REGION XIII`), and it has no Negros Island Region.
  Region geometry is dissolved per year from that year's province→region map, so
  these labels stay internally consistent and need no cross-year alignment beyond
  NCR.
- **Provinces/municipalities** are already upper-case and match by name through
  the existing `src/geo.py` alias/variant logic (2013-era names like
  `COMPOSTELA VALLEY` are handled by the same `PROVINCE_ALIASES`).
- **Match outcome**: 17 regions, 81 provinces, 1,497 municipalities join to the
  shared shapefiles — comparable to the other years.

### DONE — `2013_senators_complete.csv` built and wired into the site
`scripts/prepare_2013_csv.py` + `configs/config_2013.ini` now produce and
consume a 2013 dataset (reading the `.xls` needs `xlrd>=2.0.1`, now in
`requirements.txt`):

- **CSV** (`data/elections/2013_senators_complete.csv`, 77,830 rows), built by
  `scripts/prepare_2013_csv.py`: columns `REGION, PROVINCE, CITY_MUNICIPALITY,
  BARANGAY, CLUSTERED_PRECINCT, information.numberOfRegisteredVoters`, then 33
  candidate columns prefixed `N. ` (so `candidate_label`'s `.`-split keeps names
  like `ENRILE, JUAN PONCE JR.(NPC)`). `REGION` canonicalized to the other
  years' scheme (`N.C.R.`→`NCR`, `Region IV - A`→`REGION IV-A`, …).
- **Pipeline, row_max era** (superseded 2026-11-09: 2013 now uses `vote_sum`,
  see notebook 14; numbers below are from the old run) (`config_2013.ini`,
  `sen_col_start = 6`, `normalization = row_max`, `n_archetypes = 4`): filters to 31 candidates × 59,679 precincts
  (now 25 candidates × 59,678 precincts, with the thresholds of 10 and the 2026-12-01 filter fix)
  (2 fringe candidates below the 25th-pctile cut; empty rows dropped),
  reconstruction RMSE ≈ 0.094 (row_max scale — not comparable to the
  valid-ballot years). Top archetype loads on **POE, GRACE** (the 2013
  topnotcher). `n_archetypes = 4` chosen over HySime's kf(=4)/2019-matching 5
  because the sweep is far more stable at p=4 (~0.97 vs ~0.78 mean cosine).
- **Sweep** (`run_sweep.py`) run for p2–p7. `run_sweep` now uses uniform weights
  when no valid-ballot column exists, so 2013's weighted view equals its
  unweighted view (matching `build_static`'s own fallback) instead of crashing.
- **Site**: `build_static.py` `YEARS` now includes `2013`; `site/data` rebuilt
  and the shell regenerated. The year selector picks up 2013 from the manifest.

**Caveats for 2013 on the site:** no turnout layer (no actual-voter counts). Since
2026-11-09 the weighted maps weight precincts by their total votes (the
`vote_sum` denominator), so the weighted / unweighted toggle now differs; before
that it showed identical maps (uniform weighting). Everything else — region/province/municipality maps, loadings, the
p-sweep comparison and lineage — is populated.
