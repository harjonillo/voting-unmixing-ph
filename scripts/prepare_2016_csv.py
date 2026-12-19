"""Build data/elections/2016_senators_complete.csv from the 2016 NLE transmission feed.

The 2016 source (``results_nle2016_05122016_1545.txt``) is the transparency-server
transmission feed in **long/tidy** form — one pipe-delimited row per
*(precinct, candidate)* reading, no header, all contests mixed together — not the
wide per-precinct table the pipeline expects. This script filters it to the
senatorial contest, pivots long->wide into a precinct x candidate vote matrix, and
maps it onto the schema ``configs/config_2016.ini`` consumes (the same schema as
``2013_senators_complete.csv``). See ``data/README.md`` for the full audit.

Notes on this source:

* **Coverage.** The feed as of 2016-05-12 15:45 (downloaded from NAMFREL's raw-file
  server on 2016-05-28) has 90,357 senator precincts, 89,946 of them local, out of
  92,509 local clustered precincts nationally (~97%). Until 2026-12-18 the
  repo used the election-night release ``results_nle2016_05092016_1950.txt``
  (22,986 precincts, ~25%); this script reads either, they share one format. The
  truncated ``results_nle2016_05122016_1545.csv`` (1,048,576 rows) is a subset of
  both and is not used.
* **No geography.** Rows carry only a numeric precinct id, no region/province/
  municipality names. Pass ``--geo-lookup`` with a CSV keyed by 8-digit precinct id
  (``scripts/scrape_2016_pop.py`` builds it) to join real geography; without it the
  four geography columns are filled with a ``PLACEHOLDER`` sentinel. Precincts the
  lookup lacks are then filled as far as their id allows (see ``fill_unmatched``):
  overseas precincts get REGION ``OV`` (dropped by ``excluded_regions``), and local
  ones get the region, province and city of the lookup rows that share their
  4-digit province+municipality prefix; BARANGAY stays ``PLACEHOLDER``. City names
  the lookup gives by district ("QUEZON CITY, 1ST DISTRICT") are kept as they are:
  the districts are merged into their city after unmixing, where the municipal map
  is joined (``src.geo.join_municipalities``).

Column layout of the source (10 fields, unlabeled):
    1 precinct id (8 digits)         6 ballot position / sequence
    2 contest code (senator=00399009) 7 voters who actually voted
    3 candidate "SURNAME, NAME (PARTY)" 8 per-precinct constant (~total sen. votes)
    4 candidate code                 9 small per-contest integer
    5 votes for this candidate       10 transmission timestamp

    python scripts/prepare_2016_csv.py \
        --src /path/to/results_nle2016_05122016_1545.txt \
        --out data/elections/2016_senators_complete.csv \
        --geo-lookup data/elections/2016_precinct_geo.csv
"""

import argparse
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = REPO_ROOT / "data" / "elections" / "2016_senators_complete.csv"

SENATOR_CONTEST = "00399009"
COLS = ["precinct", "contest", "cand", "ccode", "votes", "pos", "c7", "c8", "c9", "ts"]
GEO_PLACEHOLDER = "PLACEHOLDER"
GEO_COLS = ["REGION", "PROVINCE", "CITY_MUNICIPALITY", "BARANGAY"]

# Precinct ids are province(2) + municipality(2) + cluster(4).
# Province codes 90 to 93 are the overseas posts (Asia, North and Latin America,
# Middle East and Africas, Europe): NAMFREL's per-precinct president file labels
# every one of them region "OAV". "OV" is the label excluded_regions drops.
OVERSEAS_PREFIXES = ("90", "91", "92", "93")
OVERSEAS_REGION = "OV"
# Cities absent from the lookup altogether (COMELEC lists them apart from their
# province). Labels follow the 2013 file; NAMFREL's president file names the same
# cities for these ids.
PREFIX4_OVERRIDES = {
    "0701": ("ARMM", "BASILAN", "ISABELA CITY"),
    "3804": ("ARMM", "MAGUINDANAO", "COTABATO CITY"),
}


def read_senator_rows(src: Path, chunksize: int = 500_000) -> pd.DataFrame:
    """Stream the pipe-delimited feed, keeping only senator-contest rows.

    Read in chunks (the raw file is ~390 MB / ~5M rows) so memory stays bounded;
    precinct ids are kept as zero-padded 8-char strings (the older CSV export
    stored them as integers, dropping leading zeros — we keep the padded form).
    """
    keep = []
    reader = pd.read_csv(
        src,
        sep="|",
        header=None,
        names=COLS,
        dtype=str,
        na_filter=False,
        chunksize=chunksize,
        quoting=3,  # csv.QUOTE_NONE
    )
    for chunk in reader:
        keep.append(chunk[chunk["contest"] == SENATOR_CONTEST])
    df = pd.concat(keep, ignore_index=True)
    df["precinct"] = df["precinct"].str.zfill(8)
    df["votes"] = pd.to_numeric(df["votes"], errors="coerce")
    bad = df["votes"].isna().sum()
    if bad:
        print(f"warning: dropping {bad} rows with non-numeric votes")
        df = df.dropna(subset=["votes"])
    return df


