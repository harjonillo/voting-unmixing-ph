# Data provenance

Everything in this folder is **gitignored** (except the READMEs and the files named
as committed below). Rebuild it as follows.

## Election returns: current state (updated 2026-12-05)

> **2016 data replaced on 2026-12-18.** `2016_senators_complete.csv` is now built from
> the full transparency-server feed as of 2016-05-12 15:45
> (`results_nle2016_05122016_1545.txt`): 90,357 precincts, 89,946 of them local,
> instead of the election-night release (22,986). The previous table is kept as
> `elections/2016_senators_complete_electionnight_1950_backup.csv`. The main runs,
> sweeps, bakes and site data were rerun on it the same night (MVSA, NMF and VCA, per
> ballot and per vote); the election-night results are kept in
> `backup_2016_electionnight_20261218/`. The notebooks were re-executed on 2026-12-19.

> **2013 switched to per ballot on 2026-12-19.** The 2013 workbook's one voter count
> is the number of voters who voted ("The voter-count column" below), so it is now
> stored as `information.numberOfActuallyVoters` and `config_2013.ini` uses
> `normalization = actual_voters`. Per-ballot main runs, sweeps (MVSA, NMF, VCA), the
> NNDSVD run, the bakes and the site data were added for 2013; its per-vote runs were
> not rerun and stay under `processed/2013/vote_sum/`. Every year now has both
> normalizations. Main run (MVSA, per ballot, `n_archetypes = 4`): 25 candidates ×
> 59,670 precincts, HySime `kf = 5`, RMSE 0.057.

One file per election, `elections/<year>_senators_complete.csv`: one row per clustered
precinct, one column per senatorial candidate. The facts below are computed in
**`notebooks/01_data_overview.ipynb`** (section numbers in brackets) and, for the
comparison with COMELEC's records, in **[`README_comelec_pop.md`](README_comelec_pop.md)**.
The sections further down this file are the original audit notes for 2016 and 2013;
where they disagree with this section, this section is right.

### Sources and columns (notebook 01 §1)

| year | source | size columns in the file |
|---|---|---|
| 2013 | NAMFREL's per-precinct workbook of the electronically transmitted returns (the transparency-server feed), 17 regional sheets (`2013_per_precincts_senators.xls`, outside the repo; source under Provenance) → `scripts/prepare_2013_csv.py` | one voter count, stored as `information.numberOfRegisteredVoters` but it is voters who voted (five indirect checks, §8; see "The voter-count column" below) |
| 2016 | transparency-server feed as of 2016-05-12 15:45, republished by NAMFREL (`results_nle2016_05122016_1545.txt`, outside the repo) → `scripts/prepare_2016_csv.py`; place names from COMELEC's 2016 Project of Precincts (`scripts/scrape_2016_pop.py`) | one voter count = voters who voted, `information.numberOfActuallyVoters` (exact match with two sources, §7) |
| 2019 | COMELEC results-website files, from the GitHub archive `aahilario/nle2019-raw` (branch `nle2019`) | registered voters, voters who voted, valid ballots, over- and under-votes |
| 2022 | same archive, branch `nle2022` | same as 2019 |
| 2025 | COMELEC results-website files, from the GitHub archive `blubits/2025-ph-election-results` (copied from `../2025-PH-elections/data/`) | same as 2019; the valid-ballot column is not a ballot count (notebook 13) |

Provenance, as known on 2026-12-05:

