"""Pull COMELEC's Project of Precincts (POP) for 2019, 2022 and 2025 and compare
it with our election-return files.

The POP is COMELEC's list of every clustered precinct established for an election,
with its registered voters. For 2019, 2022 and 2025 it is published as one PDF per
province (plus overseas and local-absentee lists) on these pages:

    2019  https://comelec.gov.ph/?r=2019NLE/ProjectofPrecinct2019
    2022  https://comelec.gov.ph/?r=2022NLE/ProjectOfPrecincts
    2025  https://comelec.gov.ph/?r=2025NLE/2025NLEPOP

(The site is a thin shell over static files: page ``?r=<route>`` is served from
``html-tpls/<route>.html``, which links the PDFs. The 2016 POP is an HTML table and
is handled by ``scripts/scrape_2016_pop.py``. COMELEC's site has no POP for 2013.)

Every row of a POP PDF has the 8-digit clustered-precinct id, which is the same id
as ``CLUSTERED_PRECINCT`` in our ``<year>_senators_complete.csv`` (ours drops the
leading zero), so the two can be matched precinct by precinct.

Steps (each is cached, so re-runs are fast):

    1. download   PDFs            -> data/comelec_pop/pdf/<year>/
    2. extract    text (Ghostscript ``gs -sDEVICE=txtwrite``)
                                  -> data/comelec_pop/txt/<year>/
    3. parse      one row per clustered precinct
                                  -> data/comelec_pop/pop_<year>.csv
    4. compare    with data/elections/<year>_senators_complete.csv
                                  -> data/comelec_pop/coverage_summary.csv
                                     data/comelec_pop/missing_<year>.csv

Usage:

    python scripts/pull_comelec_pop.py                 # all three years
    python scripts/pull_comelec_pop.py --years 2025    # one year
    python scripts/pull_comelec_pop.py --no-download   # parse + compare from cache

Requires Ghostscript (``gs``) on the PATH. The download is about 370 MB (269 PDFs)
and is paced at roughly one request per second; it takes about 40 minutes.
See ``data/README_comelec_pop.md`` for the results and known gaps.
"""

import argparse
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = REPO_ROOT / "data" / "comelec_pop"
BASE = "https://comelec.gov.ph/"
UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
)

# Page that links the PDFs, and the folder the PDF paths are taken relative to.
INDEX = {
    2019: ("html-tpls/2019NLE/ProjectofPrecinct2019.html", "POP/"),
    2022: ("html-tpls/2022NLE/ProjectOfPrecincts.html", "POP/"),
    2025: ("html-tpls/2025NLE/2025NLEPOP.html", "2025NLEPOP/"),
}

# Column order differs by year. Each pattern captures (id, registered voters) or,
# for 2019, (registered voters, id).
#   2019: ... POLLINGCENTER  REG_VOTER  BALLOT_ID
#   2022: ... PRECINCT_ID  CLUSTER  CLUSTERTOTAL  CLUSTERED_PRECINCTS ...
#   2025: ... CLUSTERED PRECINCT ID  PRECINCTS IN A CLUSTER  CLUSTER TOTAL  POLLING PLACE
ID = re.compile(r"(?<!\d)\d{8}(?!\d)")
# In the 2019 PDFs the text extraction sometimes puts a space inside an id
# ("923 75040 140", "784 75 010046"). The id follows the registered-voter count,
# so rejoin the 8 digits that come after it before matching.
SPLIT_ID_2019 = re.compile(r"(?<![\w,])(\d{1,4})\s+((?:\d {0,2}){8})(?!\d)")
ROW = {
    2019: re.compile(r"(?<![\w,])(\d{1,6})\s+(\d{8})(?!\d)"),
    2022: re.compile(r"(?<!\d)(\d{8})\s+\d{1,4}\s+(\d{1,6})(?![\w,])"),
    2025: re.compile(r"(?<!\d)(\d{8})(?!\d).*?\s{2,}(\d{1,6})\s{2,}"),
}

