# egress-check

A tiny command-line tool that prints a compact report of your machine's
network egress and DNS behaviour — handy when you're behind a proxy, a VPN,
or split-DNS rules and want to see what the outside world actually sees.

It checks:

- **Egress IP** — your public IP as reported by two independent endpoints
  ([api.ipify.org](https://api.ipify.org) and [ipinfo.io](https://ipinfo.io),
  the latter with rough location/ISP info when available).
- **DNS over HTTPS** — A-record answers for a test domain from both
  Cloudflare DoH (`cloudflare-dns.com`) and Google DoH (`dns.google`),
  so you can spot resolver disagreement or filtering at a glance.

Every check is independent: if one endpoint is unreachable, that line is
marked `FAILED` with the reason and the rest of the report still prints.

## Requirements

- Python 3.9+
- No third-party packages — standard library only (`urllib`).

## Usage

```sh
python3 egress_check.py
python3 egress_check.py --domain openai.com
python3 egress_check.py --help
```

Exit code is `0` if at least one check succeeded, `1` if everything failed.

## Sample output

```
========================================================
 egress-check report
 2026-12-06 10:41:03 EST
========================================================

[Egress IP]
  api.ipify.org : 203.0.113.42
  ipinfo.io     : 203.0.113.42 (Seattle, Washington, US, AS7922 Comcast Cable)

[DNS over HTTPS — example.com (A)]
  Cloudflare DoH : 104.20.23.154, 172.66.147.243
  Google DoH     : 104.20.23.154, 172.66.147.243

Checks succeeded: 4/4
```

## License

MIT — see [LICENSE](LICENSE). Copyright © 2026 beihaiyouyu.