- **2013 and 2016** were archived by the adviser several years ago; where they were
  downloaded from is not recorded. For 2016 the recollection is NAMFREL, by scraping,
  with some corrupted files. The 2013 workbook's file metadata is dated 2013-07-08.
  Update 2026-12-18: the 2013 workbook is NAMFREL's `per_precincts_senators.xls`,
  published as "NAMFREL-validated results from the COMELEC Transparency Server" and
  archived at
  <https://web.archive.org/web/20160604171536/http://www.elections.org.ph/2013/results/zip1/per_precincts_senators.xls.zip>.
  The 2016 feed is `results_nle2016_05122016_1545.zip` from the adviser's archive: its
  wget log shows it was downloaded on 2016-05-28 from NAMFREL's raw-file server,
  `http://168.63.241.64/rawfiles/may12/results_nle2016_05122016_1545.zip`, and the
  zip matches the md5 in its `.hash` file (`9ca3469d5d9e02382a9efdbe20d6878e`). It
  unpacks to one 1.55 GB pipe-delimited file of 19,755,046 rows.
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
| 2016 | 92,509 | 89,945 | 97.2 | 44,549,848 | 43,465,830 | 97.6 |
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
  totals differ by the 337 overseas precincts: NAMFREL's "Parallel Count (National)"
  table gives 78,166 precincts in total, 337 of them in an "Overseas" column, and
  its 17 regional counts equal our workbook's region by region (sum 77,829)
  ([archived copy](https://web.archive.org/web/20160607112122/http://www.elections.org.ph/2013/results/National_counts.pdf); notebook 01 §8).
- **2013, the missing returns were not expected on the transparency server.** The
  workbook is the transparency-server feed, and the returns that failed to transmit
  never entered that feed. They were uploaded at the canvassing centres instead:
  PPCRV sought the manually uploaded data "because these data are not expected to be
  received by the Comelec's transparency server, because they were already uploaded
  to the consolidation and canvassing system (CCS), which goes directly to the
  National Board of Canvassers"
  ([GMA News, 16 May 2013](https://www.gmanetwork.com/news/topstories/nation/308678/ppcrv-asks-comelec-for-manually-uploaded-data/story/)).
  The feed then stopped: PPCRV "has received 76.33 percent of ERs", and its chair
  said "The figure is now on standstill. There are no more ERs coming in through the
  transparency server."
  ([Philstar, 24 May 2013](https://www.philstar.com/headlines/2013/05/24/945651/ppcrv-stops-receiving-election-returns)).
  So the 18,151 empty precincts are a limit of the source, not of our copy: NAMFREL's
  page labels the workbook "Final transmission results", and no later precinct-level
  release was found in a Wayback Machine search on 2026-12-18 (NAMFREL, PPCRV,
  COMELEC and Rappler pages). PPCRV said it would ask COMELEC for the manually
  uploaded returns; no report that they were released was found.
- **2016:** the feed's returns are stamped from 2016-05-09 17:01 to 2016-05-12 14:08
  (76,517 precincts on election day, 12,692 the next day, 1,148 after). It has the
  same precincts as NAMFREL's per-precinct president file of the same hour (90,357
  of its 90,359), with the same voter count in every one. 411 precincts are overseas
  posts (REGION `OV`, excluded from the analysis). 2,564 local precincts (2.8%, holding 2.4% of
  voters) are missing. Against COMELEC's count of precincts that functioned, by
  province (`elections/2016_comelec_turnout_by_province.csv`), the gap is
  concentrated: ARMM is missing 20.1% of its precincts (752) and Caraga 14.7% (392),
  every other region 4.1% or less, and Regions III and IV-A and Metro Manila under
  0.5%. Twelve provinces are missing more than 10%, led by Surigao del Sur (32.5%),
  Lanao del Sur (27.0%) and Sulu (24.8%); twelve are complete. Notebook 01 §7 was
  rewritten on 2026-12-19 to show this (figure `figures/01_data/coverage_2016`).
- **2019–2025:** about 1% of listed precincts have no returns, concentrated in Lanao del
  Sur and Sulu. The reason is not established. In 2019, 630 returns with votes have no
  location in the file (§3).
- The 2013 gap is uneven by region (§8), and so is the much smaller 2016 one (§7).
  ARMM has the largest gap in both.

### The voter-count column in 2013 and 2016 (checked 2026-12-19)

Both files carry a single count per precinct, and in both it is the **number of
voters who voted**, not registered voters. It is the per-ballot denominator
(`normalization = actual_voters`).

- **2016 (exact).** Column 7 of the feed, which has no header. It equals `vv`
  (voters who voted) of NAMFREL's presidential file in all 90,357 precincts, and
  `rv` (registered voters) in 0.2%. In the twelve provinces where our file has every
  precinct, its sum equals COMELEC's "voters who actually voted" to the last voter.
  Stored as `information.numberOfActuallyVoters` since 2026-12-05 (before that,
  wrongly, as `information.numberOfRegisteredVoters`).
- **2013 (indirect, five checks).** The workbook's header is "Total Registered
  Voters". Stored as `information.numberOfActuallyVoters` since 2026-12-19 (before
  that as `information.numberOfRegisteredVoters`). No second per-precinct count exists for 2013, so there is no exact match. The
  evidence: (1) the column is blank in 18,149 of the 18,151 rows without returns,
  although registered voters are known before the election; (2) its mean is 529 per
  precinct, against 516 official voters and 668 registered per precinct, and its
  median of 545 is below the 600 to 1,000 registered voters per clustered precinct;
  (3) its sum divided by the vote coverage is 39.3 million, against 40.1 million
  voters who voted and 52.0 million registered; (4) in 79 precincts one candidate
  has more than 95% of it; (5) PPCRV's count of 16 May 2013 gives the same 529 per
  return under the name "registered voters", which would leave 1,119 registered
  voters in each untransmitted precinct, above the 1,000 maximum, so the wrong
  label came with the feed.
- **Not settled:** whether the count is voters or ballots cast (they cannot be told
  apart in either file).
- **2013 per-ballot runs (2026-12-19).** `config_2013.ini` is now
  `normalization = actual_voters`, as for 2016. Eight precincts have votes but no
  count; `preprocess` drops them from per-ballot runs only (59,670 precincts
  against 59,678 per vote; same 25 candidates). The per-vote runs were not rerun
  and stay under `processed/2013/vote_sum/`, so every year now has both.
- Computed in notebook 01 §7 (2016) and §8 (2013).

### What is analysed (notebook 01 §3 to §6)

- **Local precincts only** (§3): overseas and local absentee returns are excluded
  (`excluded_regions` in the configs; 2019's have no geography and are dropped by
  `load_complete`).
- **Filters** (§4, §5), same thresholds in every year: precincts without returns are
  dropped first, then a candidate needs a 25th-percentile count of at least 10 votes per
  precinct, then a precinct needs at least 10 votes over the kept candidates. Since
  2026-12-01 the first step also covers 2013, whose precincts without returns are rows
  of zeros rather than blank rows (`src/data/preprocessing.py`).
  A per-ballot run also drops a precinct that has votes but no ballot count; this
  affects only 2013 (8 precincts), after the candidate filter, so the per-ballot and
  per-vote runs of a year keep the same candidates.
- **Result** (§6):

| year | precincts listed → retrieved → kept | candidates on ballot → kept | votes kept | normalization (config) |
|---|---|---|---|---|
| 2013 | 77,830 → 59,679 → 59,670 (59,678 per vote) | 33 → 25 | 97.5% | per ballot (`actual_voters`) since 2026-12-19; per-vote runs kept under `vote_sum/` |
| 2016 | 89,946 → 89,945 → 89,943 (local; the file also lists 411 overseas) | 50 → 28 | 92.7% | per ballot (`actual_voters`) since 2026-12-05; per-vote runs kept under `vote_sum/` |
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

## 2016 — `elections/results_nle2016_05122016_1545.txt`

Rewritten 2026-12-19 for the full feed. The file sits outside the repo, in
`research_hyperspectral_unmixing/datasets/elections/results_nle2016_05122016_1545/`.
It is NAMFREL's republication of the COMELEC transparency-server feed as of
2016-05-12 15:45: 1.55 GB, pipe-delimited, 19,755,046 rows, no header. The feed has
no place names; geography comes from COMELEC's 2016 Project of Precincts (see
*Geography* below).

### What it is
A raw **transmission feed in long/tidy form**, one row per *(precinct, candidate)*
reading, not the wide per-precinct table the pipeline expects. All contests are
mixed together (5,557 contest codes: president, VP, senator, party-list and local
races) and must be filtered by contest code. 90,361 precincts appear in at least
one contest.

### Schema (10 pipe-delimited columns, unlabeled)
| # | example | meaning | confidence |
|---|---|---|---|
| 1 | `10030074` | precinct / VCM id — 8-digit, numeric only, no geography | high |
| 2 | `00399009` | contest code — **`00399009` = SENATOR** | high |
| 3 | `SOTTO, VICENTE (NPC)` | candidate `SURNAME, NAME (PARTY)` | high |
| 4 | `099` | candidate code | high |
| 5 | `199` | **votes for this candidate in this precinct** | high |
| 6 | `46` | ballot position / sequence no. (1–50) | medium |
| 7 | `535` | **voters who actually voted** in the precinct (equals the `vv` column of NAMFREL's per-precinct president file in every precinct). Read as ≈ registered voters until 2026-12-01. | high |
| 8 | `2318` | per-(precinct,contest) constant (≈ total senator votes) | low |
| 9 | `8` | small per-contest integer | low |
| 10 | `05/09/2016 17:07:49` | transmission timestamp | high |

Contest row counts: party-list `01199009` 10.39 M, **senator `00399009` 4,517,850**,
VP `00299009` 542,160, president `00199009` 542,154, then the local contests.

### Coverage
- **90,357** precincts carry senator data, each with exactly 50 candidate rows and
  no repeated readings. 411 are overseas posts (ids starting 90 to 93) and 89,946
  are local, against COMELEC's 92,509 local clustered precincts (97.2%).
- Returns are stamped from 2016-05-09 17:01:34 to 2016-05-12 14:08:17: 76,517
  precincts on election day, 12,692 on 10 May, 965 on 11 May, 183 on 12 May.
- The same 90,357 precincts (of 90,359) are in NAMFREL's per-precinct president
  file of the same hour, `2016_president_per-precinct_may12-1545.csv`.
- National totals of the top candidates: Drilon 18,119,122; Villanueva 18,063,421;
  Sotto 16,804,694; Lacson 16,507,330; Gordon 16,269,621.

### Earlier files (not used)
- `results_nle2016_05092016_1950.txt`: the election-night release (returns to
  18:37), 22,986 senator precincts. It was the source until 2026-12-18. All but one
  of its precincts (75030021, Navotas City) are in the full feed; in 16 precincts it
  held incomplete vote counts that the full feed corrects. The table built from it
  is kept as `elections/2016_senators_complete_electionnight_1950_backup.csv`.
- `results_nle2016_05122016_1545.csv`: despite its name, a truncated export of
  1,048,576 rows (4,834 senator precincts) with leading zeros dropped from the ids.

### How it differs from `2019/2022/2025_senators_complete.csv`
| aspect | `*_senators_complete.csv` | this 2016 file |
|---|---|---|
| shape | **wide** — 1 row/clustered precinct, 1 column/senator | **long** — 1 row/(precinct, candidate) |
| delimiter / header | comma, named header | **pipe, no header** |
| geography | `REGION … BARANGAY` names | **numeric precinct id only** |
| turnout / valid-ballot cols | `information.*`, `statistic.*` | voters who voted only (col 7); no registered voters or valid ballots |
| contests | senators only | **all races mixed** (filter by contest code) |
| normalization input | `information.numberOfValidBallot` | col 7, voters who voted (`actual_voters` since 2026-12-05; `vote_sum` before that, `row_max` until 2026-11-09) |

### Geography — from the 2016 Project of Precincts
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
in `REGION_OVERRIDES`.

How the 90,357 precincts get their place names:

| source | precincts |
|---|---|
| 2016 POP, by id | 87,182 |
| 2019 CSV, by id (ids the POP does not key) | 1,348 |
| city only, from the 4-digit id prefix (`prepare_2016_csv.py`; barangay `PLACEHOLDER`) | 1,416 |
| overseas, REGION `OV` | 411 |

Limits of these place names:

- **Cities split into legislative districts.** The POP lists Quezon City, Davao
  City, Caloocan, Cebu City, Zamboanga City, Makati, Pasig, Valenzuela, Pasay,
  Marikina and Samal by district, and cluster numbers repeat across a city's
  districts, so one id can belong to more than one district. For these 6,807
  precincts the city is right but the district and barangay are not reliable. Their
  city name carries the district (`QUEZON CITY, 1ST DISTRICT`) in the table and in
  every unmixing output. The districts are merged into their city only where the
  municipal map is joined (`src.geo.join_municipalities`, a precinct-weighted mean
  of the district values, as for Manila's districts), so place names never affect
  what is unmixed.
- **Ids filled from the 2019 CSV** assume the 2019 cluster numbering. That holds
  for the city (the 4-digit prefix), not necessarily for the barangay.
- **The 1,416 city-only precincts** are in Manila (940), Quezon City (165), Davao
  City (142), Cotabato City (115) and Isabela City (54). Each agrees with the
  municipality NAMFREL's president file gives for the same id.
- **NAMFREL's president file is not a geography source.** Its municipality names
  are right, but its province and region are attached by municipality name, so
  same-named places get the wrong province (Santa Ana, Manila is listed under
  Cagayan).
- **Municipal map.** 106 of the 89,945 local precincts with returns (0.1%) are in
  towns that have no polygon in the boundary file (Tabuan-Lasa, Datu Salibo, Omar,
  Hadji Muhtamad, Shariff Saydona Mustapha, Datu Hoffer Ampatuan, Kalayaan), as in
  every other year (0.05% to 0.25%). Until 2026-12-19 the figure was 6.5%, and 6.4%
  to 6.6% in 2013 and 2019: Caloocan, the Manila districts and the three provinces
  these files write with a parenthesis (`SAMAR (WESTERN SAMAR)`,
  `DAVAO (DAVAO DEL NORTE)`, `COTABATO (NORTH COT.)`) did not join. Those three
  provinces were also blank on the 2013, 2016 and 2019 province maps and missing
  from their region shapes. Fixed in `src/geo.py` (province aliases, Manila
  districts under either spelling of the NCR province, town aliases tried for
  every spelling); nothing upstream of the map join changed.
  Why the remaining towns have no polygon, and the planned replacement of the
  boundary files: [`README_boundaries.md`](README_boundaries.md).

### `2016_senators_complete.csv` and the runs
- **CSV** (`data/elections/2016_senators_complete.csv`, 90,357 precincts × 50
  candidates), built by

      python scripts/prepare_2016_csv.py \
          --src /path/to/results_nle2016_05122016_1545.txt \
          --geo-lookup data/elections/2016_precinct_geo.csv

  It filters the feed to contest `00399009`, pivots long→wide, joins geography and
  writes the 2013-style schema (`REGION, PROVINCE, CITY_MUNICIPALITY, BARANGAY,
  CLUSTERED_PRECINCT, information.numberOfActuallyVoters`, then 50 `N. ` candidate
  columns, `sen_col_start = 6`). Precinct ids are kept zero-padded to 8 digits.
  Col 7 is the number of voters who voted and is the per-ballot denominator.
- **Preprocessing** (`configs/config_2016.ini`): the overseas precincts are
  dropped, 28 of 50 candidates pass the 25th-percentile filter (32 on the
  election-night file) and 89,943 precincts remain, holding 92.7% of local votes.
- **Main run** (MVSA, per ballot, `n_archetypes = 4`): HySime `kf = 5`,
  reconstruction RMSE 0.062. By top candidates the four archetypes are a national
  one (Sotto, Villanueva, Lacson, Gordon), a Liberal Party one (Drilon, Pangilinan,
  De Lima, Recto), an Eastern Visayas one (Romualdez, Petilla) and one led by
  low-ranked candidates (Montano, Lapid, Chavez, Gadon).
- **Sweep** (p = 2 to 7, 50 trials; mean stability over archetypes, MVSA per
  ballot): 1.00, 1.00, 0.92, 0.86, 0.80, 0.71. On the election-night file p = 5 fell
  to 0.67; on the full feed it does not, so `n_archetypes = 4` is kept from the
  earlier choice and has not been re-decided.
- All runs (MVSA, NMF, VCA; per ballot and per vote), the bakes and the site data
  were redone on 2026-12-18/19. The election-night results are in
  `backup_2016_electionnight_20261218/`.

**Caveats for 2016:** 2.8% of local precincts never reached the feed, a fifth of
ARMM's and a seventh of Caraga's among them (notebook 01 §7); there
is no registered-voter count, so no turnout layer; and district and barangay labels
in the large cities are unreliable (above).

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
- Only `Total Registered Voters` is available as a size/denominator (it is
  the number of voters who voted, despite its name: see "The voter-count column"
  in the top section and notebook 01 §8) — no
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
  BARANGAY, CLUSTERED_PRECINCT, information.numberOfActuallyVoters`, then 33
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
