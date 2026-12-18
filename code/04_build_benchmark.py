#!/usr/bin/env python3
"""Step 4. Build the project-level benchmark table from the raw feeds.

Plain language: one row per finished project. For each we work out how far the final
cost and finish date were from the plan on file, find the risk rating its agency had
given BEFORE the project started, and place it in a comparison group (a "reference
class"). Odd records are flagged and kept, never silently deleted.

Writes data/processed/*.csv and qa_report.txt.
"""
import glob, gzip, json, pathlib, zipfile
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "data/processed"; OUT.mkdir(parents=True, exist_ok=True)
SIZE_EDGES, SIZE_LABELS = [0, 1, 5, 20, np.inf], ["under $1M", "$1M to $5M", "$5M to $20M", "$20M and over"]
PRE_DELIVERY_DAYS = 90
TYPES = {"Major IT Investments": "Major", "Standard IT Investments": "Standard", "Non-major IT Investments": "Non-major"}
QA = []


def say(*a):
    s = " ".join(str(x) for x in a); QA.append(s); print(s)


def feed(name, **k):
    return pd.read_csv(sorted(glob.glob(str(ROOT / f"data/raw/feeds/itdb_{name}_2*.csv")))[-1], low_memory=False, **k)


def build_projects():
    p = feed("projects")
    say("Projects feed rows:", len(p))
    d = p[p.actualEndDate.notna()].copy()
    say("With an actual completion date (finished projects):", len(d))
    ren = {"currentUII": "uii", "investmentName": "investment_name", "agencyName": "agency", "projectName": "project_name",
           "agencyProjectId": "record_id", "projectId": "project_id", "projectStatus": "status_as_published",
           "softwareProject": "software_project", "plannedCost": "planned_cost_musd", "actualCost": "actual_cost_musd",
           "scheduleVariance(days)": "published_schedule_variance_days", "scheduleVariance(%)": "published_schedule_variance_pct",
           "costVariance($M)": "published_cost_variance_musd", "costVariance(%)": "published_cost_variance_pct",
           "updatedTime": "record_updated"}
    d = d.rename(columns=ren)
    d["investment_type"] = d.investmentType.map(TYPES)
    for a, b in {"plannedStartDate": "planned_start", "actualStartDate": "actual_start", "plannedEndDate": "planned_end",
                 "actualEndDate": "actual_end"}.items():
        d[b] = pd.to_datetime(d[a], errors="coerce")
    d["record_updated"] = pd.to_datetime(d.record_updated)
    # "Complete" (not "Completed") is an older record style with no plan on file.
    d["record_style"] = np.where(d.status_as_published.eq("Complete"), "legacy (no plan on file)", "current")
    # Positive = over budget / late. (The Dashboard publishes the opposite sign.)
    ok = (d.planned_cost_musd > 0) & (d.actual_cost_musd > 0)
    d["cost_overrun_pct"] = np.where(ok, (d.actual_cost_musd / d.planned_cost_musd - 1) * 100, np.nan)
    d["slip_days"] = (d.actual_end - d.planned_end).dt.days
    d["planned_days"] = (d.planned_end - d.planned_start).dt.days
    d["schedule_slip_pct"] = np.where(d.planned_days > 0, d.slip_days / d.planned_days * 100, np.nan)
    ratio = d.actual_cost_musd / d.planned_cost_musd
    d["flag_suspected_unit_error"] = ok & ((ratio >= 100) | (ratio <= .01) | (d.planned_cost_musd > 10000))
    d["flag_end_after_last_update"] = d.actual_end > d.record_updated
    d["flag_no_usable_cost"] = ~ok
    d["flag_actual_equals_plan"] = ok & np.isclose(d.actual_cost_musd, d.planned_cost_musd, atol=1e-6) & d.slip_days.eq(0)
    key = ["uii", "project_name", "planned_cost_musd", "actual_cost_musd", "planned_start", "planned_end", "actual_end"]
    d["flag_possible_duplicate"] = d.duplicated(key) & d.record_style.eq("current")
    d["in_cost_benchmark"] = d.record_style.eq("current") & ok & ~d.flag_suspected_unit_error & ~d.flag_possible_duplicate
    d["in_schedule_benchmark"] = d.record_style.eq("current") & (d.planned_days > 0) & ~d.flag_possible_duplicate
    t = lambda s, cut, keep: np.where(keep, (s >= cut - 1e-9).astype(float), np.nan)
    d["cost_overrun_10"] = t(d.cost_overrun_pct, 10, d.in_cost_benchmark)
    d["cost_overrun_30"] = t(d.cost_overrun_pct, 30, d.in_cost_benchmark)
    d["schedule_slip_10"] = t(d.schedule_slip_pct, 10, d.in_schedule_benchmark)
    d["schedule_slip_30"] = t(d.schedule_slip_pct, 30, d.in_schedule_benchmark)
    d["size_band"] = pd.cut(d.planned_cost_musd.where(ok), SIZE_EDGES, right=False, labels=SIZE_LABELS)
    for c in ["record_style", "status_as_published", "investment_type"]:
        say(f"  finished projects by {c}:", d[c].value_counts(dropna=False).to_dict())
    for c in [x for x in d if x.startswith("flag_") or x.startswith("in_")]:
        say(f"  {c}:", int(d[c].sum()))
    # check our arithmetic against the Dashboard's own published variances
    b = d[d.in_cost_benchmark]
    say("Cost overrun recomputed vs published (opposite sign), share agreeing within 0.1 point:",
        round((abs(b.cost_overrun_pct + b.published_cost_variance_pct) < .1).mean(), 4), "of", len(b))
    b = d[d.in_schedule_benchmark]
    say("Slip days recomputed vs published, share agreeing within 1 day:",
        round((abs(b.slip_days + b.published_schedule_variance_days) <= 1).mean(), 4), "of", len(b))
    return d


