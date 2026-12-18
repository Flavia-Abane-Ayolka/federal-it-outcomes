#!/usr/bin/env python3
"""Step 5. Test whether the agency's own risk rating predicted the project's outcome.

Plain language: we use only ratings given BEFORE the result was known. We compare how
often projects overran under each rating, then ask how well the rating ranks projects
(AUC: 0.50 is a coin flip, 1.00 is perfect). Projects in one investment share a rating,
so all uncertainty ranges are computed by resampling whole investments, not projects.

Primary test, fixed before this script was first run: rating in force on the project's
start date, against a cost overrun of 10% or more. Everything else is secondary.
Writes paper/stats.json, the only source for numbers quoted in any document.
"""
import json, pathlib, warnings
import numpy as np, pandas as pd, statsmodels.api as sm, statsmodels.formula.api as smf
from scipy.stats import rankdata
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import make_column_transformer

ROOT = pathlib.Path(__file__).resolve().parents[1]
P = ROOT / "data/processed"; B = 2000; SEED = 20261217
S = {}


def auc(y, risk):
    n1 = y.sum(); n0 = len(y) - n1
    if n1 == 0 or n0 == 0: return np.nan
    return (rankdata(risk)[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def within_auc(y, risk, g):
    """AUC counting only pairs of projects inside the same agency."""
    num = den = 0
    for k in np.unique(g):
        m = g == k; n1 = y[m].sum(); w = n1 * (m.sum() - n1)
        if w: num += auc(y[m], risk[m]) * w; den += w
    return num / den if den else np.nan


def boot(x, f, b=B):
    rng = np.random.default_rng(SEED); G = [v.index.values for _, v in x.groupby("uii")]
    X = x.reset_index(drop=True); pos = {i: k for k, i in enumerate(x.index)}
    G = [np.array([pos[i] for i in v]) for v in G]; r = []
    for _ in range(b):
        r.append(f(X.iloc[np.concatenate([G[i] for i in rng.integers(0, len(G), len(G))])]))
    return [round(float(v), 4) for v in np.nanpercentile(r, [2.5, 97.5])]


def test(d, rating, outcome, flag, label):
    x = d[d[flag] & d[rating].notna()].copy(); y = outcome
    f1 = lambda z: auc(z[y].values, -z[rating].values)
    f2 = lambda z: within_auc(z[y].values, -z[rating].values, z.agency.values)
    low = x[rating] >= 4; gap = lambda z: z[z[rating] <= 3][y].mean() - z[z[rating] >= 4][y].mean()
    r = dict(label=label, projects=len(x), investments=int(x.uii.nunique()), agencies=int(x.agency.nunique()), events=int(x[y].sum()),
             base_rate=x[y].mean(), auc=f1(x), auc_ci=boot(x, f1), within_agency_auc=f2(x), within_agency_auc_ci=boot(x, f2),
             rate_low_risk_4_5=x[low][y].mean(), n_low_risk_4_5=int(low.sum()), rate_higher_risk_1_3=x[~low][y].mean(),
             n_higher_risk_1_3=int((~low).sum()), difference_higher_minus_low=gap(x), difference_ci=boot(x, gap))
    t = []
    for k in range(1, 6):
        z = x[x[rating] == k]
        if len(z): t.append(dict(rating=k, projects=len(z), investments=int(z.uii.nunique()), events=int(z[y].sum()), rate=z[y].mean(),
                                 ci=boot(z, lambda q: q[y].mean()) if z.uii.nunique() > 1 and z[y].sum() else None))
    r["by_rating"] = t
    return r


def logit(d, rating, outcome, flag):
    x = d[d[flag] & d[rating].notna() & d.planned_cost_musd.gt(0) & d.planned_days.gt(0)].copy()
    x["lowrisk"] = (x[rating] >= 4).astype(int); x["lc"] = np.log10(x.planned_cost_musd); x["ld"] = np.log10(x.planned_days)
    x["soft"] = x.software_project.astype(int); x["ag"] = x.agency
    ev = x.groupby("ag")[outcome].agg(["sum", "size"]); good = ev[(ev["sum"] > 0) & (ev["sum"] < ev["size"])].index
    z = x[x.ag.isin(good)]; out = {}
    for nm, fm, data in (("rating_only", "lowrisk", x), ("with_project_controls", "lowrisk + lc + ld + soft", x),
                         ("with_controls_and_agency", "lowrisk + lc + ld + soft + C(ag)", z)):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            m = smf.logit(f"{outcome} ~ {fm}", data).fit(disp=0, maxiter=200, cov_type="cluster", cov_kwds={"groups": data.uii.astype("category").cat.codes})
        b, (lo, hi) = m.params["lowrisk"], m.conf_int().loc["lowrisk"]
        out[nm] = dict(odds_ratio_low_risk=np.exp(b), ci=[np.exp(lo), np.exp(hi)], p=m.pvalues["lowrisk"], projects=len(data), converged=bool(m.mle_retvals["converged"]))
    return out


def out_of_sample(d, rating, outcome, flag):
    """Does adding the rating help on investments the model has never seen?"""
    x = d[d[flag] & d[rating].notna() & d.planned_cost_musd.gt(0) & d.planned_days.gt(0)].copy()
    x["lc"] = np.log10(x.planned_cost_musd); x["ld"] = np.log10(x.planned_days); x["soft"] = x.software_project.astype(int); x["rt"] = x[rating]
    sets = {"base_rate_only": None, "size_length_type_agency": ["lc", "ld", "soft"], "same_plus_rating": ["lc", "ld", "soft", "rt"]}
    y = x[outcome].astype(int).values; R = {k: [] for k in sets}
    for rep in range(10):
        gk = GroupKFold(10, shuffle=True, random_state=SEED + rep); pr = {k: np.zeros(len(x)) for k in sets}
        for tr, te in gk.split(x, y, x.uii):
            for k, c in sets.items():
                if c is None: pr[k][te] = y[tr].mean(); continue
                cat = ["agency", "investment_type"]
                ct = make_column_transformer((StandardScaler(), c), (OneHotEncoder(handle_unknown="ignore"), cat))
                pr[k][te] = make_pipeline(ct, LogisticRegression(C=1.0, max_iter=2000)).fit(x.iloc[tr], y[tr]).predict_proba(x.iloc[te])[:, 1]
        for k in sets: R[k].append((roc_auc_score(y, pr[k]) if sets[k] else .5, np.mean((pr[k] - y) ** 2)))
    return {k: dict(auc=float(np.mean([a for a, _ in v])), brier=float(np.mean([b for _, b in v]))) for k, v in R.items()}


def main():
    d = pd.read_csv(P / "projects_benchmark.csv", low_memory=False, parse_dates=["planned_start", "actual_start", "planned_end", "actual_end", "rating_at_start_date"])
    c, s = d[d.in_cost_benchmark], d[d.in_schedule_benchmark]; leg = d[d.record_style.str.startswith("legacy")]
    S["counts"] = dict(finished_projects=len(d), finished_investments=int(d.uii.nunique()), agencies=int(d.agency.nunique()), legacy=len(leg),
                       cost=len(c), cost_investments=int(c.uii.nunique()), schedule=len(s), schedule_investments=int(s.uii.nunique()),
                       **{k: int(d[k].sum()) for k in d if k.startswith("flag_")}, first_end=str(d.actual_end.min())[:10], last_end=str(d.actual_end.max())[:10])
    S["outcomes"] = dict(cost_overrun_10=c.cost_overrun_10.mean(), cost_overrun_30=c.cost_overrun_30.mean(), schedule_slip_10=s.schedule_slip_10.mean(), schedule_slip_30=s.schedule_slip_30.mean(),
                         cost_exactly_on_plan=float(np.isclose(c.planned_cost_musd, c.actual_cost_musd, atol=1e-6).mean()), end_date_exactly_on_plan=float((s.slip_days == 0).mean()),
                         both_exactly_on_plan=c.flag_actual_equals_plan.mean(), median_cost_overrun_pct=c.cost_overrun_pct.median(), p90=c.cost_overrun_pct.quantile(.9), p95=c.cost_overrun_pct.quantile(.95),
                         total_planned_musd=c.planned_cost_musd.sum(), total_actual_musd=c.actual_cost_musd.sum(), under_by_10=float((c.cost_overrun_pct <= -10).mean()))
    u = c.agency.eq("Department of Agriculture"); us = s.agency.eq("Department of Agriculture")
    S["agriculture"] = dict(projects=int(u.sum()), share=u.mean(), exactly_on_plan=c[u].flag_actual_equals_plan.mean(), cost_overrun_10=c[u].cost_overrun_10.mean(),
                            others_cost_overrun_10=c[~u].cost_overrun_10.mean(), others_schedule_slip_10=s[~us].schedule_slip_10.mean(), others_exactly_on_plan=c[~u].flag_actual_equals_plan.mean())
    rm = pd.read_csv(P / "projects_removed_since_july_2026.csv"); S["removed_since_july"] = dict(projects=len(rm), canceled=int(rm.projectStatus.eq("Canceled").sum()))
    T = S["tests"] = {}
    T["primary"] = test(d, "rating_at_start", "cost_overrun_10", "in_cost_benchmark", "Rating at project start vs cost overrun of 10% or more")
    T["schedule_at_start"] = test(d, "rating_at_start", "schedule_slip_10", "in_schedule_benchmark", "Rating at project start vs finishing 10% or more late")
    T["cost_before_delivery"] = test(d, "rating_before_delivery", "cost_overrun_10", "in_cost_benchmark", "Rating 90 days before delivery vs cost overrun of 10% or more")
    T["schedule_before_delivery"] = test(d, "rating_before_delivery", "schedule_slip_10", "in_schedule_benchmark", "Rating 90 days before delivery vs finishing 10% or more late")
    S["logit_cost"] = logit(d, "rating_at_start", "cost_overrun_10", "in_cost_benchmark"); S["logit_schedule"] = logit(d, "rating_at_start", "schedule_slip_10", "in_schedule_benchmark")
    S["out_of_sample_cost"] = out_of_sample(d, "rating_at_start", "cost_overrun_10", "in_cost_benchmark")
    S["out_of_sample_schedule"] = out_of_sample(d, "rating_at_start", "schedule_slip_10", "in_schedule_benchmark")
    Z = S["sensitivity"] = {}
    q = d.copy(); q["m"] = q.in_cost_benchmark & q.investment_type.eq("Major"); Z["major_only"] = test(q, "rating_at_start", "cost_overrun_10", "m", "Major investments only")
    q["m"] = q.in_cost_benchmark & ~q.flag_end_after_last_update; Z["drop_end_after_update"] = test(q, "rating_at_start", "cost_overrun_10", "m", "Without records last updated before their finish date")
    q["m"] = q.in_cost_benchmark & ~q.flag_actual_equals_plan; Z["drop_actual_equals_plan"] = test(q, "rating_at_start", "cost_overrun_10", "m", "Only projects whose result differs from the plan on file")
    q["m"] = q.in_cost_benchmark & (q.actual_start - q.rating_at_start_date).dt.days.le(365); Z["rating_within_year"] = test(q, "rating_at_start", "cost_overrun_10", "m", "Rating no more than a year old at project start")
    q["m"] = q.record_style.eq("current") & q.cost_overrun_pct.notna(); q["o"] = (q.cost_overrun_pct >= 10 - 1e-9).astype(float); Z["keep_suspected_errors"] = test(q, "rating_at_start", "o", "m", "Keeping suspected unit errors and duplicates")
    q["m"] = q.in_cost_benchmark & ~q.agency.eq("Department of Agriculture"); Z["without_usda"] = test(q, "rating_at_start", "cost_overrun_10", "m", "Without Agriculture, the largest contributor")
    S["legacy"] = dict(projects=len(leg), published_overrun_10=float((leg.published_cost_variance_pct <= -10).mean()), current_overrun_10_published=float((c.published_cost_variance_pct <= -10).mean()))
    # Comparison with the earlier public analysis by P. Thomas (github.com/thom5710/federal-it-risk, Dec 2026)
    w = d[d.investment_type.eq("Major") & d.record_style.eq("current") & d.rating_at_start.notna()]; lo = w.rating_at_start >= 4
    S["compare_thomas"] = dict(projects=len(w), low_risk=float((w[lo].published_cost_variance_pct <= -10).mean()), other=float((w[~lo].published_cost_variance_pct <= -10).mean()), published_by_thomas=dict(projects=1450, low_risk=.093, other=.083))
    L = pd.read_csv(P / "investment_awards.csv", low_memory=False); ok = L.match_status.str.startswith("matched")
    S["awards"] = dict(links=len(L), matched=int(ok.sum()), match_rate=ok.mean(), investments=int(L.uii.nunique()), investments_matched=int(L[ok].uii.nunique()), finished_projects_with_award=int(d.investment_awards_matched.notna().sum()))
    M = pd.read_csv(P / "rebaseline_mentions.csv"); h = pd.read_csv(P / "rating_history.csv")
    S["ratings"] = dict(rows=len(h), investments=int(h.uii.nunique()), comments_mentioning_rebaseline=int(M.mentions_rebaseline.sum()), investments_mentioning=int(M[M.mentions_rebaseline].uii.nunique()))
    rc = pd.read_csv(P / "reference_classes_type_size.csv"); S["reference_classes"] = dict(cells=len(rc), usable=int(rc.usable.eq("yes").sum()))
    cl = lambda o: {k: cl(v) for k, v in o.items()} if isinstance(o, dict) else [cl(v) for v in o] if isinstance(o, list) else (None if isinstance(o, float) and np.isnan(o) else round(float(o), 6) if isinstance(o, (float, np.floating)) else int(o) if isinstance(o, np.integer) else o)
    (ROOT / "paper/stats.json").write_text(json.dumps(cl(S), indent=1)); print(json.dumps({k: v for k, v in cl(S).items() if k not in ("tests", "sensitivity")}, indent=1))
    for grp in ("tests", "sensitivity"):
        for k, v in cl(S)[grp].items(): print(k, {a: b for a, b in v.items() if a not in ("by_rating", "label")}); [print("    ", t) for t in v["by_rating"] if grp == "tests"]


if __name__ == "__main__":
    main()
