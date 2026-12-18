#!/usr/bin/env python3
"""Step 2. Save the public Business Case page of every investment that is major or has a project.

Plain language: the feeds leave out some things the Dashboard shows on its web pages
(for example the date an investment was first submitted). This script keeps a compressed
copy of each page. It is polite: three pages at a time. Safe to re-run; it resumes.
"""
import concurrent.futures as cf, csv, datetime as dt, glob, gzip, hashlib, pathlib, sys, time
import pandas as pd, requests

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "data/raw/business_cases"; OUT.mkdir(parents=True, exist_ok=True)
LOG = ROOT / "data/raw/PROVENANCE_business_cases.csv"
UA = {"User-Agent": "FederalITOutcomesArchive/0.1 (public-data research archive; ayolkaflavia@gmail.com)"}


def targets():
    pf = pd.read_csv(sorted(glob.glob(str(ROOT / "data/raw/feeds/itdb_it_portfolio_2*.csv")))[-1], low_memory=False)
    pj = pd.read_csv(sorted(glob.glob(str(ROOT / "data/raw/feeds/itdb_projects_2*.csv")))[-1], low_memory=False)
    major = pf[pf.typeOfInvestment.astype(str).str.contains("^(?:01|1)\\b|^Major", regex=True)].currentUII
    return sorted(set(major) | set(pj.currentUII))


def get(uii):
    url = f"https://www.itdashboard.gov/investment-business-case/{uii}"
    st, err = None, ""
    for k in range(3):
        try:
            r = requests.get(url, headers=UA, timeout=120); st = r.status_code
            if st == 200 and "</html>" in r.text[-200:] and uii in r.text:
                b = r.content
                (OUT / f"{uii}.html.gz").write_bytes(gzip.compress(b, 9, mtime=0))
                return [uii, url, dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), st, len(b), hashlib.sha256(b).hexdigest(), ""]
            err = "not a complete business case page"
            if st in (403, 404): break
        except requests.RequestException as e:
            err = type(e).__name__
        time.sleep(4 * (k + 1))
    return [uii, url, dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), st, 0, "", err]


def main():
    t = targets(); todo = [u for u in t if not (OUT / f"{u}.html.gz").exists()]
    print(len(t), "targets,", len(todo), "to fetch", flush=True)
    new = not LOG.exists()
    with open(LOG, "a", newline="") as f, cf.ThreadPoolExecutor(3) as ex:
        w = csv.writer(f)
        if new: w.writerow("uii source_url fetched_utc http_status bytes sha256 error".split())
        for n, row in enumerate(ex.map(get, todo), 1):
            w.writerow(row); f.flush()
            if n % 50 == 0 or row[-1]: print(n, row[0], row[3], row[-1], flush=True)


if __name__ == "__main__":
    main()