def link_ratings(d):
    c = feed("cio_evaluation_history")
    c["rated"] = pd.to_datetime(c.ratedDate); c["rating"] = c.cioRating.str[0].astype(int)
    c = c.sort_values(["rated", "updatedTime"], kind="stable").drop_duplicates(["currentUII", "rated"], keep="last")
    say("CIO ratings (one per investment per day):", len(c), "investments:", c.currentUII.nunique())
    r = c[["currentUII", "rated", "rating"]].rename(columns={"currentUII": "uii"}).sort_values("rated")
    def asof(when, name):
        x = d[["record_id", "uii"]].assign(when=when.astype("datetime64[ns]")).sort_values("when")
        m = pd.merge_asof(x, r.assign(rated=r.rated.astype("datetime64[ns]")), left_on="when", right_on="rated", by="uii", direction="backward")
        return m.set_index("record_id")[["rating", "rated"]].rename(columns={"rating": name, "rated": name + "_date"})
    d = d.join(asof(d.actual_start, "rating_at_start"), on="record_id")
    d = d.join(asof(d.actual_end - pd.Timedelta(days=PRE_DELIVERY_DAYS), "rating_before_delivery"), on="record_id")
    g = {u: x for u, x in r.groupby("uii")}
    pat_r, pat_p = r"re-?\s?baselin", r"replan"
    c["mentions_rebaseline"] = c.comment.str.contains(pat_r, case=False, na=False)
    c["mentions_replan"] = c.comment.str.contains(pat_p, case=False, na=False)
    men = {u: x.rated.values for u, x in c[c.mentions_rebaseline].groupby("currentUII")}
    cnt, nm = [], []
    for u, s, e in zip(d.uii, d.actual_start, d.actual_end):
        x = g.get(u); cnt.append(0 if x is None else int(x.rated.between(s, e).sum()))
        nm.append(int(sum((v >= np.datetime64(s)) & (v <= np.datetime64(e)) for v in men.get(u, []))))
    d["ratings_during_project"], d["rating_comments_mentioning_rebaseline_during_project"] = cnt, nm
    for k in ("rating_at_start", "rating_before_delivery"):
        say(f"  finished projects with {k}:", int(d[k].notna().sum()), "| in cost benchmark:", int((d[k].notna() & d.in_cost_benchmark).sum()))
    say("Rating comments mentioning a rebaseline:", int(c.mentions_rebaseline.sum()), "across", c[c.mentions_rebaseline].currentUII.nunique(), "investments")
    h = c.rename(columns={"currentUII": "uii", "agencyName": "agency", "investmentName": "investment_name"})
    h["investment_type"] = h.investmentType.map(TYPES).fillna(h.investmentType)
    h[["uii", "agency", "investment_name", "investment_type", "ratedDate", "rating", "mentions_rebaseline", "mentions_replan"]].rename(
        columns={"ratedDate": "rated_date"}).sort_values(["uii", "rated_date"]).to_csv(OUT / "rating_history.csv", index=False)
    m = h[h.mentions_rebaseline | h.mentions_replan].copy()
    m["comment"] = m.comment.str.replace(r"\s+", " ", regex=True)
    m[["uii", "agency", "investment_name", "ratedDate", "rating", "mentions_rebaseline", "mentions_replan", "comment"]].rename(
        columns={"ratedDate": "rated_date"}).sort_values(["uii", "rated_date"]).to_csv(OUT / "rebaseline_mentions.csv", index=False)
    return d


