"""HTTP server for DynDNS2 /nic/update, User Registration/Portal, and Admin Panel."""

import base64
import ipaddress
import json
import urllib.parse
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler
from typing import Any, Dict, Optional

from db import Database
from dns_server import DNSService

HTML_PORTAL = """<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>VinaDDNS — Hệ thống Dynamic DNS Tự Chủ</title>
  <style>
    :root {
      --bg: #0b1020; --panel: #121931; --panel-2: #17203d;
      --border: #26335c; --text: #e6ecff; --muted: #93a3cc;
      --accent: #4f8cff; --ok: #22c55e; --warn: #f59e0b; --err: #ef4444;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, sans-serif;
      background: radial-gradient(1200px 550px at 20% -10%, #1a2750 0%, var(--bg) 60%);
      color: var(--text); min-height: 100vh; padding: 20px;
    }
    .wrap { max-width: 1120px; margin: 0 auto; }
    .topbar {
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
      gap: 12px; margin-bottom: 20px; padding-bottom: 14px; border-bottom: 1px solid var(--border);
    }
    .brand h1 { margin: 0; font-size: 22px; }
    .brand p { margin: 3px 0 0; color: var(--muted); font-size: 13px; }
    .nav-right { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
    .badge {
      padding: 5px 11px; border-radius: 999px; font-size: 12px; font-weight: 600;
      background: var(--panel); border: 1px solid var(--border);
    }
    .badge.ok { border-color: rgba(34,197,94,0.45); color: #86efac; }
    .card {
      background: rgba(18, 25, 49, 0.94); border: 1px solid var(--border);
      border-radius: 14px; padding: 18px; margin-bottom: 16px;
    }
    .card h2 { margin: 0 0 12px; font-size: 13px; text-transform: uppercase; letter-spacing: 0.07em; color: var(--muted); }
    .auth-box { max-width: 440px; margin: 40px auto; }
    .tabs { display: flex; gap: 8px; margin-bottom: 14px; }
    .tabs button { flex: 1; }
    .field { display: flex; flex-direction: column; gap: 5px; margin-bottom: 12px; font-size: 13px; color: var(--muted); }
    input, select, button {
      padding: 10px 12px; border-radius: 9px; border: 1px solid var(--border);
      background: var(--panel-2); color: var(--text); font-size: 14px; outline: none;
    }
    input:focus { border-color: var(--accent); }
    button { cursor: pointer; font-weight: 600; }
    button.primary { background: var(--accent); border-color: var(--accent); color: #fff; }
    button.danger { background: rgba(239,68,68,0.16); border-color: rgba(239,68,68,0.45); color: #fca5a5; }
    button.sm { padding: 5px 10px; font-size: 12px; }
    .grid-4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
    .grid-2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; }
    @media (max-width: 820px) { .grid-4, .grid-2 { grid-template-columns: 1fr; } }
    .stat { background: var(--panel-2); border: 1px solid var(--border); border-radius: 10px; padding: 12px; }
    .stat .k { font-size: 11px; color: var(--muted); text-transform: uppercase; }
    .stat .v { font-size: 20px; font-weight: 700; margin-top: 4px; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th, td { text-align: left; padding: 9px 8px; border-bottom: 1px solid rgba(38,51,92,0.5); }
    th { color: var(--muted); font-weight: 600; }
    .mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
    .msg { margin-top: 10px; padding: 9px 11px; border-radius: 8px; font-size: 13px; display: none; }
    .msg.ok { display: block; background: rgba(34,197,94,0.14); color: #86efac; border: 1px solid rgba(34,197,94,0.35); }
    .msg.err { display: block; background: rgba(239,68,68,0.14); color: #fca5a5; border: 1px solid rgba(239,68,68,0.35); }
    .guide { background: #080d1a; border: 1px solid var(--border); border-radius: 10px; padding: 12px; font-size: 13px; line-height: 1.6; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="topbar">
      <div class="brand">
        <h1>VinaDDNS</h1>
        <p>Hệ thống Dynamic DNS tự chủ — Hỗ trợ No-IP / DynDNS cho Router nhà mạng</p>
      </div>
      <div class="nav-right">
        <span class="badge ok" id="domainBadge">Domain: -</span>
        <span class="badge" id="userBadge" style="display:none;"></span>
        <button id="btnLogout" class="sm danger" style="display:none;" onclick="logout()">Đăng xuất</button>
      </div>
    </div>

    <div id="authSection" class="card auth-box" style="display:none;">
      <div class="tabs">
        <button id="tabLogin" class="primary" onclick="switchTab('login')">Đăng nhập</button>
        <button id="tabReg" onclick="switchTab('register')">Đăng ký</button>
      </div>
      <form id="authForm">
        <div class="field">Username <input id="authUser" required minlength="3" /></div>
        <div class="field" id="emailWrap" style="display:none;">Email (tùy chọn) <input id="authEmail" type="email" /></div>
        <div class="field">Mật khẩu <input id="authPass" type="password" required minlength="6" /></div>
        <button type="submit" class="primary" style="width:100%;" id="authSubmit">Đăng nhập</button>
        <div id="authMsg" class="msg"></div>
      </form>
    </div>

    <div id="appSection" style="display:none;">
      <div id="adminStatsCard" class="card" style="display:none;">
        <h2>Thống kê hệ thống (Admin)</h2>
        <div class="grid-4">
          <div class="stat"><div class="k">Tổng User</div><div class="v" id="stUsers">0</div></div>
          <div class="stat"><div class="k">Tổng Hostname</div><div class="v" id="stHosts">0</div></div>
          <div class="stat"><div class="k">Truy vấn DNS</div><div class="v" id="stDns">0</div></div>
          <div class="stat"><div class="k">Bẻ lái No-IP/DynDNS</div><div class="v" id="stIntercept">0</div></div>
        </div>
      </div>

      <div class="card">
        <h2>Tạo / Cập nhật Hostname DDNS</h2>
        <form id="hostForm" class="grid-4">
          <input id="hSub" placeholder="Tên nhánh (vd: nha1)" required />
          <input id="hUser" placeholder="Username router (vd: nha1)" required />
          <input id="hPass" placeholder="Password router" required />
          <button type="submit" class="primary">Lưu Hostname</button>
        </form>
        <div id="hostMsg" class="msg"></div>
        <div class="guide" style="margin-top:12px;">
          <b>Hướng dẫn cài Router nhà mạng (Viettel / VNPT / FPT):</b>
          1) Đổi <b>Primary DNS</b> trên Router thành <span class="mono" id="guideIp">-</span> &nbsp;|&nbsp;
          2) Vào mục <b>DDNS</b> chọn <b>No-IP</b> hoặc <b>DynDNS</b>, nhập Hostname đầy đủ (<span class="mono" id="guideDomain">nha1.ddns.example.com</span>) + Username/Password vừa tạo ở trên.
        </div>
      </div>

      <div class="card">
        <h2>Danh sách Hostname</h2>
        <table>
          <thead><tr><th>Hostname</th><th>IP hiện tại</th><th>Router User</th><th>Chủ sở hữu</th><th>Cập nhật lúc</th><th>Lượt</th><th>Thao tác</th></tr></thead>
          <tbody id="hostsBody"></tbody>
        </table>
      </div>

      <div id="adminUsersCard" class="card" style="display:none;">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
          <h2 style="margin:0;">Quản trị người dùng &amp; Đăng ký</h2>
          <label style="font-size:13px;display:flex;align-items:center;gap:6px;">
            <input type="checkbox" id="chkReg" onchange="toggleReg()" /> Cho phép đăng ký mới
          </label>
        </div>
        <table>
          <thead><tr><th>ID</th><th>Username</th><th>Email</th><th>Role</th><th>Số Host / Giới hạn</th><th>Trạng thái</th><th>Thao tác</th></tr></thead>
          <tbody id="usersBody"></tbody>
        </table>
      </div>

      <div class="card">
        <h2>Nhật ký cập nhật IP gần đây</h2>
        <table>
          <thead><tr><th>Thời gian</th><th>Hostname</th><th>IP</th><th>Kết quả</th></tr></thead>
          <tbody id="logsBody"></tbody>
        </table>
      </div>
    </div>
  </div>

  <script>
    let authMode = 'login';
    let appInfo = {};

    function switchTab(m) {
      authMode = m;
      document.getElementById('tabLogin').className = m === 'login' ? 'primary' : '';
      document.getElementById('tabReg').className = m === 'register' ? 'primary' : '';
      document.getElementById('emailWrap').style.display = m === 'register' ? 'flex' : 'none';
      document.getElementById('authSubmit').textContent = m === 'login' ? 'Đăng nhập' : 'Đăng ký tài khoản';
      document.getElementById('authMsg').className = 'msg';
    }

    function showMsg(id, ok, text) {
      const el = document.getElementById(id);
      el.className = 'msg ' + (ok ? 'ok' : 'err');
      el.textContent = text;
    }

    async function api(url, method='GET', body=null) {
      const opts = { method, headers: {} };
      if (body !== null) {
        opts.headers['Content-Type'] = 'application/json';
        opts.body = JSON.stringify(body);
      }
      const res = await fetch(url, opts);
      const data = await res.json();
      return { ok: res.ok, data };
    }

    document.getElementById('authForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const url = authMode === 'login' ? '/api/auth/login' : '/api/auth/register';
      const payload = {
        username: document.getElementById('authUser').value.trim(),
        email: document.getElementById('authEmail').value.trim(),
        password: document.getElementById('authPass').value,
      };
      const { ok, data } = await api(url, 'POST', payload);
      if (ok && data.ok) {
        await init();
      } else {
        showMsg('authMsg', false, data.error || 'Thao tác thất bại');
      }
    });

    document.getElementById('hostForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      let sub = document.getElementById('hSub').value.trim().toLowerCase();
      if (!sub.includes('.')) sub = sub + '.' + appInfo.domain;
      const { ok, data } = await api('/api/hosts', 'POST', {
        hostname: sub,
        router_username: document.getElementById('hUser').value.trim(),
        router_password: document.getElementById('hPass').value,
      });
      showMsg('hostMsg', ok && data.ok, data.message || data.error || 'Done');
      if (ok && data.ok) { e.target.reset(); await loadDashboard(); }
    });

    async function delHost(hostname) {
      await api('/api/hosts?hostname=' + encodeURIComponent(hostname), 'DELETE');
      await loadDashboard();
    }

    async function toggleUser(id, active, maxHosts) {
      await api('/api/admin/users', 'POST', { user_id: id, is_active: active ? 0 : 1, max_hosts: maxHosts });
      await loadDashboard();
    }

    async function toggleReg() {
      const val = document.getElementById('chkReg').checked ? '1' : '0';
      await api('/api/admin/settings', 'POST', { allow_registration: val });
    }

    async function logout() {
      await api('/api/auth/logout', 'POST', {});
      await init();
    }

    async function loadDashboard() {
      const { ok, data } = await api('/api/dashboard');
      if (!ok) return;
      const tb = document.getElementById('hostsBody');
      tb.innerHTML = '';
      for (const h of data.hosts) {
        const tr = document.createElement('tr');
        tr.innerHTML = `
          <td class="mono">${h.hostname}</td>
          <td class="mono">${h.ip || '-'}</td>
          <td class="mono">${h.router_username}</td>
          <td>${h.owner}</td>
          <td>${h.last_updated || '-'}</td>
          <td>${h.update_count}</td>
          <td><button class="sm danger" onclick="delHost('${h.hostname}')">Xóa</button></td>
        `;
        tb.appendChild(tr);
      }

      const lb = document.getElementById('logsBody');
      lb.innerHTML = '';
      for (const l of data.logs) {
        const tr = document.createElement('tr');
        tr.innerHTML = `<td>${l.created_at}</td><td class="mono">${l.hostname}</td><td class="mono">${l.ip}</td><td>${l.detail}</td>`;
        lb.appendChild(tr);
      }

      if (data.admin) {
        document.getElementById('adminStatsCard').style.display = 'block';
        document.getElementById('adminUsersCard').style.display = 'block';
        document.getElementById('stUsers').textContent = data.admin.users.length;
        document.getElementById('stHosts').textContent = data.hosts.length;
        document.getElementById('stDns').textContent = data.admin.dns_stats.total_queries;
        document.getElementById('stIntercept').textContent = data.admin.dns_stats.intercepted;
        document.getElementById('chkReg').checked = data.admin.allow_registration === '1';

        const ub = document.getElementById('usersBody');
        ub.innerHTML = '';
        for (const u of data.admin.users) {
          const tr = document.createElement('tr');
          const btn = u.role === 'admin' ? '-' :
            `<button class="sm" onclick="toggleUser(${u.id}, ${u.is_active}, ${u.max_hosts})">${u.is_active ? 'Khóa' : 'Mở'}</button>`;
          tr.innerHTML = `
            <td>${u.id}</td><td class="mono">${u.username}</td><td>${u.email || '-'}</td>
            <td>${u.role}</td><td>${u.host_count} / ${u.max_hosts}</td>
            <td>${u.is_active ? 'Hoạt động' : 'Đã khóa'}</td><td>${btn}</td>
          `;
          ub.appendChild(tr);
        }
      }
    }

    async function init() {
      const { data } = await api('/api/me');
      appInfo = data;
      document.getElementById('domainBadge').textContent = 'Domain: ' + data.domain;
      document.getElementById('guideIp').textContent = data.public_ip;
      document.getElementById('guideDomain').textContent = 'nha1.' + data.domain;

      if (!data.user) {
        document.getElementById('authSection').style.display = 'block';
        document.getElementById('appSection').style.display = 'none';
        document.getElementById('userBadge').style.display = 'none';
        document.getElementById('btnLogout').style.display = 'none';
        document.getElementById('tabReg').style.display = data.allow_registration ? 'block' : 'none';
      } else {
        document.getElementById('authSection').style.display = 'none';
        document.getElementById('appSection').style.display = 'block';
        document.getElementById('userBadge').style.display = 'inline-block';
        document.getElementById('userBadge').textContent = `${data.user.username} (${data.user.role})`;
        document.getElementById('btnLogout').style.display = 'inline-block';
        await loadDashboard();
      }
    }

    init();
  </script>
</body>
</html>
"""


