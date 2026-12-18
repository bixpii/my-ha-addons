#!/usr/bin/env python3
"""VinaDDNS entrypoint: initializes DB, DNS (UDP+TCP), and HTTP Web/DynDNS2 server."""

import argparse
import os
from http.server import ThreadingHTTPServer

from db import Database
from dns_server import DNSService, start_dns_servers
from web_app import make_http_handler


def main() -> None:
    parser = argparse.ArgumentParser(description="VinaDDNS Professional DDNS Platform")
    parser.add_argument("--domain", default=os.getenv("DDNS_DOMAIN", "ddns.example.com"))
    parser.add_argument("--public-ip", default=os.getenv("PUBLIC_IP", "127.0.0.1"))
    parser.add_argument("--dns-host", default="0.0.0.0")
    parser.add_argument("--dns-port", type=int, default=int(os.getenv("DNS_PORT", "53")))
    parser.add_argument("--http-host", default="0.0.0.0")
    parser.add_argument("--http-port", type=int, default=int(os.getenv("HTTP_PORT", "80")))
    parser.add_argument("--upstream", default=os.getenv("UPSTREAM_DNS", "1.1.1.1"))
    parser.add_argument(
        "--allow-forward",
        action="store_true",
        default=os.getenv("ALLOW_FORWARD", "true").lower() == "true",
    )
    parser.add_argument("--db", default=os.getenv("DB_PATH", "./vinaddns.db"))
    parser.add_argument("--admin-user", default=os.getenv("ADMIN_USER", "admin"))
    parser.add_argument("--admin-pass", default=os.getenv("ADMIN_PASS", "admin123"))
    args = parser.parse_args()

    db = Database(args.db)
    db.ensure_admin(args.admin_user, args.admin_pass)

    dns_service = DNSService(db, args.domain, args.public_ip, args.upstream, args.allow_forward)
    start_dns_servers(args.dns_host, args.dns_port, dns_service)

    server = ThreadingHTTPServer(
        (args.http_host, args.http_port),
        make_http_handler(db, dns_service, args.domain, args.public_ip),
    )
    print(
        f"[vinaddns] Web Portal & DynDNS2 listening on http://{args.http_host}:{args.http_port} (domain={args.domain})",
        flush=True,
    )
    server.serve_forever()


if __name__ == "__main__":
    main()
