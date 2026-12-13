# My Custom Home Assistant Add-ons

Kho Add-on cá nhân dùng cho **Home Assistant OS (HAOS)** và **Home Assistant Supervised** (hỗ trợ cả `aarch64` / ARM64 và `amd64`).

## Danh sách Add-on

| Add-on | Mô tả | Kiến trúc |
| :--- | :--- | :--- |
| **[tvheadend](./tvheadend)** | Máy chủ phát & ghi hình truyền hình (IPTV, RTSP, USB DVB-T2, `/dev/dri`), lưu ghi hình vào `/media/tvheadend` | `aarch64`, `amd64` |
| **[phatnguoi](./phatnguoi)** | REST API tra cứu phạt nguội siêu nhẹ viết bằng Go (`chiraitori/phatnguoicheck-go`) | `aarch64`, `amd64` |

## Hướng dẫn thêm vào Home Assistant
1. Trên Home Assistant, vào **Settings → Add-ons → Add-on Store**.
2. Bấm dấu **`⋮`** ở góc trên bên phải → chọn **Repositories**.
3. Dán link `https://github.com/bixpii/my-ha-addons` → bấm **Add** → cài đặt Add-on mong muốn.
