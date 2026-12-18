"""Authoritative DDNS + No-IP/DynDNS Intercept DNS Server (UDP & TCP)."""

import socket
import struct
import threading
from typing import Dict

from dnslib import NS, QTYPE, RR, SOA, A, DNSHeader, DNSRecord

from db import Database

INTERCEPT_HOSTS = {
    "dynupdate.no-ip.com",
    "members.dyndns.org",
    "updates.dnsomatic.com",
    "api.dyndns.com",
}


class DNSService:
    """Handles authoritative DDNS records, No-IP/DynDNS interception, and upstream forwarding."""

    def __init__(
        self,
        db: Database,
        domain: str,
        public_ip: str,
        upstream: str,
        allow_forward: bool,
    ) -> None:
        self.db = db
        self.domain = domain.lower().rstrip(".")
        self.public_ip = public_ip
        self.upstream = upstream
        self.allow_forward = allow_forward
        self._lock = threading.Lock()
        self.stats: Dict[str, int] = {
            "total_queries": 0,
            "intercepted": 0,
            "authoritative": 0,
            "forwarded": 0,
        }

    def _inc(self, key: str) -> None:
        with self._lock:
            self.stats["total_queries"] += 1
            self.stats[key] += 1

    def get_stats(self) -> Dict[str, int]:
        with self._lock:
            return dict(self.stats)

    def handle_packet(self, data: bytes) -> bytes:
        req = DNSRecord.parse(data)
        qname = str(req.q.qname).lower().rstrip(".")
        qtype = QTYPE[req.q.qtype]
        reply = DNSRecord(DNSHeader(id=req.header.id, qr=1, aa=1, ra=1), q=req.q)

        # 1. Intercept locked router DDNS endpoints (No-IP / DynDNS)
        if qname in INTERCEPT_HOSTS:
            self._inc("intercepted")
            if qtype in ("A", "ANY"):
                reply.add_answer(RR(req.q.qname, QTYPE.A, rdata=A(self.public_ip), ttl=30))
            return reply.pack()

        # 2. Authoritative zone for our DDNS domain
        if qname == self.domain or qname.endswith("." + self.domain):
            self._inc("authoritative")
            if qtype == "NS" and qname == self.domain:
                reply.add_answer(RR(req.q.qname, QTYPE.NS, rdata=NS(f"ns1.{self.domain}."), ttl=300))
            elif qtype == "SOA" and qname == self.domain:
                reply.add_answer(
                    RR(
                        req.q.qname,
                        QTYPE.SOA,
                        rdata=SOA(f"ns1.{self.domain}.", f"admin.{self.domain}.", (1, 3600, 600, 86400, 60)),
                        ttl=300,
                    )
                )
            elif qtype in ("A", "ANY"):
                if qname in (self.domain, f"ns1.{self.domain}"):
                    reply.add_answer(RR(req.q.qname, QTYPE.A, rdata=A(self.public_ip), ttl=300))
                else:
                    ip_val = self.db.get_ip(qname)
                    if ip_val:
                        reply.add_answer(RR(req.q.qname, QTYPE.A, rdata=A(ip_val), ttl=60))
                    else:
                        reply.header.rcode = 3  # NXDOMAIN
            return reply.pack()

        # 3. Forward general DNS queries when router uses this server as DNS
        if self.allow_forward:
            self._inc("forwarded")
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                sock.settimeout(3.0)
                sock.sendto(data, (self.upstream, 53))
                resp, _ = sock.recvfrom(4096)
                sock.close()
                return resp
            except Exception:
                reply.header.rcode = 2
                return reply.pack()

        with self._lock:
            self.stats["total_queries"] += 1
        reply.header.rcode = 5  # REFUSED
        return reply.pack()


def start_dns_servers(host: str, port: int, service: DNSService) -> None:
    """Start both UDP and TCP DNS listeners in background daemon threads."""

    def udp_loop() -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.bind((host, port))
        print(f"[vinaddns] DNS UDP listening on {host}:{port}", flush=True)
        while True:
            data, addr = sock.recvfrom(4096)
            threading.Thread(
                target=lambda d=data, a=addr: sock.sendto(service.handle_packet(d), a),
                daemon=True,
            ).start()

    def tcp_client(conn: socket.socket) -> None:
        try:
            conn.settimeout(5.0)
            hdr = conn.recv(2)
            if len(hdr) < 2:
                return
            length = struct.unpack("!H", hdr)[0]
            data = b""
            while len(data) < length:
                chunk = conn.recv(length - len(data))
                if not chunk:
                    break
                data += chunk
            if len(data) == length:
                resp = service.handle_packet(data)
                conn.sendall(struct.pack("!H", len(resp)) + resp)
        except Exception:
            pass
        finally:
            conn.close()

    def tcp_loop() -> None:
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((host, port))
        srv.listen(32)
        print(f"[vinaddns] DNS TCP listening on {host}:{port}", flush=True)
        while True:
            conn, _ = srv.accept()
            threading.Thread(target=tcp_client, args=(conn,), daemon=True).start()

    threading.Thread(target=udp_loop, daemon=True).start()
    threading.Thread(target=tcp_loop, daemon=True).start()
