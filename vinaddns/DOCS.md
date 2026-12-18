# VinaDDNS Server (Home Assistant Add-on)

Hệ thống DDNS Server tự chủ chạy ngay trên VPS/Home Assistant, hỗ trợ:
- **DNS Server (`53/udp`, `53/tcp`)**: Bẻ lái `dynupdate.no-ip.com` / `members.dyndns.org` về IP VPS và trả lời bản ghi `A`/`NS`/`SOA` cho domain DDNS của bạn.
- **Web Portal & DynDNS2 (`80/tcp`)**: Trang Đăng ký, Đăng nhập, Quản trị Admin và endpoint `/nic/update` cho router nhà mạng.
