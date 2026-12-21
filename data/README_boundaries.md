# Map boundaries: what is missing and the planned replacement

**Status: planned, not started (written 2026-12-19).** Nothing described under
"Plan" exists in the code yet. This file records what was found so the work can
start from it.

## Current boundaries

| level | file | note |
|---|---|---|
| municipality | `shapefiles/municipalities.geojson` (from GADM 4.1, `gadm41_PHL_2.json.zip`) | one file for all five years |
| province | `shapefiles/provinces/Provinces.shp` | one file for all five years |
| region | none; dissolved from the provinces using each year's own province-to-region assignment | already per year |

Name matching between COMELEC's place names and these files is in `src/geo.py`
(`join_municipalities`, `join_provinces`, `join_regions`). It runs after unmixing
and changes nothing upstream.

## What does not get a polygon

Local precincts with returns whose town has no polygon, after the 2026-12-19 fix of
the name matching (before it, 6.4% to 6.6% in 2013, 2016 and 2019):

| year | precincts without a polygon | share |
|---|---|---|
| 2013 | 28 | 0.05% |
| 2016 | 106 | 0.12% |
| 2019 | 76 | 0.09% |
| 2022 | 112 | 0.11% |
| 2025 | 228 | 0.25% |

The towns:

| town | years affected | why it has no polygon |
|---|---|---|
| Omar, Sulu | all | created 2007 from Luuk (ARMM Act 194) |
| Hadji Muhtamad, Basilan | all | created by ARMM Act 200 (listed in a Supreme Court resolution of September 2007); parent town not looked up |
| Tabuan-Lasa, Basilan | all | created 2008 from 12 island barangays of Sumisip (ARMM Act 187, plebiscite 29 March 2008) |
| Datu Hoffer Ampatuan, Maguindanao | all | created 2009 from Shariff Aguak and Datu Unsay (ARMM Act 220, plebiscite 30 July 2009) |
| Shariff Saydona Mustapha, Maguindanao | 2016 to 2025 | created 2009 (ARMM Act 225, same plebiscite) |
| Datu Salibo, Maguindanao | 2016, 2022, 2025 | created 2009 (ARMM Act 222, same plebiscite); parent town not looked up |
| Kalayaan, Palawan | 2016 to 2025 (1 precinct) | the Spratly Islands municipality; old, but absent from the file. Reason not confirmed |
| Malidegao, Ligawasan, Kapalawan, Nabalawag, Pahamuddin, Kadayangan, Tugunan (Special Geographic Area) | 2025 | created 2024 from Cotabato-province barangays that joined BARMM |
| Old Kaabakan (Special Geographic Area) | 2025 (4 precincts) | same; currently aliased to Kabacan, so it is drawn on Kabacan's polygon |

The six ARMM towns were all created before our first election (2013). They are
missing because the boundary file is older than they are, not because boundaries
changed between our years. The file's vintage is inferred, not documented: it has
Basilan's 2006 towns (Akbar, Al-Barka, Hadji Mohammad Ajul, Ungkaya Pukan) and none
created in 2007 to 2009, and it has no Davao Occidental (2013).

**Why it matters although the counts are small.** The precincts are few, but so are
the precincts near the archetypes (pure or near-pure precincts, notebook 11), and
these towns are in the part of the country where the returns are most distinctive.
A town left off the map may hold some of them. Not yet checked: how many of the
high-purity precincts fall in these towns.

## Timeline of boundary changes

Dates of the six ARMM towns are from the sources below. The other rows are from
memory and need a source before they are relied on.

| when | event | effect on our maps |
|---|---|---|
| about 2006 to 2007 | vintage of the current municipal file (inferred) | |
| 2007 to 2009 | the six ARMM towns above are created | missing in all five years |
| 2013 | Davao Occidental split from Davao del Sur | province maps from 2016 on (now aliased to Davao del Sur) |
| 2019 | BARMM replaces ARMM; Compostela Valley renamed Davao de Oro | region shapes (already per year); names |
| 2022 | Maguindanao split into del Norte and del Sur | 2025 province map (now aliased to Maguindanao) |
| 2024 | eight Special Geographic Area towns created | 2025 only |

Within 2013 to 2025 the only change at the municipal level is the 2024 Special
Geographic Area towns.

## Plan

Two boundary sets, not one per year:

1. **A modern municipal file for 2013 to 2022**, with the 2024 towns folded back
   into their parent towns.
2. **A second set for 2025**, with those eight towns separate.
3. **Provinces dissolved from the municipal file per year**, so Davao Occidental
   and the Maguindanao split appear in the years they existed. Regions are already
   built this way.

Site cost: none at page load. The joining is done offline in
`scripts/build_static.py`; the browser loads one finished file for the year in
view, as it already does for regions. A second municipal file adds about 1.7 MB
of storage if simplified to the current level.

Candidate sources (neither downloaded or checked yet):

- [`faeldon/philippines-json-maps`](https://github.com/faeldon/philippines-json-maps):
  GeoJSON and TopoJSON built on PSA's geographic codes as of 31 December 2023,
  from `altcoder/philippines-psgc-shapefiles`. Dated before the 2024 towns, so it
  probably serves the first set only.
- [OCHA, Philippines subnational administrative boundaries (HDX)](https://data.humdata.org/dataset/philippines-administrative-levels-0-to-3):
  says it is updated for the new BARMM areas; 1,642 city and municipality
  features. OCHA labels the boundaries indicative, not official.

First step: download both and compare their town lists with our five years'
`CITY_MUNICIPALITY` values, before changing any code. Do this on a branch.

Open points:

- The alias tables in `src/geo.py` are written against GADM's spellings and will
  need a new round of fixes for every year.
- A verified list of the parent town of each 2024 town is needed for the
  fold-back. The 2016 to 2022 files should show it (the same barangays under the
  parent's name).
- Licence and reuse terms of the chosen file, since the site is public.
- Every map changes slightly (coastlines and borders differ between sources), so
  notebook 04 and the site maps are all redrawn.
- Fix "Old Kaabakan" sharing Kabacan's polygon in 2025.

## Sources

- [Omar, Sulu (Wikipedia)](https://en.wikipedia.org/wiki/Omar,_Sulu)
- [Tabuan-Lasa (Wikipedia)](https://en.wikipedia.org/wiki/Tabuan-Lasa)
- [Supreme Court resolutions, September 2007](https://www.chanrobles.com/scresolutions/2007septemberresolutions.php?id=192) (Basilan towns under ARMM acts)
- [Memorandum Order No. 300, 2009](https://lawphil.net/executive/mo/mo2009/mo_300_2009.html) (plebiscites for the three Maguindanao towns)
- [Philstar, "Maguindanao residents okay 3 new towns", 2 August 2009](https://philstar.com/nation/2009/08/02/491923/maguindanao-residents-okay-3-new-towns)
- [Datu Hoffer Ampatuan (Wikipedia)](https://en.wikipedia.org/wiki/Datu_Hoffer_Ampatuan)
- [Shariff Saydona Mustapha (Wikipedia)](https://en.wikipedia.org/wiki/Shariff_Saydona_Mustapha)
- [PSA, eight new municipalities in BARMM](https://psa.gov.ph/classification/psgc/citimuni/1908800000)

Found by web search on 2026-12-19; the pages themselves were not opened.
