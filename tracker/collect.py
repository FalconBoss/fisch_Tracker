"""Daily snapshot collector. Public HTML pages only; honours robots.txt; never touches /api/."""
import json, random, sys, time
from datetime import datetime, timezone
from pathlib import Path
from urllib import robotparser

import requests

from . import config
from .parse import parse_item, parse_list

DATA = Path(__file__).resolve().parent.parent / "data"


class Blocked(Exception):
    """Raised when the site says stop (403/429) - we end the run instead of retrying."""


def make_robots():
    rp = robotparser.RobotFileParser()
    resp = requests.get(config.BASE + "/robots.txt", headers={"User-Agent": config.USER_AGENT},
                        timeout=config.TIMEOUT_SECONDS)
    resp.raise_for_status()
    rp.parse(resp.text.splitlines())
    return rp


def fetch(session, url):
    for attempt in (1, 2):
        r = session.get(url, timeout=config.TIMEOUT_SECONDS)
        if r.status_code in (403, 429):
            raise Blocked(f"{r.status_code} from {url}")
        if r.status_code >= 500 and attempt == 1:
            time.sleep(10)
            continue
        r.raise_for_status()
        return r.text


def polite_sleep():
    time.sleep(config.DELAY_SECONDS + random.uniform(0, 2))


def run(fetch_fn=fetch, allowed=None, sleep_fn=polite_sleep, today=None):
    today = today or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out_dir = DATA / today
    if (out_dir / "items.json").exists():
        print(f"{today} already collected; nothing to do.")
        return 0
    session = requests.Session()
    session.headers["User-Agent"] = config.USER_AGENT
    if allowed is None:
        rp = make_robots()
        allowed = lambda path: rp.can_fetch(config.USER_AGENT, config.BASE + path)

    def get(path):
        if not allowed(path):
            raise Blocked(f"robots.txt disallows {path}")
        return fetch_fn(session, config.BASE + path)

    taken_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows = parse_list(get(config.LIST_PATH))
    if not rows:
        print("Parsed 0 rows from the list page - the site layout probably changed.", file=sys.stderr)
        return 1
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "list.json").write_text(json.dumps({"taken_at": taken_at, "rows": rows}, indent=1))

    items, failed = {}, []
    for row in rows[: config.TOP_N_ITEMS]:
        sleep_fn()
        try:
            parsed = parse_item(get("/" + row["slug"]))
            if parsed["name"] is None and parsed["market"] is None and parsed["demand_level"] is None:
                failed.append(row["slug"])        # page loaded but nothing parsed -> layout change
                continue
            items[row["slug"]] = parsed
        except Blocked:
            raise
        except Exception as e:                    # one bad item shouldn't kill the run
            failed.append(row["slug"])
            print(f"skip {row['slug']}: {e}", file=sys.stderr)
    (out_dir / "items.json").write_text(json.dumps({"taken_at": taken_at, "items": items, "failed": failed}, indent=1))

    dates = sorted(p.name for p in DATA.iterdir() if p.is_dir())
    (DATA / "index.json").write_text(json.dumps({"dates": dates}, indent=1))
    print(f"{today}: {len(rows)} list rows, {len(items)} item pages, {len(failed)} failed.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(run())
    except Blocked as e:
        print(f"Stopped politely: {e}", file=sys.stderr)
        sys.exit(2)
