#!/usr/bin/env python3
"""Analyze the publicly visible RustChain active-miner balance distribution."""

import csv
import json
import math
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


BASE_URL = "https://rustchain.org"
OUTPUT_DIR = Path(__file__).resolve().parent / "output"
FOUNDER_PATTERN = re.compile(r"sophia|scott|elyan|founder", re.IGNORECASE)
PROBE_PATHS = (
    "/api/stats",
    "/api/balances",
    "/api/wallets",
    "/api/holders",
    "/wallet/rich-list",
    "/wallet/top",
)


def fetch_json(path):
    request = urllib.request.Request(
        BASE_URL + path,
        headers={"User-Agent": "rtc-distribution-analysis/1.0"},
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


def probe(path):
    request = urllib.request.Request(
        BASE_URL + path,
        headers={"User-Agent": "rtc-distribution-analysis/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code
    except urllib.error.URLError:
        return None


def parse_balance(payload):
    for key in ("amount_rtc", "balance_rtc", "balance", "amount"):
        value = payload.get(key)
        if value is not None:
            return float(value)
    value = payload.get("amount_i64")
    if value is not None:
        return float(value) / 1_000_000
    raise ValueError(f"Unrecognized balance response: {payload}")


def gini(values):
    values = sorted(max(0.0, float(value)) for value in values)
    if not values or math.isclose(sum(values), 0.0):
        return 0.0
    count = len(values)
    weighted = sum((index + 1) * value for index, value in enumerate(values))
    return (2 * weighted) / (count * sum(values)) - (count + 1) / count


def concentration(values, top_n):
    values = sorted((float(value) for value in values), reverse=True)
    total = sum(values)
    return sum(values[:top_n]) / total if total else 0.0


def svg_lorenz(values, path):
    values = sorted(max(0.0, float(value)) for value in values)
    total = sum(values)
    cumulative = [0.0]
    running = 0.0
    for value in values:
        running += value
        cumulative.append(running / total if total else 0.0)
    points = []
    denominator = max(1, len(values))
    for index, share in enumerate(cumulative):
        x = 60 + 500 * index / denominator
        y = 550 - 500 * share
        points.append(f"{x:.2f},{y:.2f}")
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="640" height="620">
<rect width="100%" height="100%" fill="white"/>
<text x="320" y="28" text-anchor="middle" font-family="sans-serif" font-size="20">RTC Active-Miner Lorenz Curve</text>
<line x1="60" y1="550" x2="560" y2="50" stroke="#999" stroke-dasharray="6 5"/>
<line x1="60" y1="550" x2="560" y2="550" stroke="#222"/>
<line x1="60" y1="550" x2="60" y2="50" stroke="#222"/>
<polyline points="{' '.join(points)}" fill="none" stroke="#0b6efd" stroke-width="4"/>
<text x="310" y="595" text-anchor="middle" font-family="sans-serif">Cumulative wallet share</text>
<text x="18" y="300" transform="rotate(-90 18 300)" text-anchor="middle" font-family="sans-serif">Cumulative RTC share</text>
</svg>
"""
    path.write_text(svg, encoding="utf-8")


def svg_histogram(rows, path):
    buckets = [
        ("0", lambda value: value == 0),
        ("(0,1)", lambda value: 0 < value < 1),
        ("[1,10)", lambda value: 1 <= value < 10),
        ("[10,100)", lambda value: 10 <= value < 100),
        ("[100,1000)", lambda value: 100 <= value < 1000),
        ("1000+", lambda value: value >= 1000),
    ]
    counts = [sum(1 for row in rows if predicate(row["balance_rtc"])) for _, predicate in buckets]
    maximum = max(counts) or 1
    bars = []
    for index, ((label, _), count) in enumerate(zip(buckets, counts)):
        x = 60 + index * 90
        height = 420 * count / maximum
        y = 500 - height
        bars.append(
            f'<rect x="{x}" y="{y:.2f}" width="60" height="{height:.2f}" fill="#198754"/>'
            f'<text x="{x + 30}" y="{y - 8:.2f}" text-anchor="middle" font-family="sans-serif">{count}</text>'
            f'<text x="{x + 30}" y="525" text-anchor="middle" font-family="sans-serif" font-size="12">{label}</text>'
        )
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="650" height="570">
<rect width="100%" height="100%" fill="white"/>
<text x="325" y="28" text-anchor="middle" font-family="sans-serif" font-size="20">RTC Active-Miner Balance Histogram</text>
<line x1="50" y1="500" x2="610" y2="500" stroke="#222"/>
{''.join(bars)}
<text x="325" y="558" text-anchor="middle" font-family="sans-serif">Balance bucket (RTC)</text>
</svg>
"""
    path.write_text(svg, encoding="utf-8")


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    snapshot = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    miners_payload = fetch_json("/api/miners?limit=1000")
    epoch_payload = fetch_json("/epoch")
    rows = []
    for miner in miners_payload["miners"]:
        miner_id = miner["miner"]
        balance_payload = fetch_json(
            "/wallet/balance?miner_id=" + urllib.parse.quote(miner_id, safe="")
        )
        rows.append(
            {
                "miner_id": miner_id,
                "balance_rtc": parse_balance(balance_payload),
                "device_family": miner.get("device_family"),
                "device_arch": miner.get("device_arch"),
                "antiquity_multiplier": miner.get("antiquity_multiplier"),
                "founder_like": bool(FOUNDER_PATTERN.search(miner_id)),
            }
        )

    rows.sort(key=lambda row: row["balance_rtc"], reverse=True)
    visible_values = [row["balance_rtc"] for row in rows]
    non_founder_rows = [row for row in rows if not row["founder_like"]]
    non_founder_values = [row["balance_rtc"] for row in non_founder_rows]
    probes = {path: probe(path) for path in PROBE_PATHS}

    summary = {
        "snapshot_utc": snapshot,
        "scope": "public active-miner balances returned by /api/miners",
        "epoch": epoch_payload,
        "api_miners_pagination": miners_payload.get("pagination", {}),
        "visible_wallets": len(rows),
        "visible_nonzero_wallets": sum(value > 0 for value in visible_values),
        "visible_balance_total_rtc": sum(visible_values),
        "visible_gini": gini(visible_values),
        "visible_top_1_share": concentration(visible_values, 1),
        "visible_top_5_share": concentration(visible_values, 5),
        "visible_top_10_share": concentration(visible_values, 10),
        "non_founder_wallets": len(non_founder_rows),
        "non_founder_nonzero_wallets": sum(value > 0 for value in non_founder_values),
        "non_founder_balance_total_rtc": sum(non_founder_values),
        "non_founder_gini": gini(non_founder_values),
        "non_founder_top_1_share": concentration(non_founder_values, 1),
        "non_founder_top_5_share": concentration(non_founder_values, 5),
        "non_founder_top_10_share": concentration(non_founder_values, 10),
        "top_10_non_founder": non_founder_rows[:10],
        "all_wallet_endpoint_probes": probes,
    }

    with (OUTPUT_DIR / "rtc_active_miner_balances.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    (OUTPUT_DIR / "rtc_distribution_summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (OUTPUT_DIR / "api_probe_results.json").write_text(
        json.dumps(probes, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    svg_lorenz(visible_values, OUTPUT_DIR / "rtc_lorenz_curve.svg")
    svg_histogram(rows, OUTPUT_DIR / "rtc_balance_histogram.svg")
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
