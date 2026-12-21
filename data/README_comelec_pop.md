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
| 2013 | **no 2013 POP on the site** | national totals only. The site has no precinct-level 2013 statistics; the 2013 figures are in the 1992–2022 comparative statistics PDF, which COMELEC files under the 2022 election: `php-tpls-attachments/2022NLE/Statistics/Comperative_Stats_1992_2002_NLE.pdf` (the "2002" and the spelling are COMELEC's file name) |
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
| 2013 | 77,829 | GMA News, 23 May 2013 (quoted under Known gaps); no COMELEC source found | 59,679 | 76.7 | 40,214,324 | 31,571,616 | 78.5 |
| 2016 | 92,509 | POP page; equals the sum of the turnout table | 89,945 | 97.2 | 44,549,848 | 43,465,830 | 97.6 |
| 2019 | 85,776 | POP PDFs (the turnout statistics count 85,769) | 85,114 | 99.2 | 46,937,139 | 46,665,678 | 99.4 |
| 2022 | 106,174 | POP PDFs; equals the turnout statistics | 105,033 | 98.9 | 55,290,821 | 54,726,921 | 99.0 |
| 2025 | 93,287 | POP PDFs; equals the turnout statistics | 92,487 | 99.1 | 57,070,411 | 56,692,639 | 99.3 |

"Ours with returns" = rows with a place and at least one senatorial vote, excluding
overseas and local absentee. For 2013 and 2016 "voters who voted" in our files is
the single voter-count column, `information.numberOfActuallyVoters` (the 2013
workbook heads it "Total Registered Voters"; see "The voter-count column" in
`data/README.md`).

**2016 by province.** The 2016 POP has no usable precinct ids for a
precinct-by-precinct match in the district-split cities, so the 2016 gap is located
by province instead, against the turnout table
(`?r=2016NLE/Statistics/VotersTurnout2016NLE`, posted 17 October 2016; one row per
province and one for Metro Manila). The table is saved as
`data/elections/2016_comelec_turnout_by_province.csv` (committed; columns `region`,
`province`, `clustered_precincts`, `registered_voters`, `voters_who_voted`; 82 rows
summing to 92,509 / 54,363,844 / 44,549,848; copied from the page on 2026-12-19,
with `C E B U` written as `CEBU` and the region names shortened to ours). Of the
2,564 missing precincts, 752 are in ARMM (20.1% of its precincts) and 392 in Caraga
(14.7%); twelve provinces are complete, and in those our voter count sums to
COMELEC's exactly. Notebook 01, section 7.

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
  a news report: "There was one PCOS machine for every clustered precinct. The
  Comelec has reclustered 77,829 precincts, each accommodating 600 to 1,000 voters,
  in the last elections." ([GMA News, 23 May 2013](https://www.gmanetwork.com/news/topstories/nation/309756/18-000-pcos-machines-suffered-transmission-woes-brillantes/story/))
  Our workbook lists 77,830 rows with 77,829 distinct precinct codes, so it agrees.
- **2013, a second total (resolved 2026-12-19).** The unofficial count used a larger
  total: "59,528 of 78,166 ERs" ([GMA News, 16 May 2013](https://www.gmanetwork.com/news/topstories/nation/308678/ppcrv-asks-comelec-for-manually-uploaded-data/story/)).
  The 337 extra are overseas precincts. NAMFREL's "Parallel Count (National)" table
  (`http://www.elections.org.ph/2013/results/National_counts.pdf`, [archived 7 June 2016](https://web.archive.org/web/20160607112122/http://www.elections.org.ph/2013/results/National_counts.pdf)) has a row "Total # Precincts" with 78,166
  nationally, one column per region and an "Overseas" column of 337. Its 17
  regional counts are identical to the number of distinct precinct codes per region
  in our workbook (sum 77,829), and its overseas column shows 0 precincts reported.
  So 77,829 is the local total and the right denominator for our file, which has no
  overseas rows. Two reports that call the larger total local are loose wording:
  "78,168 PCOS machines, equivalent to the number of clustered precincts in the
  country" ([Philstar, 6 Apr 2013](https://www.philstar.com/headlines/2013/04/06/927495/comelec-poll-preparations-almost-complete))
  and "results from 78,166 local precincts"
  ([Philstar opinion column, 3 Jul 2013](https://www.philstar.com/opinion/2013/07/03/960989/more-votes-voters-pasay-pre-empting-comelecs-alibi)).
  The two-precinct difference in the first (78,168) is not explained.
- **2016, larger totals in the news (partly resolved 2026-12-19).** Reports of the
  unofficial count use 93,754 (Rappler, 18 May 2016) and 94,276 (Inquirer, 19 May
  2016) clustered precincts, against our 92,509. The 93,754 is COMELEC's "ERs
  Expected" on its results site, under the header "Global", on a site that lists
  overseas voting as a region; so it is most likely 92,509 local plus 1,245
  overseas precincts. That is an inference: no source gives the breakdown and no
  official count of 2016 overseas precincts was found. Our file has 411 overseas
  precincts whose numbering runs up to a total of 1,176 over 17 posts, which fits.
  Nothing found explains the 94,276. Quotes and links: notebook 01, section 7.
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