def link_awards(d):
    fs = sorted(glob.glob(str(ROOT / "data/raw/usaspending/*.json.gz")))
    if not fs: say("USAspending not fetched; skipped"); return d
    rec, asked = [], set()
    for f in fs:
        j = json.loads(gzip.open(f).read()); asked |= set(j["asked"])
        rec += [dict(x, kind=pathlib.Path(f).name.split("_")[0]) for x in j["results"]]
    a = pd.DataFrame(rec).drop_duplicates("generated_internal_id")
    a["piid"] = a["Award ID"].str.strip().str.upper()
    a["parent"] = a.generated_internal_id.str.split("_").str[4].where(a.kind.eq("contracts")).str.upper()
    k = feed("contracts_report", dtype=str)
    k = k[k.currentUII.isin(d.uii)].copy()
    k["piid"], k["ref"] = k.contractPIID.str.strip().str.upper(), k.referencePIID.str.strip().str.upper()
    k = k[k.piid.notna()].drop_duplicates(["currentUII", "piid", "ref"])
    by = {p: x for p, x in a.groupby("piid")}
    rows = []
    for u, p, ref in zip(k.currentUII, k.piid, k.ref):
        x = by.get(p); st, hit = "not found", None
        if x is not None:
            y = x[x.parent.eq(ref)] if isinstance(ref, str) else x.iloc[0:0]
            if len(y) == 1: st, hit = "matched on contract and vehicle number", y.iloc[0]
            elif len(x) == 1: st, hit = "matched on contract number (only one exists)", x.iloc[0]
            else: st = "ambiguous (several awards share this number)"
        rows.append(dict(uii=u, contract_piid=p, reference_piid=ref, match_status=st, **({} if hit is None else dict(
            usaspending_award_id=hit.generated_internal_id, award_kind=hit.kind, recipient=hit["Recipient Name"],
            award_amount_usd=hit["Award Amount"], award_start=hit["Start Date"], award_end=hit["End Date"],
            awarding_agency=hit["Awarding Agency"]))))
    L = pd.DataFrame(rows); L.to_csv(OUT / "investment_awards.csv", index=False)
    say("Contract links (investment x contract):", len(L), L.match_status.value_counts().to_dict())
    say("  match rate:", round(L.match_status.str.startswith("matched").mean(), 4))
    m = L[L.match_status.str.startswith("matched") & L.award_kind.eq("contracts")].drop_duplicates(["uii", "usaspending_award_id"])
    g = m.groupby("uii").agg(investment_awards_matched=("usaspending_award_id", "size"),
                             investment_award_total_musd=("award_amount_usd", lambda s: s.sum() / 1e6),
                             investment_suppliers=("recipient", "nunique"))
    n = L.groupby("uii").size().rename("investment_contracts_listed")
    d = d.join(n, on="uii").join(g, on="uii")
    say("  finished projects whose investment has at least one matched award:", int(d.investment_awards_matched.notna().sum()), "of", len(d))
    return d


def removed_projects():
    """Which projects were in GSA's July 2026 copy but are gone from the Dashboard now?"""
    z = ROOT / "data/raw/gsa_github_snapshots/2026-07-21/ITDB_Data_Feeds.zip"
    j = pd.read_csv(zipfile.ZipFile(z).open("Projects.csv"), low_memory=False, encoding_errors="replace")
    o = j[~j.agencyProjectId.isin(feed("projects").agencyProjectId)]
    say("Projects in the July 2026 official copy:", len(j), "| no longer on the Dashboard:", len(o), o.projectStatus.fillna("blank").value_counts().to_dict())
    o.sort_values(["currentUII", "agencyProjectId"]).to_csv(OUT / "projects_removed_since_july_2026.csv", index=False)


def wilson(k, n, deff=1.0, z=1.959964):
    if n == 0: return np.nan, np.nan
    m = n / deff; p = k / n; den = 1 + z * z / m
    mid = (p + z * z / (2 * m)) / den; half = z * np.sqrt(p * (1 - p) / m + z * z / (4 * m * m)) / den
    return max(0, mid - half), min(1, mid + half)


