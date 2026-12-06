#!/usr/bin/env python3
"""egress-check — a tiny network egress + DNS report tool.

Prints a compact plain-text report covering:
  * your public egress IP, as seen by two independent endpoints
  * DNS-over-HTTPS (DoH) answers from Cloudflare and Google for a test domain

Standard library only (urllib). Python 3.9+.
Exit code: 0 if at least one check succeeded, 1 if everything failed.
"""

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

TIMEOUT = 8  # seconds, per request
USER_AGENT = "egress-check/1.0 (+https://github.com/beihaiyouyu/egress-check)"

IPIFY_URL = "https://api.ipify.org?format=json"
IPINFO_URL = "https://ipinfo.io/json"
CLOUDFLARE_DOH = "https://cloudflare-dns.com/dns-query"
GOOGLE_DOH = "https://dns.google/resolve"


def fetch_json(url, headers=None, timeout=TIMEOUT):
    """GET a URL and return the parsed JSON body. Raises on any failure."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def err_text(exc):
    """Short, human-readable description of a network failure."""
    if isinstance(exc, urllib.error.HTTPError):
        return f"HTTP {exc.code} {exc.reason}"
    if isinstance(exc, urllib.error.URLError):
        return f"connection error: {exc.reason}"
    return f"{type(exc).__name__}: {exc}"


def check_egress():
    """Query both egress-IP endpoints. Returns (lines, successes)."""
    lines, ok = [], 0

    try:
        data = fetch_json(IPIFY_URL)
        lines.append(f"  api.ipify.org : {data.get('ip', '(no ip field)')}")
        ok += 1
    except Exception as exc:  # noqa: BLE001 - report and continue
        lines.append(f"  api.ipify.org : FAILED ({err_text(exc)})")

    try:
        data = fetch_json(IPINFO_URL)
        parts = [data.get("ip", "(no ip field)")]
        extra = ", ".join(
            str(data[k]) for k in ("city", "region", "country", "org") if data.get(k)
        )
        if extra:
            parts.append(f"({extra})")
        lines.append(f"  ipinfo.io     : {' '.join(parts)}")
        ok += 1
    except Exception as exc:  # noqa: BLE001 - report and continue
        lines.append(f"  ipinfo.io     : FAILED ({err_text(exc)})")

    return lines, ok


def doh_query(base_url, domain):
    """Resolve `domain` (type A) via a DoH JSON endpoint; return list of IPs."""
    query = urllib.parse.urlencode({"name": domain, "type": "A"})
    data = fetch_json(
        f"{base_url}?{query}", headers={"Accept": "application/dns-json"}
    )
    answers = data.get("Answer") or []
    return [a["data"] for a in answers if a.get("type") == 1 and a.get("data")]


def check_doh(domain):
    """Query both DoH resolvers. Returns (lines, successes)."""
    lines, ok = [], 0
    for label, base in (("Cloudflare DoH", CLOUDFLARE_DOH), ("Google DoH    ", GOOGLE_DOH)):
        try:
            ips = doh_query(base, domain)
            if ips:
                lines.append(f"  {label} : {', '.join(ips)}")
                ok += 1
            else:
                lines.append(f"  {label} : no A records returned")
        except Exception as exc:  # noqa: BLE001 - report and continue
            lines.append(f"  {label} : FAILED ({err_text(exc)})")
    return lines, ok


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="egress-check",
        description="Print a compact network egress IP + DNS-over-HTTPS report.",
    )
    parser.add_argument(
        "--domain",
        default="example.com",
        help="test domain for the DoH lookups (default: example.com)",
    )
    args = parser.parse_args(argv)

    now = datetime.now(timezone.utc).astimezone()
    stamp = now.strftime("%Y-%m-%d %H:%M:%S %Z")

    egress_lines, egress_ok = check_egress()
    doh_lines, doh_ok = check_doh(args.domain)

    print("=" * 56)
    print(" egress-check report")
    print(f" {stamp}")
    print("=" * 56)
    print("\n[Egress IP]")
    print("\n".join(egress_lines))
    print(f"\n[DNS over HTTPS — {args.domain} (A)]")
    print("\n".join(doh_lines))
    print()
    total_ok = egress_ok + doh_ok
    print(f"Checks succeeded: {total_ok}/4")

    return 0 if total_ok > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