def is_public_ipv4(ip_str: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip_str)
        return addr.version == 4 and not (addr.is_private or addr.is_loopback or addr.is_link_local)
    except ValueError:
        return False


def make_http_handler(db: Database, dns_service: DNSService, domain: str, public_ip: str):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def _send_text(self, text: str, status: int = 200) -> None:
            raw = text.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _send_json(self, payload: Dict[str, Any], status: int = 200, cookie: Optional[str] = None) -> None:
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            if cookie is not None:
                self.send_header("Set-Cookie", cookie)
            self.end_headers()
            self.wfile.write(raw)

        def _read_json(self) -> Dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0") or 0)
            if length <= 0:
                return {}
            return json.loads(self.rfile.read(length).decode("utf-8"))

        def _current_user(self) -> Optional[Dict[str, Any]]:
            raw_cookie = self.headers.get("Cookie", "")
            if not raw_cookie:
                return None
            c = SimpleCookie()
            c.load(raw_cookie)
            if "vinaddns_sid" not in c:
                return None
            return db.get_user_by_session(c["vinaddns_sid"].value)

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)

            if parsed.path in ("/nic/update", "/v3/update", "/update"):
                auth = self.headers.get("Authorization", "")
                if not auth.startswith("Basic "):
                    self._send_text("badauth", status=401)
                    return
                try:
                    r_user, r_pwd = base64.b64decode(auth[6:]).decode("utf-8").split(":", 1)
                except Exception:
                    self._send_text("badauth", status=401)
                    return

                qs = urllib.parse.parse_qs(parsed.query)
                hostname = (qs.get("hostname") or [""])[0].strip()
                if not hostname:
                    self._send_text("notfqdn", status=200)
                    return

                myip = (qs.get("myip") or [""])[0].strip()
                if not is_public_ipv4(myip):
                    xff = self.headers.get("X-Forwarded-For", "").split(",")[0].strip()
                    xri = self.headers.get("X-Real-IP", "").strip()
                    myip = xff or xri or self.client_address[0]

                self._send_text(db.update_ip(hostname, r_user, r_pwd, myip), status=200)
                return

            if parsed.path == "/":
                raw = HTML_PORTAL.encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return

            if parsed.path == "/api/me":
                user = self._current_user()
                self._send_json(
                    {
                        "domain": domain,
                        "public_ip": public_ip,
                        "allow_registration": db.get_setting("allow_registration", "1") == "1",
                        "user": (
                            {
                                "id": user["id"],
                                "username": user["username"],
                                "role": user["role"],
                                "max_hosts": user["max_hosts"],
                            }
                            if user
                            else None
                        ),
                    }
                )
                return

            if parsed.path == "/api/dashboard":
                user = self._current_user()
                if not user:
                    self._send_json({"error": "Unauthorized"}, status=401)
                    return
                is_admin = user["role"] == "admin"
                hosts = db.list_hosts(None if is_admin else user["id"])
                logs = db.list_audit_logs(None if is_admin else user["id"], limit=40)
                resp: Dict[str, Any] = {"hosts": hosts, "logs": logs}
                if is_admin:
                    resp["admin"] = {
                        "users": db.list_users(),
                        "dns_stats": dns_service.get_stats(),
                        "allow_registration": db.get_setting("allow_registration", "1"),
                    }
                self._send_json(resp)
                return

            self._send_text("Not found", status=404)

        def do_POST(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            body = self._read_json()

            if parsed.path == "/api/auth/register":
                if db.get_setting("allow_registration", "1") != "1":
                    self._send_json({"error": "Đăng ký hiện đang tạm đóng."}, status=403)
                    return
                ok, msg = db.create_user(
                    body.get("username", ""), body.get("email", ""), body.get("password", "")
                )
                if not ok:
                    self._send_json({"error": msg}, status=400)
                    return
                user = db.authenticate_user(body.get("username", ""), body.get("password", ""))
                token = db.create_session(user["id"]) if user else ""
                cookie = f"vinaddns_sid={token}; Path=/; HttpOnly; SameSite=Lax"
                self._send_json({"ok": True}, cookie=cookie)
                return

            if parsed.path == "/api/auth/login":
                user = db.authenticate_user(body.get("username", ""), body.get("password", ""))
                if not user:
                    self._send_json({"error": "Sai tài khoản hoặc mật khẩu (hoặc tài khoản đã bị khóa)."}, status=401)
                    return
                token = db.create_session(user["id"])
                cookie = f"vinaddns_sid={token}; Path=/; HttpOnly; SameSite=Lax"
                self._send_json({"ok": True}, cookie=cookie)
                return

            if parsed.path == "/api/auth/logout":
                raw_cookie = self.headers.get("Cookie", "")
                if raw_cookie:
                    c = SimpleCookie()
                    c.load(raw_cookie)
                    if "vinaddns_sid" in c:
                        db.delete_session(c["vinaddns_sid"].value)
                self._send_json({"ok": True}, cookie="vinaddns_sid=; Path=/; Max-Age=0; HttpOnly")
                return

            user = self._current_user()
            if not user:
                self._send_json({"error": "Unauthorized"}, status=401)
                return
            is_admin = user["role"] == "admin"

            if parsed.path == "/api/hosts":
                ok, msg = db.create_or_update_host(
                    user_id=user["id"],
                    hostname=body.get("hostname", ""),
                    router_username=body.get("router_username", ""),
                    router_password=body.get("router_password", ""),
                    is_admin=is_admin,
                    max_hosts=user["max_hosts"],
                )
                self._send_json({"ok": ok, "message": msg, "error": None if ok else msg}, status=200 if ok else 400)
                return

            if parsed.path == "/api/admin/users":
                if not is_admin:
                    self._send_json({"error": "Forbidden"}, status=403)
                    return
                db.update_user_admin(
                    int(body.get("user_id", 0)),
                    int(body.get("is_active", 1)),
                    int(body.get("max_hosts", 5)),
                )
                self._send_json({"ok": True})
                return

            if parsed.path == "/api/admin/settings":
                if not is_admin:
                    self._send_json({"error": "Forbidden"}, status=403)
                    return
                if "allow_registration" in body:
                    db.set_setting("allow_registration", "1" if body["allow_registration"] == "1" else "0")
                self._send_json({"ok": True})
                return

            self._send_json({"error": "Not found"}, status=404)

        def do_DELETE(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            user = self._current_user()
            if not user:
                self._send_json({"error": "Unauthorized"}, status=401)
                return
            if parsed.path == "/api/hosts":
                qs = urllib.parse.parse_qs(parsed.query)
                hostname = (qs.get("hostname") or [""])[0].strip()
                ok = db.delete_host(hostname, user["id"], is_admin=(user["role"] == "admin"))
                self._send_json({"ok": ok}, status=200 if ok else 404)
                return
            self._send_json({"error": "Not found"}, status=404)

    return Handler