def fill_unmatched(out_df: pd.DataFrame, geo: pd.DataFrame) -> None:
    """Fill geography, in place, for precincts the lookup does not list.

    The lookup misses ids in a few large cities (their 2016 cluster numbers run
    past the ones it could key) and all overseas precincts. The first four digits
    of an id still identify the city, so a missing local precinct takes the region,
    province and city of the lookup rows sharing that prefix. Where the lookup
    names a city both whole and by district, the whole-city rows (the ones not
    from the 2016 Project of Precincts) are used. BARANGAY stays PLACEHOLDER.
    """
    miss = out_df.index[out_df["REGION"] == GEO_PLACEHOLDER]
    if not len(miss):
        return
    cols = GEO_COLS[:3]
    g = geo.assign(p4=geo.index.str[:4])
    table = dict(PREFIX4_OVERRIDES)
    for p4, rows in g[g["p4"].isin(set(miss.str[:4]))].groupby("p4"):
        if "source" in rows and (rows["source"] != "pop2016").any():
            rows = rows[rows["source"] != "pop2016"]
        triples = rows[cols].drop_duplicates()
        if len(triples) == 1:
            table.setdefault(p4, tuple(triples.iloc[0]))
    n_ov = n_city = 0
    for pid in miss:
        if pid[:2] in OVERSEAS_PREFIXES:
            out_df.loc[pid, "REGION"] = OVERSEAS_REGION
            n_ov += 1
        elif pid[:4] in table:
            out_df.loc[pid, cols] = table[pid[:4]]
            n_city += 1
    left = (out_df["REGION"] == GEO_PLACEHOLDER).sum()
    print(
        f"unmatched precincts: {n_ov:,} overseas -> REGION {OVERSEAS_REGION}, "
        f"{n_city:,} filled to city level by id prefix, {left:,} left as placeholder"
    )


def build(src: Path, out: Path, geo_lookup: Path | None = None) -> None:
    df = read_senator_rows(src)
    if df.duplicated(["precinct", "cand"]).any():
        raise ValueError("repeated (precinct, candidate) readings: summing would double-count")

    # long -> wide: one row per precinct, one column per candidate.
    wide = df.pivot_table(
        index="precinct", columns="cand", values="votes", aggfunc="sum", fill_value=0
    ).astype(int)
    cand = list(wide.columns)
    print(f"pivoted: {wide.shape[0]:,} precincts x {len(cand)} candidates")

    # Col 7, constant within a precinct (take the first reading), is the number
    # of voters who actually voted, not registered voters: it equals the voter
    # count of the presidential returns in every precinct (notebook 01, section
    # 7). It is the denominator of the per-ballot (actual_voters) runs.
    rv = df.groupby("precinct")["c7"].first()
    rv = pd.to_numeric(rv, errors="coerce").fillna(0).astype(int)

    out_df = pd.DataFrame(index=wide.index)
    if geo_lookup is not None:
        geo = pd.read_csv(geo_lookup, dtype=str).set_index("precinct")
        geo.index = geo.index.str.zfill(8)
        for c in GEO_COLS:
            out_df[c] = geo[c].reindex(out_df.index).fillna(GEO_PLACEHOLDER)
        matched = (out_df["REGION"] != GEO_PLACEHOLDER).sum()
        print(f"geography joined: {matched:,}/{len(out_df):,} precincts matched")
        fill_unmatched(out_df, geo)
    else:
        # No geography available. Fill placeholders so preprocess (which requires a
        # REGION column and drops excluded_regions) runs; maps stay degenerate.
        for c in GEO_COLS:
            out_df[c] = GEO_PLACEHOLDER

    out_df["CLUSTERED_PRECINCT"] = wide.index
    out_df["information.numberOfActuallyVoters"] = rv.reindex(out_df.index).values

    # Prefix each candidate header with "N. " so preprocessing.candidate_label
    # (which strips up to the first ".") keeps names that contain a period.
    for i, c in enumerate(cand, 1):
        out_df[f"{i}. {c}"] = wide[c].values

    if out_df.isna().to_numpy().sum():
        raise ValueError("NaN left in output — load_complete would drop those rows")

    out.parent.mkdir(parents=True, exist_ok=True)
    out_df.reset_index(drop=True).to_csv(out, index=False)
    print(
        f"wrote {out}  ({out_df.shape[0]:,} precincts x {len(cand)} candidates, "
        f"sen_col_start=6)"
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--src",
        required=True,
        type=Path,
        help="path to results_nle2016_05122016_1545.txt",
    )
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument(
        "--geo-lookup",
        type=Path,
        default=None,
        help="optional CSV keyed by 8-digit 'precinct' id with columns "
        "REGION, PROVINCE, CITY_MUNICIPALITY, BARANGAY",
    )
    args = ap.parse_args()
    build(args.src, args.out, args.geo_lookup)


if __name__ == "__main__":
    main()
