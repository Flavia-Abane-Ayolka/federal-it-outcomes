#!/usr/bin/env python3
"""Step 3. Look up the Dashboard's contract numbers on USAspending.gov.

Plain language: each IT investment lists the contracts that pay for it. This script
asks USAspending (the official federal spending site) for each contract's value, dates
and supplier. Only investments that have at least one completed project are looked up.
The answers are saved exactly as received, one JSON file per batch of 100 contracts.
"""
import csv, datetime as dt, glob, gzip, hashlib, json, pathlib, time
import pandas as pd, requests

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "data/raw/usaspending"; OUT.mkdir(parents=True, exist_ok=True)
LOG = ROOT / "data/raw/PROVENANCE_usaspending.csv"
URL = "https://api.usaspending.gov/api/v2/search/spending_by_award/"
GROUPS = {"contracts": ["A", "B", "C", "D"],
          "vehicles": ["IDV_A", "IDV_B", "IDV_B_A", "IDV_B_B", "IDV_B_C", "IDV_C", "IDV_D", "IDV_E"]}
FIELDS = ["Award ID", "Recipient Name", "Award Amount", "Total Outlays", "Start Date", "End Date",
          "Awarding Agency", "Awarding Sub Agency", "Contract Award Type", "Base Obligation Date",
          "generated_internal_id"]


def feed(name):
    return pd.read_csv(sorted(glob.glob(str(ROOT / f"data/raw/feeds/itdb_{name}_2*.csv")))[-1], dtype=str)


def main():
    c, p = feed("contracts_report"), feed("projects")
    done = p[p.actualEndDate.notna()].currentUII.unique()
    ids = sorted(c[c.currentUII.isin(done)].contractPIID.dropna().str.strip().unique())
    new = not LOG.exists()
    with open(LOG, "a", newline="") as f:
        w = csv.writer(f)
        if new: w.writerow("file source_url award_types contract_numbers_asked fetched_utc records bytes_uncompressed sha256_uncompressed".split())
        for g, codes in GROUPS.items():
            for b in range(0, len(ids), 100):
                dest = OUT / f"{g}_{b // 100:03d}.json.gz"
                if dest.exists(): continue
                batch, page, res = ids[b:b + 100], 1, []
                while True:
                    body = {"filters": {"award_ids": batch, "award_type_codes": codes}, "fields": FIELDS,
                            "limit": 100, "page": page, "sort": "Award ID", "order": "asc"}
                    for k in range(5):
                        try:
                            r = requests.post(URL, json=body, timeout=180); r.raise_for_status(); break
                        except requests.RequestException:
                            if k == 4: raise
                            time.sleep(5 * 2 ** k)
                    j = r.json(); res += j["results"]
                    if not j["page_metadata"]["hasNext"]: break
                    page += 1
                raw = json.dumps({"asked": batch, "results": res}).encode()
                dest.write_bytes(gzip.compress(raw, 9, mtime=0))
                w.writerow([str(dest.relative_to(ROOT)), URL, g, len(batch), dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                            len(res), len(raw), hashlib.sha256(raw).hexdigest()]); f.flush()
                print(g, b, len(res), flush=True); time.sleep(0.3)


if __name__ == "__main__":
    main()
