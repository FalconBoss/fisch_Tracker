"""Parsers for game.guide Fisch pages (public HTML only, never /api/)."""
import re
from bs4 import BeautifulSoup

SUFFIX = {"K": 1e3, "M": 1e6, "B": 1e9}


def to_number(text):
    """'14.4M' -> 14400000.0, '1,915' -> 1915.0, '1.2K' -> 1200.0, else None."""
    if text is None:
        return None
    t = text.strip().replace(",", "").replace("S$", "").strip()
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([KMB]?)", t, flags=re.I)
    if not m:
        return None
    return round(float(m.group(1)) * SUFFIX.get(m.group(2).upper(), 1), 2)


def to_range(text):
    """'1.5M-1.7M' -> (1500000, 1700000); '14.4M' -> (14400000, 14400000);
    'C/C', 'O/C', '-' -> (None, None). The raw text is always kept separately."""
    if text is None:
        return (None, None)
    parts = [p.strip() for p in text.split("-") if p.strip()]
    nums = [to_number(p) for p in parts]
    if not nums or any(n is None for n in nums):
        return (None, None)
    return (nums[0], nums[-1])


def week_change(tag):
    """Signed weekly % change from an element whose title looks like 'Down 11.7% this week'."""
    for el in ([tag] if tag.get("title") else []) + tag.find_all(title=True):
        m = re.match(r"(Up|Down)\s+([\d.]+)%", el["title"])
        if m:
            return float(m.group(2)) * (1 if m.group(1) == "Up" else -1)
    return None


def parse_list(html):
    """One dict per item row on the value list page."""
    soup = BeautifulSoup(html, "lxml")
    rows = []
    for a in soup.select("a.vl-row"):
        slug = a["href"].strip("/")
        name = a.select_one(".vl-name-text")
        sub = a.select_one(".vl-sub")
        price_tags = {p.get("data-col"): p for p in a.select(".vl-price")}
        prices = {k: "".join(t.find_all(string=True, recursive=False)).strip() for k, t in price_tags.items()}
        market_week = week_change(price_tags["hub"]) if "hub" in price_tags else None
        demand = a.select_one(".vl-demand span")
        dn = a.select_one(".vl-demand-n")
        want = have = None
        if dn:
            nums = re.findall(r"[\d.,]+[KMB]?", dn.get_text(" ", strip=True))
            if len(nums) >= 2:
                want, have = to_number(nums[0]), to_number(nums[1])
        trades = a.select_one(".vl-trades")
        art = a.select_one(".vl-art img")
        # Badges ("New", "Unstable") are child spans of .vl-sub; the category is its own text.
        badges = [b.get_text(strip=True) for b in sub.find_all("span")] if sub else []
        category = "".join(sub.find_all(string=True, recursive=False)).strip() if sub else None
        lo, hi = to_range(prices.get("hub"))
        rows.append({
            "slug": slug,
            "image": art.get("src") if art else None,
            "name": name.get_text(strip=True) if name else None,
            "category": category,
            "badges": badges,
            "market_raw": prices.get("hub"),
            "market_low": lo,
            "market_high": hi,
            "market_week_change_pct": market_week,
            "trueval_raw": prices.get("s"),
            "trueval": to_range(prices.get("s"))[1],
            "proto_raw": prices.get("proto"),
            "proto": to_range(prices.get("proto"))[1],
            "balance_label": demand.get_text(strip=True) if demand else None,
            "want": want,
            "have": have,
            "trades_week": to_number(trades.get_text(strip=True)) if trades else None,
        })
    return rows


def _first(pattern, text, flags=0):
    m = re.search(pattern, text, flags)
    return m.group(1) if m else None


def parse_item(html):
    """Current stats from one item page (Market, TrueVal, demand signals)."""
    soup = BeautifulSoup(html, "lxml")
    text = soup.get_text(" ", strip=True)
    dl = {}
    for dt in soup.find_all("dt"):
        dd = dt.find_next_sibling("dd")
        if dd:
            dl.setdefault(dt.get_text(strip=True), dd.get_text(" ", strip=True))
    h1 = soup.find("h1")
    buyers = sellers = None
    bs = dl.get("Buyers / sellers in listings", "")
    m = re.match(r"([\d.,KMB]+)\s*/\s*([\d.,KMB]+)", bs)
    if m:
        buyers, sellers = to_number(m.group(1)), to_number(m.group(2))
    trades = _first(r"([\d,]+) trades", dl.get("Traded this week", ""))
    pct_val = None
    m2 = re.search(r"(up|down)\s+(\d+)%", dl.get("Traded this week", ""))
    if m2:
        pct_val = int(m2.group(2)) * (1 if m2.group(1) == "up" else -1)
    market_week = week_change(soup)
    return {
        "name": h1.get_text(strip=True) if h1 else None,
        "market": to_number(_first(r"Market\s+S\$\s*([\d.,]+[KMB]?)", text)),
        "trueval": to_number(_first(r"TrueVal\s+S\$\s*([\d.,]+[KMB]?)", text)),
        "market_week_change_pct": market_week,
        "market_trend_text": _first(r"((?:Steady|Rising|Falling|Up|Down)[^·]{0,20}this week)", text),
        "market_sellers_30d": to_number(_first(r"from\s+([\d,]+)\s+different sellers", text)),
        "proto": to_number(dl.get("Proto")),
        "demand_level": dl.get("Demand"),
        "trend_label": dl.get("Trend"),
        "abundance": dl.get("Abundance"),
        "buyers_in_listings": buyers,
        "sellers_in_listings": sellers,
        "trades_week": to_number(trades) if trades else None,
        "trades_week_change_pct": pct_val,
        "on_wanted_lists": to_number(_first(r"([\d,]+)\s+traders?", dl.get("On wanted lists", ""))),
        "in_portfolios": to_number(_first(r"([\d,]+)\s+traders?", dl.get("In portfolios", ""))),
        "in_booths": to_number(_first(r"([\d,]+)\s+booths?", dl.get("In trade booths", ""))),
        "values_updated": _first(r"Values updated\s+(\w+\s+ago)", text),
    }