# PDFs that are not local precincts (file stem prefixes, upper-cased).
NONLOCAL = {
    "overseas": ("OV__", "ASIA_PACIFIC", "AMERICAS", "EUROPE", "MIDEAST_AFRICA"),
    "local absentee": ("LAV__",),
}

# COMELEC's own totals for local precincts, for reference in the summary
# (turnout statistics pages; see data/README_comelec_pop.md for the URLs).
OFFICIAL = {
    2019: dict(precincts=85_769, registered=61_843_771, voted=46_937_139),
    2022: dict(precincts=106_174, registered=65_745_526, voted=55_290_821),
    2025: dict(precincts=93_287, registered=68_431_965, voted=57_070_411),
}

ABSENTEE_REGIONS = ["OV", "OAV", "LAV"]


def fetch(url, dest=None, tries=3):
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=180) as r:
                data = r.read()
            if dest is not None:
                dest.write_bytes(data)
            return data
        except Exception as e:  # noqa: BLE001 - report and retry
            err = e
            time.sleep(5)
    raise RuntimeError(f"failed after {tries} tries: {url} ({err})")


def stem_for(path, rel_root):
    """php-tpls-attachments/2025NLE/2025NLEPOP/CAR/ABRA.pdf -> CAR__ABRA"""
    rel = path.split(rel_root, 1)[1]
    return rel[: -len(".pdf")].replace("/", "__").replace(" ", "_")


def download(year, delay):
    page, rel_root = INDEX[year]
    pdf_dir = OUT_DIR / "pdf" / str(year)
    pdf_dir.mkdir(parents=True, exist_ok=True)
    html = fetch(BASE + page).decode("utf-8", errors="replace")
    paths = sorted(set(re.findall(r'href="(php-tpls-attachments/[^"]+\.pdf)"', html)))
    paths = [p for p in paths if rel_root in p]
    print(f"{year}: {len(paths)} PDFs listed")
    for p in paths:
        dest = pdf_dir / (stem_for(p, rel_root) + ".pdf")
        if dest.exists() and dest.stat().st_size > 0:
            continue
        fetch(BASE + urllib.parse.quote(p), dest)
        time.sleep(delay)
    return len(paths)


def extract(year):
    pdf_dir = OUT_DIR / "pdf" / str(year)
    txt_dir = OUT_DIR / "txt" / str(year)
    txt_dir.mkdir(parents=True, exist_ok=True)
    pdfs = sorted(pdf_dir.glob("*.pdf")) if pdf_dir.exists() else []
    for pdf in pdfs:
        txt = txt_dir / (pdf.stem + ".txt")
        if txt.exists() and txt.stat().st_size > 0:
            continue
        if shutil.which("gs") is None:
            sys.exit("Ghostscript (gs) is needed to read the PDFs")
        subprocess.run(
            ["gs", "-q", "-dNOPAUSE", "-dBATCH", "-sDEVICE=txtwrite",
             f"-sOutputFile={txt}", str(pdf)],
            stderr=subprocess.DEVNULL, check=False,
        )


def kind_of(stem):
    s = stem.upper()
    for kind, prefixes in NONLOCAL.items():
        if s.startswith(prefixes):
            return kind
    return "local"


def parse(year):
    txt_dir = OUT_DIR / "txt" / str(year)
    rows = []
    for txt in sorted(txt_dir.glob("*.txt")):
        for line in txt.read_text(errors="replace").splitlines():
            if year == 2019:
                line = SPLIT_ID_2019.sub(
                    lambda m: f"{m.group(1)} {m.group(2).replace(' ', '')} ", line)
            ids = ID.findall(line)
            if not ids:
                continue
            m = ROW[year].search(line)
            if year == 2019:
                pid, reg = (m.group(2), int(m.group(1))) if m else (ids[-1], None)
            else:
                pid, reg = (m.group(1), int(m.group(2))) if m else (ids[0], None)
            rows.append((pid, reg, txt.stem, kind_of(txt.stem)))
    pop = pd.DataFrame(rows, columns=["precinct", "registered_voters", "source_file", "kind"])
    dup = int(pop["precinct"].duplicated().sum())
    pop = pop.drop_duplicates("precinct")
    pop.to_csv(OUT_DIR / f"pop_{year}.csv", index=False)
    print(f"{year}: parsed {len(pop):,} clustered precincts "
          f"({(pop.kind == 'local').sum():,} local; {dup} duplicate ids dropped; "
          f"{int(pop.registered_voters.isna().sum())} without a registered-voter count)")
    return pop