def deff(y, g):
    """How much clustering inside investments inflates the uncertainty (never below 1)."""
    n, p = len(y), y.mean()
    if n < 2 or p in (0, 1): return 1.0
    e = (y - p).groupby(g).sum(); G = len(e)
    if G < 2: return float(n)
    return max(1.0, (e ** 2).sum() * G / (G - 1) / (n * p * (1 - p)))


def classes(d, by, name):
    c, s = d[d.in_cost_benchmark], d[d.in_schedule_benchmark]
    s = s[s.size_band.notna()] if "size_band" in by else s
    rows = []
    for k, x in c.groupby(by, observed=True):
        k = k if isinstance(k, tuple) else (k,)
        y = s[np.logical_and.reduce([s[b].astype(str).eq(str(v)) for b, v in zip(by, k)])]
        o = x.cost_overrun_pct; n = len(x); r = dict(zip(by, k))
        lo, hi = wilson(x.cost_overrun_10.sum(), n, deff(x.cost_overrun_10, x.uii))
        l2, h2 = wilson(y.schedule_slip_10.sum(), len(y), deff(y.schedule_slip_10, y.uii))
        r.update(projects=n, investments=x.uii.nunique(), median_planned_cost_musd=x.planned_cost_musd.median(),
                 share_cost_overrun_10=x.cost_overrun_10.mean(), cost_ci_low=lo, cost_ci_high=hi,
                 share_cost_overrun_30=x.cost_overrun_30.mean(), cost_overrun_p50=o.quantile(.5), cost_overrun_p80=o.quantile(.8),
                 cost_overrun_p90=o.quantile(.9), cost_overrun_p95=o.quantile(.95), schedule_projects=len(y),
                 share_schedule_slip_10=y.schedule_slip_10.mean(), schedule_ci_low=l2, schedule_ci_high=h2,
                 schedule_slip_pct_p80=y.schedule_slip_pct.quantile(.8), schedule_slip_pct_p90=y.schedule_slip_pct.quantile(.9),
                 share_actual_exactly_equals_plan=x.flag_actual_equals_plan.mean(),
                 usable="yes" if n >= 30 and x.uii.nunique() >= 10 else "thin: use the wider class")
        rows.append(r)
    t = pd.DataFrame(rows).round(4); t.to_csv(OUT / name, index=False); return t


def main():
    d = link_awards(link_ratings(build_projects()))
    keep = """record_id project_id uii investment_name agency investment_type project_name software_project status_as_published record_style
      planned_start actual_start planned_end actual_end planned_days slip_days schedule_slip_pct planned_cost_musd actual_cost_musd cost_overrun_pct
      size_band cost_overrun_10 cost_overrun_30 schedule_slip_10 schedule_slip_30 rating_at_start rating_at_start_date rating_before_delivery
      rating_before_delivery_date ratings_during_project rating_comments_mentioning_rebaseline_during_project investment_contracts_listed
      investment_awards_matched investment_award_total_musd investment_suppliers published_cost_variance_musd published_cost_variance_pct published_schedule_variance_days
      published_schedule_variance_pct record_updated in_cost_benchmark in_schedule_benchmark flag_actual_equals_plan flag_suspected_unit_error
      flag_end_after_last_update flag_no_usable_cost flag_possible_duplicate""".split()
    d = d[keep].sort_values(["uii", "record_id"])
    assert d.record_id.is_unique
    num = d.select_dtypes("float").columns; d[num] = d[num].round(6)
    d.to_csv(OUT / "projects_benchmark.csv", index=False)
    classes(d, ["investment_type", "size_band"], "reference_classes_type_size.csv")
    classes(d[d.agency.ne("Department of Agriculture")], ["investment_type", "size_band"], "reference_classes_type_size_without_agriculture.csv")
    classes(d, ["investment_type"], "reference_classes_type.csv"); classes(d, ["size_band"], "reference_classes_size.csv")
    classes(d, ["agency"], "reference_classes_agency.csv")
    removed_projects()
    say("Benchmark rows:", len(d), "| cost:", int(d.in_cost_benchmark.sum()), "| schedule:", int(d.in_schedule_benchmark.sum()))
    (OUT / "qa_report.txt").write_text("QA report. Written by code/04_build_benchmark.py. It lists the counts and checks at each stage.\n\n" + "\n".join(QA) + "\n")


if __name__ == "__main__":
    main()
