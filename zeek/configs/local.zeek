# Minimal Zeek policy for the CTI platform.
# Phase 5 extends this with the parsers for conn/dns/http/ssl/sh logs that
# the backend ingestion pipeline consumes.

# Keep default logging behaviour (conn.log, dns.log, http.log, ssl.log, ...).
@load base/protocols/conn
@load base/protocols/dns
@load base/protocols/http
@load base/protocols/ssl
@load base/protocols/ssh

# Rotate logs hourly so long-running captures stay manageable.
redef Log::default_rotation_interval = 1hr;
