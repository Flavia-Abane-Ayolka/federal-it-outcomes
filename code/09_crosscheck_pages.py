#!/usr/bin/env python3
"""Step 9. Compare our table with the Dashboard's own web pages, project by project.

Plain language: the feeds and the web pages are two separate views of the same record.
This reads the project table on each saved page and checks planned cost and variance.
"""
import gzip, html, json, pathlib, re
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
txt = lambda s: html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s))).strip()


def num(s):
    s = re.sub(r"[^0-9.eE+\-]", "", s)
    try: return float(s)
    except ValueError: return np.nan


def rows(uii):
    h = gzip.open(ROOT / f"data/raw/business_cases/{uii}.html.gz", "rt", errors="replace").read()
    for t in re.findall(r"<table.*?</table>", h, re.S):
        if "Project UID" not in t: continue
        head = [txt(x) for x in re.findall(r"<th.*?</th>", t.split("</thead>")[0], re.S)]
        for r in re.findall(r"<tr.*?</tr>", t.split("</thead>")[-1], re.S):
            c = [txt(x) for x in re.findall(r"<t[dh].*?</t[dh]>", r, re.S)]
            if len(c) == len(head): yield dict(zip(head, c))


def main():
    d = pd.read_csv(ROOT / "data/processed/projects_benchmark.csv", low_memory=False); d = d[d.record_style.eq("current")]
    have = {p.name[:-8] for p in (ROOT / "data/raw/business_cases").glob("*.html.gz")}
    d = d[d.uii.isin(have)]; pg = []
    for u in sorted(d.uii.unique()): pg += [dict(x, uii=u) for x in rows(u)]
    g = pd.DataFrame(pg); col = lambda k: next(c for c in g if c.startswith(k))
    g = g.assign(k=g.uii + "|" + g[col("Project Name")].str.lower(), cost=g[col("Planned Total Cost")].map(num), cv=g[col("Cost Variance")].map(num), sd=g[col("Schedule Variance (Days)")].map(num))
    d = d.assign(k=d.uii + "|" + d.project_name.astype(str).str.replace(r"\s+", " ", regex=True).str.strip().str.lower())
    g1, d1 = g.drop_duplicates("k", keep=False), d.drop_duplicates("k", keep=False); m = d1.merge(g1, on="k")
    r = dict(pages=int(d.uii.nunique()), projects_on_those_pages_in_table=len(d), matched_by_unique_name=len(m),
             planned_cost_agrees=float((abs(m.planned_cost_musd - m.cost) <= .0051 + .001 * m.cost.abs()).mean()),
             cost_variance_agrees=float((abs(m.published_cost_variance_pct - m.cv) <= .51 + .06 * m.cv.abs()).mean()),
             schedule_days_agree=float((abs(m.published_schedule_variance_days - m.sd) <= 1).mean()))
    print(json.dumps(r, indent=1)); (ROOT / "data/processed/crosscheck_pages.json").write_text(json.dumps(r, indent=1))
    bad = m[abs(m.planned_cost_musd - m.cost) > .0051 + .001 * m.cost.abs()]; print(bad[["k", "planned_cost_musd", "cost"]].head().to_string())


if __name__ == "__main__":
    main()
