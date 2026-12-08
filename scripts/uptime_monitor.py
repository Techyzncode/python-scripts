"""
uptime_monitor.py — Is my website up? Check it every hour, for free.

WHAT IT DOES
    1. Reads a list of websites from `sites.json`.
    2. Visits each one and records: is it up? how fast did it answer?
    3. Merges the result with the previous history (so we can show the last 48 checks).
    4. Writes `public/status.json` (raw data) and `public/index.html` (a pretty status page).

HOW IT IS HOSTED
    The workflow `.github/workflows/uptime.yml` runs this script every hour on GitHub's
    servers and publishes the `public/` folder to GitHub Pages. No server, no cost.

RUN IT YOURSELF
    python scripts/uptime_monitor.py                 # uses sites.json, writes public/
    python scripts/uptime_monitor.py --sites my.json --out build
"""

# `from __future__ import annotations` lets us write type hints like `list[dict]`
# and have them treated as plain text, so the file also works on older Pythons.
from __future__ import annotations

import argparse  # reads command-line options like --sites and --out
import html  # html.escape() makes text safe to put inside HTML
import json  # reads sites.json and writes status.json
import time  # time.perf_counter() is a precise stopwatch
from datetime import datetime, timezone  # timestamps in UTC (same everywhere)
from pathlib import Path  # Path("a") / "b" builds file paths that work on any OS

import requests  # the most popular library for making HTTP requests

# How many past checks we keep per site. 48 checks x 1 hour = the last 2 days.
HISTORY_LIMIT = 48

# If a site takes longer than this many seconds to answer, we call it "down".
TIMEOUT_SECONDS = 10


def check_site(url: str, session: requests.Session | None = None) -> dict:
    """Visit one URL and return a small dict describing what happened.

    We never let an error crash the whole script: a site that fails is simply
    recorded as down, with the reason, and we move on to the next one.
    """
    # A Session re-uses connections; passing one in also makes testing easy.
    http = session or requests.Session()

    # perf_counter() returns seconds as a float; we read it before and after.
    started = time.perf_counter()
    try:
        # allow_redirects=True follows http -> https and similar hops.
        # The User-Agent header tells the site who is visiting (good manners).
        response = http.get(
            url,
            timeout=TIMEOUT_SECONDS,
            allow_redirects=True,
            headers={"User-Agent": "techyzncode-uptime-bot/1.0"},
        )
        # Convert seconds to milliseconds and round to a whole number.
        ms = round((time.perf_counter() - started) * 1000)
        return {
            # Any status below 400 (200 OK, 301 redirect...) means the site works.
            "up": response.status_code < 400,
            "status": response.status_code,
            "ms": ms,
            "error": None,
        }
    except requests.RequestException as exc:
        # RequestException covers timeouts, DNS failures, refused connections...
        # type(exc).__name__ gives a short readable reason like "ConnectTimeout".
        return {"up": False, "status": None, "ms": None, "error": type(exc).__name__}


def merge_history(previous: dict, results: dict, checked_at: str) -> dict:
    """Add this run's results to the old history and trim it to HISTORY_LIMIT.

    previous looks like: {"sites": {"https://a.com": [check, check, ...]}}
    results  looks like: {"https://a.com": check}
    """
    # .get(..., {}) returns an empty dict if the key is missing (first ever run).
    old_sites = previous.get("sites", {})
    merged = {}
    for url, result in results.items():
        # Copy the old list (or start a new one) and add the newest check at the end.
        history = list(old_sites.get(url, []))
        history.append({**result, "at": checked_at})  # {**a, ...} copies dict a
        # A negative slice keeps only the last N items.
        merged[url] = history[-HISTORY_LIMIT:]
    return {"updated": checked_at, "sites": merged}


def uptime_percent(history: list[dict]) -> float:
    """Share of checks where the site was up, as a percentage (0-100)."""
    if not history:
        return 0.0
    # sum() of booleans counts the True values, because True == 1.
    ups = sum(1 for check in history if check["up"])
    return round(ups / len(history) * 100, 1)


def render_html(data: dict, names: dict[str, str]) -> str:
    """Build the status page as one self-contained HTML string."""
    rows = []
    for url, history in data["sites"].items():
        latest = history[-1]
        # Each past check becomes a little coloured bar: green = up, red = down.
        bars = "".join(
            f'<i class="{"up" if c["up"] else "down"}" title="{html.escape(c["at"])}"></i>'
            for c in history
        )
        state = "Operational" if latest["up"] else "Down"
        speed = f'{latest["ms"]} ms' if latest["ms"] is not None else latest["error"]
        rows.append(
            f"""
      <section class="site">
        <header>
          <div><b>{html.escape(names.get(url, url))}</b><small>{html.escape(url)}</small></div>
          <span class="pill {'up' if latest['up'] else 'down'}">{state}</span>
        </header>
        <div class="bars">{bars}</div>
        <footer><span>{uptime_percent(history)}% uptime</span><span>{html.escape(str(speed))}</span></footer>
      </section>"""
        )

    all_up = all(h[-1]["up"] for h in data["sites"].values())
    headline = "All systems operational" if all_up else "Some systems are down"

    # The page uses plain CSS only: no frameworks, loads instantly.
    return f"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Techyzncode Status</title>
