#!/bin/sh
# Zeek telemetry container — "pcap inbox" mode.
#
# Watches /data/inbox for .pcap / .pcapng files, runs Zeek over each one, and
# writes the resulting logs (conn.log, dns.log, http.log, ssl.log, ssh.log, ...)
# to /data/logs/<pcap-name>/. Processed pcaps move to /data/processed/.
#
# This design avoids requiring privileged live capture (NIC promiscuous mode)
# and works on any host; live capture can be added later with `zeek -i <iface>`.
set -e

INBOX=/data/inbox
LOGS=/data/logs
PROCESSED=/data/processed
WORK=/tmp/zeek-work

mkdir -p "$INBOX" "$LOGS" "$PROCESSED" "$WORK"
echo "[zeek-entrypoint] started — watching $INBOX for pcaps"

while true; do
  found=0
  for pcap in "$INBOX"/*.pcap "$INBOX"/*.pcapng; do
    [ -f "$pcap" ] || continue
    found=1
    base=$(basename "$pcap")
    out="$LOGS/${base%.*}"
    mkdir -p "$out"
    echo "[zeek-entrypoint] processing $base"
    (
      cd "$WORK" || exit 1
      # -C: ignore checksums (common in generated pcaps)
      zeek -C -r "$pcap" /zeek/configs/local.zeek || \
        echo "[zeek-entrypoint] zeek exited non-zero for $base (partial logs kept)"
      mv "$WORK"/*.log "$out/" 2>/dev/null || true
      rm -f "$WORK"/*.log
    )
    # Move (not copy) the processed pcap so it is not re-ingested.
    mv "$pcap" "$PROCESSED/$base" 2>/dev/null || true
    echo "[zeek-entrypoint] $base -> $out"
  done
  if [ "$found" -eq 0 ]; then
    sleep 15
  fi
done
