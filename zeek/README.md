# Zeek telemetry container

Processes PCAP files through [Zeek](https://zeek.org) and emits the standard
logs (`conn.log`, `dns.log`, `http.log`, `ssl.log`, `ssh.log`) that the
backend ingestion pipeline (Phase 5) parses.

## Usage

```bash
# Start with the telemetry profile
docker compose --profile telemetry up --build

# Feed it traffic (never capture or attack real systems — use synthetic pcaps)
cp your-sample.pcap data/pcaps/

# Logs appear here
ls data/zeek-logs/your-sample/
```

## Modes

| Mode | Status | Notes |
|------|--------|-------|
| PCAP inbox (default) | ✅ Phase 1 | Portable, no privileges needed |
| Live capture (`zeek -i eth0`) | Planned | Requires `network_mode: host` + `CAP_NET_RAW` |

## Image override

The default image is `zeek/zeek:latest`. If your registry/mirror differs:

```bash
ZEEK_IMAGE=your-registry/zeek:6.0 docker compose --profile telemetry up
```
