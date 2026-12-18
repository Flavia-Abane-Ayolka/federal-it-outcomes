#!/usr/bin/env python3
"""Step 7. Check the archive and pack the two release files for Zenodo.

Plain language: it confirms that every saved file still has the fingerprint written down
when it was downloaded, that the CSV and JSON copies of each feed hold the same number
of rows, and then makes one zip for the Archive and one for the Benchmark.
"""
import csv, glob, gzip, hashlib, json, pathlib, zipfile
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]; R = ROOT / "data/raw"; REL = ROOT / "release"; REL.mkdir(exist_ok=True)
sha = lambda b: hashlib.sha256(b).hexdigest()


def main():
    log = pd.read_csv(R / "PROVENANCE.csv").drop_duplicates("file", keep="last"); out = []; bad = []
    for feed, g in log.groupby("feed", sort=False):
        n = {}
        for f, h in zip(g.file, g.sha256):
            if sha((ROOT / f).read_bytes()) != h: bad.append(f)
            if f.endswith("csv"): n["csv"] = len(pd.read_csv(ROOT / f, low_memory=False))
            else:
                j = json.load(open(ROOT / f)); ls = []
                def walk(x):
                    if isinstance(x, list): ls.append(len(x))
                    elif isinstance(x, dict): [walk(v) for v in x.values()]
                walk(j); n["json"] = max(ls)
        out.append((feed, n["csv"], n["json"])); print(feed, n)
        if n["csv"] != n["json"]: bad.append(feed + ": CSV and JSON row counts differ")
    b = pd.read_csv(R / "PROVENANCE_business_cases.csv"); good = b[b.sha256.notna()].drop_duplicates("uii", keep="last")
    for u, h in zip(good.uii, good.sha256):
        if sha(gzip.decompress((R / f"business_cases/{u}.html.gz").read_bytes())) != h: bad.append(u)
    miss = sorted(set(b.uii) - set(good.uii))
    m = ["Archive check. Written by code/07_package_archive.py.", "", "feed,rows_csv,rows_json"] + [f"{a},{x},{y}" for a, x, y in out]
    m += ["", f"business case pages saved: {len(good)}; pages the site would not serve: {len(miss)} {miss}", f"fingerprint or row-count problems: {len(bad)} {bad}"]
    (R / "ARCHIVE_CHECK.txt").write_text("\n".join(m) + "\n"); print("\n".join(m[-2:]))
    assert not bad, bad
    common = ["LICENSE", "AUTHORS.json", "CITATION.cff", "docs/GLOSSARY.md"]
    raw = [f for f in sorted(R.rglob("*")) if f.is_file()]
    A = [(f, f"federal-it-archive/{f.relative_to(R)}") for f in raw] + [(ROOT / "docs/ARCHIVE_README.md", "federal-it-archive/README.md")] + [(ROOT / c, f"federal-it-archive/{pathlib.Path(c).name}") for c in common if c != "CITATION.cff"] + [(f, f"federal-it-archive/code/{f.name}") for f in sorted((ROOT / "code").glob("0[12]*.py"))]
    skip = ("data/raw/feeds", "data/raw/business_cases", "data/raw/gsa_github_snapshots", "release", "__pycache__", ".git")
    Bf = [(f, f"federal-it-benchmark/{f.relative_to(ROOT)}") for f in sorted(ROOT.rglob("*")) if f.is_file() and not any(str(f.relative_to(ROOT)).startswith(s) or s in f.parts for s in skip)]
    for name, files in (("federal-it-archive-2026-12-17.zip", A), ("federal-it-benchmark-v0.1.zip", Bf)):
        with zipfile.ZipFile(REL / name, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for f, a in files: z.write(f, a)
        raw_b = (REL / name).stat().st_size; print(name, len(files), "files", round(raw_b / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
