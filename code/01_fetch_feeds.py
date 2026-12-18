#!/usr/bin/env python3
"""Step 1. Download every government-wide IT Portfolio feed from itdashboard.gov.

Plain language: the Dashboard has no bulk download link. Its Data Feeds page is a
form. This script fills in that form once per feed and format (CSV and JSON), saves
the answer exactly as the server sends it, and writes down when it was fetched and its fingerprint (SHA-256).
Raw files are never edited afterwards.

Usage: python code/01_fetch_feeds.py [--only feed ...]
"""
import argparse, csv, datetime as dt, hashlib, html, json, pathlib, re, sys, time
import requests

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "data/raw/feeds"
LOG = ROOT / "data/raw/PROVENANCE.csv"
URL = "https://www.itdashboard.gov/data-feeds"
UA = {"User-Agent": "FederalITOutcomesArchive/0.1 (public-data research archive; ayolkaflavia@gmail.com)"}
FIELDS = ["file", "feed", "source_url", "method", "agency_code", "fetched_utc", "http_status",
          "content_type", "content_disposition", "bytes", "sha256"]


def form_state(page):
    f = page[page.index('id="data-feeds-form"'):]
    f = f[:f.index("</form>")]
    hidden = {}
    for tag in re.findall(r"<input[^>]+>", f):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        if a.get("name"):
            hidden[a["name"]] = (a.get("type"), html.unescape(a.get("value", "")))
    sel = re.search(r'<select[^>]*name="it_portfolio".*?</select>', f, re.S).group(0)
    feeds = re.findall(r'value="([^"]+)"', sel)
    return hidden, [x for x in dict.fromkeys(feeds) if x]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--inspect", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    s = requests.Session(); s.headers.update(UA)
    page = s.get(URL, timeout=120); page.raise_for_status()
    hidden, feeds = form_state(page.text)
    if a.inspect:
        print(json.dumps(hidden, indent=1)); print(feeds); return
    new = not LOG.exists()
    failed = []
    for feed, fmt in [(f, x) for f in (a.only or feeds) for x in ("csv", "json")]:
        for attempt in range(4):
            try:
                r0 = s.get(URL, timeout=120); hidden, _ = form_state(r0.text)
                data = {k: v for k, (t, v) in hidden.items() if t == "hidden"}
                data.update({"domain": "it_portfolio", "it_portfolio": feed, "agency": "000", "web_metric": ""})
                data["op"] = fmt.upper()
                with s.post(URL, data=data, timeout=900, stream=True) as r:
                    r.raise_for_status()
                    ct = r.headers.get("Content-Type", "")
                    now = dt.datetime.now(dt.timezone.utc)
                    dest = OUT / f"itdb_{feed}_{now:%Y%m%d}.{fmt}"
                    tmp = dest.with_name(dest.name + ".part"); h = hashlib.sha256(); n = 0
                    with open(tmp, "wb") as f:
                        for b in r.iter_content(1 << 20):
                            f.write(b); h.update(b); n += len(b)
                    # The server labels every answer text/html, so test the content itself.
                    head = open(tmp, "rb").read(400).lstrip(b"\xef\xbb\xbf \r\n").lower()
                    with open(tmp, "rb") as f:
                        f.seek(max(0, n - 20)); tail = f.read().rstrip()
                    if n < 1000 or head.startswith(b"<") or (fmt == "json" and not (head.startswith(b"{") and tail.endswith(b"}"))):
                        tmp.unlink(); raise RuntimeError(f"unexpected or incomplete answer ({n} bytes): {head[:120]!r}")
                    tmp.rename(dest)
                    row = dict(file=str(dest.relative_to(ROOT)), feed=feed, source_url=URL,
                               method="POST form", agency_code="000", fetched_utc=now.isoformat(timespec="seconds"),
                               http_status=r.status_code, content_type=ct,
                               content_disposition=r.headers.get("Content-Disposition", ""),
                               bytes=n, sha256=h.hexdigest())
                with open(LOG, "a", newline="") as f:
                    w = csv.DictWriter(f, FIELDS)
                    if new: w.writeheader(); new = False
                    w.writerow(row)
                print(f"OK {feed}.{fmt} {n:,} bytes {h.hexdigest()[:12]}", flush=True)
                break
            except Exception as e:
                print(f"retry {feed}.{fmt} #{attempt+1}: {e}", file=sys.stderr, flush=True); time.sleep(5 * 2 ** attempt)
        else:
            failed.append(f"{feed}.{fmt}")
        time.sleep(2)
    if failed: sys.exit("FAILED: " + ", ".join(failed))


if __name__ == "__main__":
    main()