def load_ours(year):
    r = pd.read_csv(REPO_ROOT / "data" / "elections" / f"{year}_senators_complete.csv",
                    low_memory=False)
    cands = [c for c in r.columns if re.match(r"^\d+\. ", c)]
    r["votes"] = r[cands].sum(axis=1, min_count=1).fillna(0)
    pid = pd.to_numeric(r["CLUSTERED_PRECINCT"], errors="coerce")
    r["precinct"] = pid.astype("Int64").astype(str).str.zfill(8).where(pid.notna())
    return r


def compare(year, pop):
    r = load_ours(year)
    ours = r[r["precinct"].notna() & ~r["REGION"].isin(ABSENTEE_REGIONS)]
    local = pop[pop.kind == "local"]
    m = local.merge(
        ours[["precinct", "votes", "information.numberOfRegisteredVoters",
              "information.numberOfActuallyVoters"]],
        on="precinct", how="left",
    )
    listed = m["votes"].notna()
    got = m["votes"] > 0
    same_reg = (m.loc[listed, "registered_voters"]
                == m.loc[listed, "information.numberOfRegisteredVoters"]).mean()
    extra = ours[~ours["precinct"].isin(set(local["precinct"]))]

    missing = m.loc[~got, ["precinct", "registered_voters", "source_file"]].copy()
    missing["status"] = ["listed in our file, no returns" if x else "absent from our file"
                         for x in listed[~got]]
    missing.to_csv(OUT_DIR / f"missing_{year}.csv", index=False)

    off = OFFICIAL[year]
    has_returns = ours["votes"] > 0
    return {
        "year": year,
        "comelec_precincts_statistics": off["precincts"],
        "pop_local_precincts_parsed": len(local),
        "pop_overseas_precincts": int((pop.kind == "overseas").sum()),
        "pop_local_absentee_precincts": int((pop.kind == "local absentee").sum()),
        "ours_local_with_returns": int(has_returns.sum()),
        "pct_of_comelec_precincts": round(100 * has_returns.sum() / off["precincts"], 2),
        "pop_precincts_with_returns_in_ours": int(got.sum()),
        "pct_of_pop_parsed": round(100 * got.mean(), 2),
        "pop_listed_in_ours_no_returns": int((listed & ~got).sum()),
        "pop_absent_from_ours": int((~listed).sum()),
        "ours_not_in_pop": len(extra),
        "pct_same_registered_voters": round(100 * same_reg, 1),
        "comelec_voters_who_voted": off["voted"],
        "ours_voters_who_voted": int(
            ours.loc[has_returns, "information.numberOfActuallyVoters"].sum()),
        "top_missing_files": "; ".join(
            f"{k} {v}" for k, v in missing["source_file"].value_counts().head(4).items()),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--years", type=int, nargs="+", default=sorted(INDEX))
    ap.add_argument("--no-download", action="store_true",
                    help="use the PDFs/text already under data/comelec_pop/")
    ap.add_argument("--delay", type=float, default=0.7,
                    help="seconds between downloads (default 0.7)")
    args = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    summary = []
    for year in args.years:
        if not args.no_download:
            download(year, args.delay)
        extract(year)
        pop = parse(year)
        summary.append(compare(year, pop))
    s = pd.DataFrame(summary).set_index("year")
    s.to_csv(OUT_DIR / "coverage_summary.csv")
    pd.set_option("display.width", 200)
    print(s.T.to_string())


if __name__ == "__main__":
    main()
