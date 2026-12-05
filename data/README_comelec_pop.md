# COMELEC Project of Precincts and turnout statistics (2013–2025)

**Built:** 2026-12-01. Used to check how complete our election-return files are
against COMELEC's own records (paper, Data section; coverage columns of the data
table).

## What the Project of Precincts is

The Project of Precincts (POP) is COMELEC's list of every clustered precinct
established for an election: its 8-digit id, the precincts grouped in it, its
registered voters and its polling place. It is the denominator for "how many
precincts should there be". The id is the same one stored as `CLUSTERED_PRECINCT` in
our `elections/<year>_senators_complete.csv` (ours drops the leading zero), so the
two can be matched precinct by precinct.

## Sources (all on comelec.gov.ph, accessed 2026-12-01)

| year | Project of Precincts | turnout statistics (precincts, registered voters, voters who voted) |
|---|---|---|
| 2013 | **not on the site** | national totals only, in the 1992–2022 comparative statistics PDF: `php-tpls-attachments/2022NLE/Statistics/Comperative_Stats_1992_2002_NLE.pdf` |
| 2016 | HTML table, `?r=2016NLE/ProjectofPrecincts/POP` (page states 92,509 clustered precincts) | per province, `?r=2016NLE/Statistics/VotersTurnout2016NLE` (CSV download on the page) |
| 2019 | one PDF per province, `?r=2019NLE/ProjectofPrecinct2019` | per city/municipality, `?r=2019NLE/Statistics/2019RVVAVmcocfinal` |
| 2022 | one PDF per province + 4 overseas, `?r=2022NLE/ProjectOfPrecincts` | per city/municipality, `?r=2022NLE/Statistics/2022RVVAVmcocfinal` |
| 2025 | one PDF per province + 4 overseas + local absentee, `?r=2025NLE/2025NLEPOP` | xlsx on `?r=2025NLE/Statistics` (`2025_NLE_VotersTurnoutbyCityMun_OFOV_112525.xlsx`) |

The site is a thin shell over static files: page `?r=<route>` is served from
`html-tpls/<route>.html`. A year's list of pages is in its table of contents,
`html-sys-tpls/contents-lists/<n>_toc.html` (n = 61, 4, 53, 59, 69 for 2013, 2016,
2019, 2022, 2025).

## How to rebuild

```
python scripts/pull_comelec_pop.py                # 2019, 2022, 2025: download, parse, compare
python scripts/pull_comelec_pop.py --no-download  # parse + compare from the cached PDFs
python scripts/scrape_2016_pop.py --out data/elections/2016_precinct_geo.csv   # 2016
```

`pull_comelec_pop.py` needs Ghostscript (`gs`). The download is 269 PDFs, about
370 MB, paced at about one request per second (roughly 40 minutes). Everything lands
in `data/comelec_pop/`, which is not committed:

| file | contents |
|---|---|
| `pdf/<year>/`, `txt/<year>/` | the PDFs and their extracted text (cache) |
| `pop_<year>.csv` | one row per clustered precinct: `precinct` (8-digit id), `registered_voters`, `source_file`, `kind` (local / overseas / local absentee) |
| `missing_<year>.csv` | local POP precincts with no returns in our file, and whether the precinct is listed in our file without returns or absent from it |
| `coverage_summary.csv` | the numbers below |

The COMELEC totals in the script's `OFFICIAL` dict (and the 2013 and 2016 rows
below) were read from the statistics pages by hand; the script does not download
those.

## Results (local precincts)

| year | COMELEC clustered precincts | source of that count | ours with returns | % | COMELEC voters who voted | ours | % |
|---|---|---|---|---|---|---|---|
| 2013 | 77,829 | news reports (no COMELEC source found) | 59,679 | 76.7 | 40,214,324 | 31,571,616 | 78.5 |
| 2016 | 92,509 | POP page; equals the sum of the turnout table | 22,986 | 24.8 | 44,549,848 | 11,354,508 | 25.5 |
| 2019 | 85,776 | POP PDFs (the turnout statistics count 85,769) | 85,114 | 99.2 | 46,937,139 | 46,665,678 | 99.4 |
| 2022 | 106,174 | POP PDFs; equals the turnout statistics | 105,033 | 98.9 | 55,290,821 | 54,726,921 | 99.0 |
| 2025 | 93,287 | POP PDFs; equals the turnout statistics | 92,487 | 99.1 | 57,070,411 | 56,692,639 | 99.3 |

"Ours with returns" = rows with a place and at least one senatorial vote, excluding
overseas and local absentee. For 2013 and 2016 "voters who voted" in our files is
the column stored as `information.numberOfRegisteredVoters` (it is mislabelled; see
notebook 01, section 9).

Precinct-by-precinct match with the POP PDFs:

- **2022.** All 105,033 of our local precincts are in the POP, with identical
  registered voters in every one. 1,141 POP precincts are absent from our file
  (Lanao del Sur 294, Pampanga 85, Cebu 80, Sulu 77, Maguindanao 76).
- **2025.** Our file lists exactly the POP's 93,287 local precincts; 800 of them
  have no returns (Lanao del Sur 445, Sulu 71, Maguindanao del Norte 56). The POP
  also has 242 overseas and 100 local absentee precincts.
- **2019.** 85,109 of the 85,776 POP precincts (99.2%) have returns in our file.
  The 665 absent ones are mostly the "special province" file (239: Isabela City
  and Cotabato City), Lanao del Sur 150, Sulu 78, Davao Occidental 54.

## Known gaps and things to check

- **2013** has no POP or precinct-level statistics on the site. The 77,829 is from
  2013 news reports; our workbook itself lists 77,830 rows.
- **2019 POP vs statistics.** The POP PDFs list 85,776 precincts and the turnout
  statistics count 85,769 (7 fewer); not explained. Five precincts in our file are
  not in the POP. (The Ghostscript text of `NCRTHIRDDISTRICT_POP` has stray spaces
  inside about 130 ids, e.g. `75  040221`; the script rejoins them. Without that
  fix the parse comes out 124 short.)
- **2019 "special province".** The 239 Isabela City and Cotabato City precincts are
  not in our file under their ids, but their registered-voter counts all occur among
  the 1,345 rows of our 2019 file that have no geography. They are probably there,
  unlabelled. Not confirmed row by row.
- **2025 registered voters.** 1,926 POP rows parse without a registered-voter count
  (wrapped lines), so use the turnout statistics, not `pop_2025.csv`, for registered
  totals. The precinct ids are complete.
- **2022 totals.** The city/municipality turnout table (65,745,526 registered,
  55,290,821 voted) differs slightly from the comparative-statistics PDF
  (65,831,806 and 55,431,939). The table matches the POP, so it is the one used.
