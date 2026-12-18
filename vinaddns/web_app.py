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
  <title>VinaDDNS — Quản lý tên miền động</title>
  <style>
    :root {
      --bg: #090e1a; --panel: #11182b; --panel-2: #17213a; --panel-3: #0d1424;
      --border: #253358; --text: #edf2ff; --muted: #8fa1cb;
      --accent: #3b82f6; --accent-hover: #2563eb; --ok: #22c55e; --warn: #f59e0b; --err: #ef4444;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, sans-serif;
      background: radial-gradient(1100px 520px at 15% -10%, #19284f 0%, var(--bg) 62%);
      color: var(--text); min-height: 100vh; padding: 18px;
    }
    .wrap { max-width: 1240px; margin: 0 auto; }
    .topbar {
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
      gap: 12px; margin-bottom: 18px; padding: 14px 18px; border-radius: 14px;
      background: rgba(17, 24, 43, 0.9); border: 1px solid var(--border);
    }
    .brand { display: flex; align-items: center; gap: 12px; cursor: pointer; }
    .logo {
      width: 38px; height: 38px; border-radius: 10px; display: grid; place-items: center;
      background: linear-gradient(135deg, #3b82f6, #06b6d4); font-weight: 800; font-size: 16px; color: #fff;
    }
    .brand h1 { margin: 0; font-size: 19px; letter-spacing: -0.01em; }
    .brand p { margin: 2px 0 0; color: var(--muted); font-size: 12px; }
    .nav-right { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
    .badge {
      padding: 5px 11px; border-radius: 999px; font-size: 12px; font-weight: 600;
      background: var(--panel-2); border: 1px solid var(--border); color: var(--text);
      display: inline-flex; align-items: center; gap: 6px;
    }
    .badge.ok { border-color: rgba(34,197,94,0.45); background: rgba(34,197,94,0.12); color: #86efac; }
    .badge.warn { border-color: rgba(245,158,11,0.45); background: rgba(245,158,11,0.12); color: #fcd34d; }
    .card {
      background: rgba(17, 24, 43, 0.94); border: 1px solid var(--border);
      border-radius: 14px; padding: 18px; margin-bottom: 16px;
    }
    .card-title {
      margin: 0 0 14px; font-size: 13px; text-transform: uppercase; letter-spacing: 0.06em;
      color: var(--muted); display: flex; justify-content: space-between; align-items: center; gap: 8px;
    }
    .auth-box { max-width: 430px; margin: 54px auto; }
    .tabs { display: flex; gap: 8px; margin-bottom: 14px; }
    .tabs button { flex: 1; }
    .field { display: flex; flex-direction: column; gap: 5px; margin-bottom: 11px; font-size: 12px; color: var(--muted); font-weight: 600; }
    input, select, button {
      padding: 9px 11px; border-radius: 9px; border: 1px solid var(--border);
      background: var(--panel-2); color: var(--text); font-size: 13px; outline: none;
      font-family: inherit;
    }
    input:focus, select:focus { border-color: var(--accent); }
    input[readonly] { opacity: 0.92; background: var(--panel-3); }
    button { cursor: pointer; font-weight: 600; transition: 0.15s ease; }
    button:hover { filter: brightness(1.08); }
    button.primary { background: var(--accent); border-color: var(--accent); color: #fff; }
    button.ghost { background: transparent; border-color: var(--border); color: var(--muted); }
    button.ghost:hover { color: var(--text); border-color: var(--accent); }
    button.danger { background: rgba(239,68,68,0.16); border-color: rgba(239,68,68,0.45); color: #fca5a5; }
    button.sm { padding: 5px 10px; font-size: 12px; border-radius: 7px; }
    .layout { display: grid; grid-template-columns: 300px 1fr; gap: 16px; align-items: start; }
    @media (max-width: 960px) { .layout { grid-template-columns: 1fr; } }
    .sidebar-menu { display: flex; flex-direction: column; gap: 6px; margin-bottom: 16px; }
    .menu-btn {
      width: 100%; text-align: left; padding: 10px 12px; border-radius: 10px;
      background: transparent; border: 1px solid transparent; color: var(--muted);
      display: flex; justify-content: space-between; align-items: center; font-size: 13px;
    }
    .menu-btn.active { background: rgba(59,130,246,0.14); border-color: rgba(59,130,246,0.4); color: #93c5fd; }
    .menu-btn:hover { background: var(--panel-2); color: var(--text); }
    .grid-4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 16px; }
    .grid-2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; }
    @media (max-width: 780px) { .grid-4, .grid-2 { grid-template-columns: 1fr; } }
    .stat { background: var(--panel-2); border: 1px solid var(--border); border-radius: 12px; padding: 13px; }
    .stat .k { font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }
    .stat .v { font-size: 22px; font-weight: 700; margin-top: 5px; }
    .toolbar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 12px; }
    .toolbar-group { display: flex; align-items: center; gap: 8px; font-size: 13px; color: var(--muted); }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th, td { text-align: left; padding: 10px 9px; border-bottom: 1px solid rgba(37,51,88,0.55); }
    th { color: var(--muted); font-weight: 600; font-size: 12px; }
    tbody tr.clickable:hover { background: rgba(59,130,246,0.08); }
    .host-link {
      color: #60a5fa; font-weight: 600; text-decoration: none; cursor: pointer;
      display: inline-flex; align-items: center; gap: 6px;
    }
    .host-link:hover { text-decoration: underline; color: #93c5fd; }
    .mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
    .msg { margin-top: 10px; padding: 9px 11px; border-radius: 8px; font-size: 12px; display: none; }
    .msg.ok { display: block; background: rgba(34,197,94,0.14); color: #86efac; border: 1px solid rgba(34,197,94,0.35); }
    .msg.err { display: block; background: rgba(239,68,68,0.14); color: #fca5a5; border: 1px solid rgba(239,68,68,0.35); }
    .pagination { display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-top: 12px; font-size: 12px; color: var(--muted); flex-wrap: wrap; }
    .detail-grid { display: grid; grid-template-columns: 280px 1fr; gap: 16px; }
    @media (max-width: 820px) { .detail-grid { grid-template-columns: 1fr; } }
    .cfg-tabs { display: flex; flex-direction: column; gap: 8px; }
    .cfg-tab {
      text-align: left; padding: 12px; border-radius: 10px; border: 1px solid var(--border);
      background: var(--panel-3); color: var(--muted); font-size: 13px; line-height: 1.45;
    }
    .cfg-tab.active {
      background: rgba(59,130,246,0.14); border-color: var(--accent); color: var(--text);
    }
    .kv-row { display: grid; grid-template-columns: 150px 1fr auto; gap: 8px; align-items: center; margin-bottom: 10px; }
    @media (max-width: 600px) { .kv-row { grid-template-columns: 1fr; } }
    .kv-label { font-size: 12px; color: var(--muted); font-weight: 600; }
    .info-table td:first-child { width: 180px; color: var(--muted); font-weight: 600; }
    .inline-group { display: flex; gap: 6px; align-items: center; }
    .inline-group input { flex: 1; min-width: 0; }
    .breadcrumb { display: flex; align-items: center; gap: 8px; font-size: 13px; color: var(--muted); margin-bottom: 14px; }
    .toast {
      position: fixed; bottom: 20px; right: 20px; background: #1e293b; color: #f8fafc;
      border: 1px solid var(--accent); padding: 9px 14px; border-radius: 10px;
      font-size: 13px; font-weight: 600; display: none; z-index: 999;
    }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="topbar">
      <div class="brand" onclick="goList()">
        <div class="logo">VD</div>
        <div>
          <h1>VinaDDNS</h1>
          <p>Hệ thống Dynamic DNS tự chủ — Danh sách &amp; Cấu hình tên miền</p>
        </div>
      </div>
      <div class="nav-right">
        <span class="badge ok" id="domainBadge">Domain: -</span>
        <span class="badge" id="userBadge" style="display:none;"></span>
        <button id="btnLogout" class="sm danger" style="display:none;" onclick="logout()">Đăng xuất</button>
      </div>
    </div>

    <div id="authSection" class="card auth-box" style="display:none;">
      <div class="tabs">
        <button id="tabLogin" class="primary" onclick="switchAuthTab('login')">Đăng nhập</button>
        <button id="tabReg" onclick="switchAuthTab('register')">Đăng ký</button>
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
      <div class="layout">
        <aside>
          <div class="card" style="padding:12px;">
            <div class="sidebar-menu">
              <button class="menu-btn active" id="navDomains" onclick="switchView('list')">
                <span>Danh sách tên miền</span>
                <span class="badge" id="hostCountBadge">0</span>
              </button>
              <button class="menu-btn" id="navLogs" onclick="switchView('logs')">
                <span>Lịch sử cập nhật IP</span>
              </button>
              <button class="menu-btn" id="navDns" style="display:none;" onclick="switchView('dns')">
                <span>Truy vấn DNS (Live)</span>
              </button>
              <button class="menu-btn" id="navAdmin" style="display:none;" onclick="switchView('admin')">
                <span>Quản trị hệ thống</span>
              </button>
            </div>

            <div style="border-top:1px solid var(--border);padding-top:14px;">
              <div class="card-title" style="margin-bottom:10px;">Tạo hostname mới</div>
              <form id="hostForm">
                <div class="field">
                  Tên nhánh (Hostname)
                  <input id="hSub" placeholder="vd: nha1, cam_kho" required oninput="updatePreview()" />
                </div>
                <div class="field">
                  Tên miền
                  <select id="hDomainSelect" onchange="updatePreview()"></select>
                </div>
                <div class="field">
                  Xem trước
                  <input id="hPreview" class="mono" readonly placeholder="ten.ddns.bixpii.com" />
                </div>
                <div class="field">
                  Tên đăng nhập (Router / NVR)
                  <input id="hUser" placeholder="vd: nha1" required />
                </div>
                <div class="field">
                  Mật khẩu (Router / NVR)
                  <div class="inline-group">
                    <input id="hPass" placeholder="Mật khẩu hoặc bấm Tạo" required />
                    <button type="button" class="sm ghost" onclick="genPass('hPass')">Tạo</button>
                  </div>
                </div>
                <button type="submit" class="primary" style="width:100%;">Tạo tên miền</button>
                <div id="hostMsg" class="msg"></div>
              </form>
            </div>
          </div>
        </aside>

        <main>
          <div id="adminStatsCard" class="grid-4" style="display:none;">
            <div class="stat"><div class="k">Tổng User</div><div class="v" id="stUsers">0</div></div>
            <div class="stat"><div class="k">Tổng Hostname</div><div class="v" id="stHosts">0</div></div>
            <div class="stat"><div class="k">Truy vấn DNS</div><div class="v" id="stDns">0</div></div>
            <div class="stat"><div class="k">Bẻ lái No-IP/DynDNS</div><div class="v" id="stIntercept">0</div></div>
          </div>

          <div id="viewList" class="card">
            <div class="card-title">
              <span>Danh sách tên miền của tôi</span>
              <button class="sm ghost" onclick="loadDashboard()">Làm mới</button>
            </div>
            <div class="toolbar">
              <div class="toolbar-group">
                Hiển thị
                <select id="pageSize" onchange="page=1;renderHostList()">
                  <option value="10">10</option>
                  <option value="25">25</option>
                  <option value="50">50</option>
                  <option value="100">100</option>
                </select>
                dòng
              </div>
              <div class="toolbar-group">
                Tìm kiếm:
                <input id="searchInput" placeholder="Tên miền hoặc IP..." oninput="page=1;renderHostList()" />
              </div>
            </div>
            <div style="overflow-x:auto;">
              <table>
                <thead>
                  <tr>
                    <th>Hostname</th>
                    <th>IP</th>
                    <th>Ngày đăng ký</th>
                    <th>Cập nhật lần cuối</th>
                    <th>Trạng thái</th>
                  </tr>
                </thead>
                <tbody id="hostsBody"></tbody>
              </table>
            </div>
            <div class="pagination">
              <span id="pageInfo">Hiển thị 0 đến 0 của 0 mục</span>
              <div class="inline-group">
                <button class="sm ghost" onclick="changePage(-1)">Trước</button>
                <span id="pageNum" class="badge">1</span>
                <button class="sm ghost" onclick="changePage(1)">Sau</button>
              </div>
            </div>
          </div>

          <div id="viewDetail" style="display:none;">
            <div class="breadcrumb">
              <button class="sm ghost" onclick="goList()">← Quay lại danh sách</button>
              <span>/</span>
              <span class="mono" id="bcHost" style="color:var(--text);font-weight:600;"></span>
            </div>

            <div class="card">
              <div class="card-title">
                <span>Thông tin hostname <span id="detTitle" class="mono" style="color:var(--text);text-transform:none;"></span></span>
                <span class="badge ok" id="detStatus">Active</span>
              </div>
              <table class="info-table">
                <tbody>
                  <tr><td>Trạng thái</td><td><span class="badge ok" id="detBadge">Active</span></td></tr>
                  <tr>
                    <td>Hostname</td>
                    <td class="inline-group">
                      <span class="mono" id="detHost" style="font-weight:700;"></span>
                      <button class="sm ghost" onclick="copyText(currentHost.hostname)">Copy</button>
                    </td>
                  </tr>
                  <tr>
                    <td>IP hiện tại</td>
                    <td class="inline-group">
                      <span class="mono" id="detIp"></span>
                      <button class="sm ghost" id="btnCopyIp" onclick="copyText(currentHost.ip)">Copy</button>
                    </td>
                  </tr>
                  <tr><td>Ngày tạo</td><td id="detCreated">-</td></tr>
                  <tr><td>Cập nhật lần cuối</td><td id="detUpdated">-</td></tr>
                  <tr><td>Chủ sở hữu</td><td id="detOwner">-</td></tr>
                </tbody>
              </table>
            </div>

            <div class="card">
              <div class="card-title"><span>Thông tin cấu hình</span></div>
              <div class="detail-grid">
                <div class="cfg-tabs">
                  <button type="button" class="cfg-tab active" id="cfgTab1" onclick="switchCfgTab(1)">
                    <b>1. Thiết bị OEM, HIKVISION, DAHUA</b><br/>
                    <span style="font-size:12px;">Và các thiết bị cho phép nhập IP / Server DynDNS</span>
                  </button>
                  <button type="button" class="cfg-tab" id="cfgTab2" onclick="switchCfgTab(2)">
                    <b>2. Router &amp; thiết bị khác</b><br/>
                    <span style="font-size:12px;">Cho phép cấu hình DNS Server (No-IP / DynDNS mặc định)</span>
                  </button>
                </div>
                <div>
                  <div class="kv-row">
                    <div class="kv-label">DDNS Type</div>
                    <input id="cfgType" readonly />
                    <span></span>
                  </div>
                  <div class="kv-row">
                    <div class="kv-label" id="cfgServerLabel">IP Máy Chủ</div>
                    <input id="cfgServer" class="mono" readonly />
                    <button class="sm ghost" onclick="copyInput('cfgServer')">Copy</button>
                  </div>
                  <div class="kv-row">
                    <div class="kv-label">Tên miền</div>
                    <input id="cfgDomain" class="mono" readonly />
                    <button class="sm ghost" onclick="copyInput('cfgDomain')">Copy</button>
                  </div>
                  <div class="kv-row">
                    <div class="kv-label">Tên đăng nhập</div>
                    <input id="cfgUser" class="mono" readonly />
                    <button class="sm ghost" onclick="copyInput('cfgUser')">Copy</button>
                  </div>
                  <div class="kv-row">
                    <div class="kv-label">Mật khẩu</div>
                    <input id="cfgPass" class="mono" readonly />
                    <button class="sm ghost" onclick="copyInput('cfgPass')">Copy</button>
                  </div>
                  <div id="cfgPassNote" style="font-size:12px;color:var(--warn);margin-top:6px;display:none;">
                    Tên miền này được tạo trước bản cập nhật nên chưa lưu bản rõ của mật khẩu. Hãy đặt lại mật khẩu bên dưới để hiển thị và sao chép nhanh.
                  </div>
                </div>
              </div>
            </div>

            <div class="card">
              <div class="card-title"><span>Đổi thông số đăng nhập Router / NVR</span></div>
              <form id="editHostForm" class="grid-2" style="align-items:end;">
                <div class="field" style="margin:0;">
                  Tên đăng nhập mới
                  <input id="editUser" required />
                </div>
                <div class="field" style="margin:0;">
                  Mật khẩu mới
                  <div class="inline-group">
                    <input id="editPass" required />
                    <button type="button" class="sm ghost" onclick="genPass('editPass')">Ngẫu nhiên</button>
                    <button type="submit" class="primary sm">Cập nhật</button>
                  </div>
                </div>
              </form>
              <div id="editMsg" class="msg"></div>
            </div>

            <div class="card">
              <div class="card-title"><span>Lịch sử cập nhật của tên miền này</span></div>
              <table>
                <thead><tr><th>Thời gian</th><th>IP</th><th>Kết quả</th></tr></thead>
                <tbody id="detLogsBody"></tbody>
              </table>
              <div style="display:flex;justify-content:flex-end;margin-top:16px;">
                <button class="danger" onclick="deleteCurrentHost()">Xóa tên miền này</button>
              </div>
            </div>
          </div>

          <div id="viewLogs" class="card" style="display:none;">
            <div class="card-title"><span>Nhật ký cập nhật IP gần đây</span></div>
            <table>
              <thead><tr><th>Thời gian</th><th>Hostname</th><th>IP</th><th>Kết quả</th></tr></thead>
              <tbody id="logsBody"></tbody>
            </table>
          </div>

          <div id="viewDns" class="card" style="display:none;">
            <div class="card-title">
              <span>Nhật ký truy vấn DNS (giống AdGuard)</span>
              <div class="inline-group">
                <label style="font-size:12px;display:flex;align-items:center;gap:5px;text-transform:none;cursor:pointer;">
                  <input type="checkbox" id="chkDnsAuto" checked onchange="toggleDnsAuto()" /> Tự động (3s)
                </label>
                <button class="sm ghost" onclick="loadDnsLogs()">Làm mới</button>
                <button class="sm danger" onclick="clearDnsLogs()">Xóa log</button>
              </div>
            </div>
            <div class="toolbar">
              <div class="toolbar-group">
                Loại:
                <select id="dnsFilterAction" onchange="renderDnsLogs()">
                  <option value="">Tất cả</option>
                  <option value="intercepted">Bẻ lái No-IP / DynDNS</option>
                  <option value="authoritative">DDNS nội bộ</option>
                  <option value="forwarded">Chuyển tiếp (1.1.1.1)</option>
                  <option value="refused">Từ chối</option>
                </select>
              </div>
              <div class="toolbar-group">
                Tìm kiếm:
                <input id="dnsSearch" placeholder="Domain hoặc IP client..." oninput="renderDnsLogs()" />
              </div>
            </div>
            <div style="overflow-x:auto;">
              <table>
                <thead>
                  <tr>
                    <th>Thời gian</th>
                    <th>Client IP</th>
                    <th>Domain truy vấn</th>
                    <th>Loại</th>
                    <th>Xử lý</th>
                    <th>Kết quả</th>
                    <th>Tốc độ</th>
                  </tr>
                </thead>
                <tbody id="dnsLogsBody"></tbody>
              </table>
            </div>
          </div>

          <div id="viewAdmin" class="card" style="display:none;">
            <div class="card-title">
              <span>Quản trị người dùng &amp; Đăng ký</span>
              <label style="font-size:12px;display:flex;align-items:center;gap:6px;text-transform:none;">
                <input type="checkbox" id="chkReg" onchange="toggleReg()" /> Cho phép đăng ký mới
              </label>
            </div>
            <table>
              <thead><tr><th>ID</th><th>Username</th><th>Email</th><th>Role</th><th>Số Host / Giới hạn</th><th>Trạng thái</th><th>Thao tác</th></tr></thead>
              <tbody id="usersBody"></tbody>
            </table>
          </div>
        </main>
      </div>
    </div>
  </div>
  <div id="toast" class="toast"></div>

  <script>
    let authMode = 'login';
    let appInfo = {};
    let dashData = { hosts: [], logs: [] };
    let currentView = 'list';
    let currentHost = null;
    let cfgTab = 1;
    let page = 1;

    function esc(s) {
      return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    }

    function showToast(text) {
      const t = document.getElementById('toast');
      t.textContent = text;
      t.style.display = 'block';
      clearTimeout(window._toastTimer);
      window._toastTimer = setTimeout(() => { t.style.display = 'none'; }, 2000);
    }

    function copyText(text) {
      if (!text) return;
      navigator.clipboard?.writeText(text).then(() => showToast('Đã sao chép: ' + text));
    }

    function copyInput(id) {
      const val = document.getElementById(id).value;
      if (val && !val.startsWith('(')) copyText(val);
    }

    function genPass(targetId) {
      const chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
      let out = '';
      for (let i = 0; i < 10; i++) out += chars[Math.floor(Math.random() * chars.length)];
      document.getElementById(targetId).value = out;
    }

    function switchAuthTab(m) {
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

    function updatePreview() {
      const sub = document.getElementById('hSub').value.trim().toLowerCase().replace(/\\.+$/, '');
      const dom = document.getElementById('hDomainSelect').value;
      document.getElementById('hPreview').value = sub ? `${sub}.${dom}` : '';
    }

    function switchView(view, hostName=null) {
      currentView = view;
      document.getElementById('viewList').style.display = view === 'list' ? 'block' : 'none';
      document.getElementById('viewDetail').style.display = view === 'detail' ? 'block' : 'none';
      document.getElementById('viewLogs').style.display = view === 'logs' ? 'block' : 'none';
      document.getElementById('viewDns').style.display = view === 'dns' ? 'block' : 'none';
      document.getElementById('viewAdmin').style.display = view === 'admin' ? 'block' : 'none';

      document.getElementById('navDomains').className = 'menu-btn' + (view === 'list' || view === 'detail' ? ' active' : '');
      document.getElementById('navLogs').className = 'menu-btn' + (view === 'logs' ? ' active' : '');
      document.getElementById('navDns').className = 'menu-btn' + (view === 'dns' ? ' active' : '');
      document.getElementById('navAdmin').className = 'menu-btn' + (view === 'admin' ? ' active' : '');

      if (view === 'detail' && hostName) {
        location.hash = '#/host/' + encodeURIComponent(hostName);
        renderDetail(hostName);
      } else if (view === 'list') {
        location.hash = '#/list';
      } else {
        location.hash = '#/' + view;
        if (view === 'dns') loadDnsLogs();
      }
    }

    function goList() {
      if (appInfo.user) switchView('list');
    }

    function openDetail(hostname) {
      switchView('detail', hostname);
    }

    function switchCfgTab(tab) {
      cfgTab = tab;
      document.getElementById('cfgTab1').className = 'cfg-tab' + (tab === 1 ? ' active' : '');
      document.getElementById('cfgTab2').className = 'cfg-tab' + (tab === 2 ? ' active' : '');
      if (!currentHost) return;
      if (tab === 1) {
        document.getElementById('cfgType').value = 'DynDNS hoặc No-IP';
        document.getElementById('cfgServerLabel').textContent = 'IP Máy Chủ';
        document.getElementById('cfgServer').value = appInfo.public_ip || '';
      } else {
        document.getElementById('cfgType').value = 'DynDNS.org hoặc No-IP.com';
        document.getElementById('cfgServerLabel').textContent = 'DNS Server';
        document.getElementById('cfgServer').value = appInfo.public_ip || '';
      }
    }

    function renderDetail(hostname) {
      const h = dashData.hosts.find(x => x.hostname === hostname);
      if (!h) { switchView('list'); return; }
      currentHost = h;
      document.getElementById('bcHost').textContent = h.hostname;
      document.getElementById('detTitle').textContent = h.hostname;
      document.getElementById('detHost').textContent = h.hostname;
      document.getElementById('detIp').textContent = h.ip || 'Chưa cập nhật';
      document.getElementById('btnCopyIp').style.display = h.ip ? 'inline-block' : 'none';
      document.getElementById('detCreated').textContent = h.created_at || '-';
      document.getElementById('detUpdated').textContent = (h.last_updated || 'Chưa cập nhật') + ` (${h.update_count} lượt)`;
      document.getElementById('detOwner').textContent = h.owner;

      const hasIp = Boolean(h.ip);
      const stText = hasIp ? 'Active' : 'Active (Chờ IP)';
      document.getElementById('detStatus').textContent = stText;
      document.getElementById('detStatus').className = 'badge ' + (hasIp ? 'ok' : 'warn');
      document.getElementById('detBadge').textContent = stText;
      document.getElementById('detBadge').className = 'badge ' + (hasIp ? 'ok' : 'warn');

      document.getElementById('cfgDomain').value = h.hostname;
      document.getElementById('cfgUser').value = h.router_username;
      const hasPlain = Boolean(h.router_pass_plain);
      document.getElementById('cfgPass').value = hasPlain ? h.router_pass_plain : '(Chưa lưu bản rõ — đặt lại bên dưới)';
      document.getElementById('cfgPassNote').style.display = hasPlain ? 'none' : 'block';

      document.getElementById('editUser').value = h.router_username;
      document.getElementById('editPass').value = h.router_pass_plain || '';
      document.getElementById('editMsg').className = 'msg';

      switchCfgTab(cfgTab);

      const dl = document.getElementById('detLogsBody');
      dl.innerHTML = '';
      const hostLogs = dashData.logs.filter(l => l.hostname === h.hostname);
      if (hostLogs.length === 0) {
        dl.innerHTML = '<tr><td colspan="3" style="color:var(--muted);">Chưa có lịch sử cập nhật IP cho tên miền này.</td></tr>';
      } else {
        for (const l of hostLogs) {
          const tr = document.createElement('tr');
          tr.innerHTML = `<td>${esc(l.created_at)}</td><td class="mono">${esc(l.ip)}</td><td>${esc(l.detail)}</td>`;
          dl.appendChild(tr);
        }
      }
    }

    function changePage(delta) {
      const size = parseInt(document.getElementById('pageSize').value, 10) || 10;
      const filtered = getFilteredHosts();
      const maxPage = Math.max(1, Math.ceil(filtered.length / size));
      page = Math.min(maxPage, Math.max(1, page + delta));
      renderHostList();
    }

    function getFilteredHosts() {
      const q = document.getElementById('searchInput').value.trim().toLowerCase();
      if (!q) return dashData.hosts;
      return dashData.hosts.filter(h =>
        h.hostname.toLowerCase().includes(q) || (h.ip || '').toLowerCase().includes(q)
      );
    }

    function renderHostList() {
      const filtered = getFilteredHosts();
      const size = parseInt(document.getElementById('pageSize').value, 10) || 10;
      const total = filtered.length;
      const maxPage = Math.max(1, Math.ceil(total / size));
      if (page > maxPage) page = maxPage;
      const start = (page - 1) * size;
      const slice = filtered.slice(start, start + size);

      const tb = document.getElementById('hostsBody');
      tb.innerHTML = '';
      if (slice.length === 0) {
        tb.innerHTML = '<tr><td colspan="5" style="color:var(--muted);">Chưa có hostname nào phù hợp.</td></tr>';
      } else {
        for (const h of slice) {
          const tr = document.createElement('tr');
          tr.className = 'clickable';
          const statusBadge = h.ip
            ? '<span class="badge ok">Active</span>'
            : '<span class="badge warn">Chờ IP</span>';
          tr.innerHTML = `
            <td><a class="host-link mono" onclick="openDetail('${esc(h.hostname)}')">${esc(h.hostname)}</a></td>
            <td class="mono">${esc(h.ip || '-')}</td>
            <td>${esc(h.created_at || '-')}</td>
            <td>${esc(h.last_updated || '-')}</td>
            <td>${statusBadge}</td>
          `;
          tb.appendChild(tr);
        }
      }
      const from = total === 0 ? 0 : start + 1;
      const to = Math.min(total, start + size);
      document.getElementById('pageInfo').textContent = `Hiển thị ${from} đến ${to} của ${total} tên miền`;
      document.getElementById('pageNum').textContent = `${page} / ${maxPage}`;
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
      let sub = document.getElementById('hSub').value.trim().toLowerCase().replace(/\\.+$/, '');
      const dom = document.getElementById('hDomainSelect').value;
      const fullHost = sub.includes('.') ? sub : `${sub}.${dom}`;
      const { ok, data } = await api('/api/hosts', 'POST', {
        hostname: fullHost,
        router_username: document.getElementById('hUser').value.trim(),
        router_password: document.getElementById('hPass').value,
      });
      showMsg('hostMsg', ok && data.ok, data.message || data.error || 'Done');
      if (ok && data.ok) {
        e.target.reset();
        updatePreview();
        await loadDashboard();
        openDetail(fullHost);
      }
    });

    document.getElementById('editHostForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      if (!currentHost) return;
      const { ok, data } = await api('/api/hosts', 'POST', {
        hostname: currentHost.hostname,
        router_username: document.getElementById('editUser').value.trim(),
        router_password: document.getElementById('editPass').value,
      });
      showMsg('editMsg', ok && data.ok, data.message || data.error || 'Done');
      if (ok && data.ok) {
        await loadDashboard();
        renderDetail(currentHost.hostname);
      }
    });

    async function deleteCurrentHost() {
      if (!currentHost) return;
      if (!confirm(`Bạn chắc chắn muốn xóa tên miền ${currentHost.hostname}?`)) return;
      await api('/api/hosts?hostname=' + encodeURIComponent(currentHost.hostname), 'DELETE');
      showToast('Đã xóa ' + currentHost.hostname);
      currentHost = null;
      await loadDashboard();
      switchView('list');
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
      dashData = data;
      document.getElementById('hostCountBadge').textContent = data.hosts.length;
      renderHostList();

      const lb = document.getElementById('logsBody');
      lb.innerHTML = '';
      for (const l of data.logs) {
        const tr = document.createElement('tr');
        tr.innerHTML = `<td>${esc(l.created_at)}</td><td class="mono">${esc(l.hostname)}</td><td class="mono">${esc(l.ip)}</td><td>${esc(l.detail)}</td>`;
        lb.appendChild(tr);
      }

      if (data.admin) {
        document.getElementById('adminStatsCard').style.display = 'grid';
        document.getElementById('navAdmin').style.display = 'flex';
        document.getElementById('navDns').style.display = 'flex';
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
            `<button class="sm ghost" onclick="toggleUser(${u.id}, ${u.is_active}, ${u.max_hosts})">${u.is_active ? 'Khóa' : 'Mở'}</button>`;
          tr.innerHTML = `
            <td>${u.id}</td><td class="mono">${esc(u.username)}</td><td>${esc(u.email || '-')}</td>
            <td>${esc(u.role)}</td><td>${u.host_count} / ${u.max_hosts}</td>
            <td>${u.is_active ? 'Hoạt động' : 'Đã khóa'}</td><td>${btn}</td>
          `;
          ub.appendChild(tr);
        }
      } else {
        document.getElementById('adminStatsCard').style.display = 'none';
        document.getElementById('navAdmin').style.display = 'none';
        document.getElementById('navDns').style.display = 'none';
      }

      if (currentView === 'detail' && currentHost) {
        renderDetail(currentHost.hostname);
      }
    }

    let dnsLogsData = [];
    let dnsTimer = null;

    function toggleDnsAuto() {
      if (dnsTimer) { clearInterval(dnsTimer); dnsTimer = null; }
      if (document.getElementById('chkDnsAuto').checked) {
        dnsTimer = setInterval(() => {
          if (currentView === 'dns' && appInfo.user?.role === 'admin') loadDnsLogs();
        }, 3000);
      }
    }

    async function loadDnsLogs() {
      const { ok, data } = await api('/api/admin/dns-logs');
      if (!ok) return;
      dnsLogsData = data.logs || [];
      if (data.stats) {
        document.getElementById('stDns').textContent = data.stats.total_queries;
        document.getElementById('stIntercept').textContent = data.stats.intercepted;
      }
      renderDnsLogs();
    }

    async function clearDnsLogs() {
      await api('/api/admin/dns-logs', 'DELETE');
      await loadDnsLogs();
      showToast('Đã xóa nhật ký DNS');
    }

    function renderDnsLogs() {
      const act = document.getElementById('dnsFilterAction').value;
      const q = document.getElementById('dnsSearch').value.trim().toLowerCase();
      const rows = dnsLogsData.filter(r => {
        if (act && r.action !== act) return false;
        if (q && !r.qname.toLowerCase().includes(q) && !r.client_ip.toLowerCase().includes(q)) return false;
        return true;
      });
      const tb = document.getElementById('dnsLogsBody');
      tb.innerHTML = '';
      if (rows.length === 0) {
        tb.innerHTML = '<tr><td colspan="7" style="color:var(--muted);">Chưa có truy vấn DNS nào được ghi nhận.</td></tr>';
        return;
      }
      const badgeMap = {
        intercepted: '<span class="badge" style="border-color:rgba(59,130,246,0.5);color:#93c5fd;">Bẻ lái DDNS</span>',
        authoritative: '<span class="badge ok">DDNS nội bộ</span>',
        forwarded: '<span class="badge">Chuyển tiếp</span>',
        refused: '<span class="badge warn">Từ chối</span>',
      };
      for (const r of rows) {
        const tr = document.createElement('tr');
        tr.innerHTML = `
          <td>${esc(r.time)}</td>
          <td class="mono">${esc(r.client_ip)} <span style="color:var(--muted);font-size:11px;">(${esc(r.proto)})</span></td>
          <td class="mono" style="font-weight:600;">${esc(r.qname)}</td>
          <td><span class="badge">${esc(r.qtype)}</span></td>
          <td>${badgeMap[r.action] || esc(r.action)}</td>
          <td class="mono">${esc(r.answer)}</td>
          <td>${esc(r.elapsed_ms)} ms</td>
        `;
        tb.appendChild(tr);
      }
    }

    function applyHashRoute() {
      const h = location.hash || '';
      if (h.startsWith('#/host/')) {
        const name = decodeURIComponent(h.slice(7));
        if (dashData.hosts.some(x => x.hostname === name)) {
          switchView('detail', name);
          return;
        }
      } else if (h === '#/logs') {
        switchView('logs');
        return;
      } else if (h === '#/dns' && appInfo.user?.role === 'admin') {
        switchView('dns');
        return;
      } else if (h === '#/admin' && appInfo.user?.role === 'admin') {
        switchView('admin');
        return;
      }
      switchView('list');
    }

    toggleDnsAuto();

    window.addEventListener('hashchange', applyHashRoute);

    async function init() {
      const { data } = await api('/api/me');
      appInfo = data;
      document.getElementById('domainBadge').textContent = 'Domain: ' + data.domain;
      const sel = document.getElementById('hDomainSelect');
      sel.innerHTML = `<option value="${esc(data.domain)}">.${esc(data.domain)}</option>`;
      updatePreview();

      if (!data.user) {
        document.getElementById('authSection').style.display = 'block';
        document.getElementById('appSection').style.display = 'none';
        document.getElementById('userBadge').style.display = 'none';
        document.getElementById('btnLogout').style.display = 'none';
        document.getElementById('tabReg').style.display = data.allow_registration ? 'block' : 'none';
      } else {
        document.getElementById('authSection').style.display = 'none';
        document.getElementById('appSection').style.display = 'block';
        document.getElementById('userBadge').style.display = 'inline-flex';
        document.getElementById('userBadge').textContent = `${data.user.username} (${data.user.role})`;
        document.getElementById('btnLogout').style.display = 'inline-block';
        await loadDashboard();
        applyHashRoute();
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

            if parsed.path == "/api/admin/dns-logs":
                user = self._current_user()
                if not user or user["role"] != "admin":
                    self._send_json({"error": "Forbidden"}, status=403)
                    return
                self._send_json({
                    "stats": dns_service.get_stats(),
                    "logs": dns_service.get_query_logs(200),
                })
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
            if parsed.path == "/api/admin/dns-logs":
                if user["role"] != "admin":
                    self._send_json({"error": "Forbidden"}, status=403)
                    return
                dns_service.clear_query_logs()
                self._send_json({"ok": True})
                return
            self._send_json({"error": "Not found"}, status=404)

    return Handler
