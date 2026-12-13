# My Custom Home Assistant Add-ons

Kho Add-on cá nhân dùng cho **Home Assistant OS (HAOS)** và **Home Assistant Supervised** (hỗ trợ cả `aarch64` / ARM64 và `amd64`).

## Danh sách Add-on

| Add-on | Mô tả | Kiến trúc |
| :--- | :--- | :--- |
| **[tvheadend](./tvheadend)** | Máy chủ phát & ghi hình truyền hình (IPTV, USB DVB-T2, `/dev/dri`), lưu ghi hình vào `/media/tvheadend` | `aarch64`, `amd64` |

## Hướng dẫn thêm vào Home Assistant
1. Đẩy thư mục `my-ha-addons` lên repository GitHub của bạn (nhớ cập nhật dòng `url:` trong `repository.yaml`).
2. Trên Home Assistant, vào **Settings → Add-ons → Add-on Store**.
3. Bấm dấu **`⋮`** ở góc trên bên phải → chọn **Repositories**.
4. Dán link GitHub repository của bạn vào → bấm **Add** → cài đặt Add-on mong muốn.