<style>
  :root{{--bg:#f5f4f0;--ink:#111;--muted:#6b6a65;--line:#e0ded6;--ok:#1f9d55;--bad:#e5484d;--accent:#e8692e}}
  *{{box-sizing:border-box}} body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 -apple-system,Segoe UI,Inter,sans-serif}}
  main{{max-width:760px;margin:0 auto;padding:56px 20px}}
  .eyebrow{{font-size:12px;font-weight:700;letter-spacing:.2em;text-transform:uppercase}}
  .eyebrow::before{{content:"";display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--accent);margin-right:10px}}
  h1{{font-size:clamp(32px,6vw,52px);line-height:1;letter-spacing:-.03em;margin:18px 0 8px}}
  .sub{{color:var(--muted);margin:0 0 36px}}
  .site{{background:#fff;border:1px solid var(--line);border-radius:16px;padding:20px;margin-bottom:14px}}
  .site header{{display:flex;justify-content:space-between;align-items:center;gap:12px}}
  .site small{{display:block;color:var(--muted)}}
  .pill{{font-size:12px;font-weight:700;padding:4px 10px;border-radius:99px;color:#fff}}
  .pill.up{{background:var(--ok)}} .pill.down{{background:var(--bad)}}
  .bars{{display:flex;gap:3px;margin:16px 0 10px;height:28px}}
  .bars i{{flex:1;border-radius:3px;background:var(--ok)}} .bars i.down{{background:var(--bad)}}
  .site footer{{display:flex;justify-content:space-between;color:var(--muted);font-size:13px}}
  .foot{{color:var(--muted);font-size:13px;margin-top:28px}}
</style></head>
<body><main>
  <div class="eyebrow">Techyzncode status</div>
  <h1>{headline}</h1>
  <p class="sub">Checked every hour by GitHub Actions. Last check: {html.escape(data["updated"])} UTC</p>
  {"".join(rows)}
  <p class="foot">Built with <a href="https://github.com/Techyzncode/python-scripts">python-scripts</a> · no server, no cost.</p>
</main></body></html>
"""


def load_previous(path: Path, url: str | None) -> dict:
    """Get last run's data so history survives between runs.

    GitHub Actions starts every run on a fresh machine, so local files are gone.
    Trick: the live site already serves last run's status.json, so we download it.
    """
    if path.exists():                       # running locally twice in a row
        return json.loads(path.read_text(encoding="utf-8"))
    if url:                                  # running in GitHub Actions
        try:
            r = requests.get(url, timeout=TIMEOUT_SECONDS)
            if r.ok:
                return r.json()
        except (requests.RequestException, ValueError):
            pass                             # first deploy: nothing online yet
    return {}


def main() -> None:
    # argparse turns `--sites x.json` on the command line into args.sites == "x.json".
    parser = argparse.ArgumentParser(description="Check websites and build a status page.")
    parser.add_argument("--sites", default="sites.json", help="JSON file with the sites to check")
    parser.add_argument("--out", default="public", help="folder to write index.html and status.json")
    parser.add_argument("--previous-url", default=None, help="URL of last published status.json")
    args = parser.parse_args()

    # sites.json is a list like [{"name": "Focusburg", "url": "https://focusburg.com"}]
    sites = json.loads(Path(args.sites).read_text(encoding="utf-8"))
    names = {s["url"]: s["name"] for s in sites}

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)   # create the folder if missing

    # isoformat(timespec="minutes") -> "2026-12-08T17:00+00:00"; we drop the offset.
    checked_at = datetime.now(timezone.utc).isoformat(timespec="minutes")[:16].replace("T", " ")

    with requests.Session() as session:      # `with` closes the session at the end
        results = {s["url"]: check_site(s["url"], session) for s in sites}

    previous = load_previous(out / "status.json", args.previous_url)
    data = merge_history(previous, results, checked_at)

    (out / "status.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    (out / "index.html").write_text(render_html(data, names), encoding="utf-8")

    # Print a short summary; this shows up in the GitHub Actions log.
    for url, r in results.items():
        mark = "UP  " if r["up"] else "DOWN"
        print(f"{mark} {names[url]:<14} {r['status'] or r['error']}  {r['ms'] or '-'} ms")


# This block runs only when you execute the file directly (python uptime_monitor.py),
# not when another file imports it (like our tests do).
if __name__ == "__main__":
    main()
