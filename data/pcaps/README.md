# PCAP inbox

Drop `.pcap` / `.pcapng` files here when running the Zeek telemetry container:

```bash
docker compose --profile telemetry up -d
cp sample-traffic.pcap data/pcaps/
```

Processed files move to `data/pcaps/processed/`, and Zeek logs are written to
`data/zeek-logs/<pcap-name>/`.

**Safety:** only use pcaps you generated yourself or from public datasets
(e.g. CIC-IDS2017 capture files). Never capture or replay traffic against
systems you do not own.
