# TVHeadend Add-on

Máy chủ phát và ghi hình truyền hình (IPTV / RTSP / DVB-T2) dựa trên image chính thức của **LinuxServer.io**, tối ưu gọn nhẹ cho **Home Assistant OS** và **Home Assistant Supervised** (`aarch64` & `amd64`).

## Tính năng chính
- **Phát truyền hình đa nguồn:** Hỗ trợ danh sách kênh IPTV (`.m3u` / `.m3u8`), luồng camera/TV **RTSP**, đầu thu mạng (Sat>IP / HDHomeRun) và đầu thu USB **DVB-T2** (`/dev/dvb`).
- **Tăng tốc phần cứng:** Tự động map `/dev/dri` nếu thiết bị có GPU hỗ trợ.
- **Lưu trữ & Sao lưu chuẩn Home Assistant:**
  - Cấu hình được lưu trong `/config` (tự động đi kèm bản Backup của Home Assistant).
  - File ghi hình lưu vào **`/media/tvheadend`** (xem trực tiếp trong mục **Media** của Home Assistant).
  - Thư mục **`/share/tvheadend`** dùng để chép file `.m3u` hoặc `guide.xml` nội bộ (trong TVHeadend trỏ tới `file:///share/tvheadend/ten_file.m3u`).

## Cổng kết nối
| Cổng | Giao thức | Mục đích |
| :--- | :--- | :--- |
| `9981` | TCP | Giao diện Web quản trị & phát luồng HTTP/M3U |
| `9982` | TCP | Giao thức HTSP (dùng cho Kodi, TiviMate, app xem TV) |

*(Nếu chạy trên VPS cloud, nhớ mở cổng `9981` và `9982` trên firewall để thiết bị bên ngoài truy cập được.)*

## Tùy chọn cấu hình

```yaml
tz: Asia/Ho_Chi_Minh
init_commands: []
```

- **`tz`**: Múi giờ hệ thống (mặc định `Asia/Ho_Chi_Minh` để hiển thị đúng giờ EPG và hẹn giờ ghi hình).
- **`init_commands`**: Danh sách lệnh shell chạy tự động trước khi khởi động TVHeadend (mặc định để trống `[]`).

## Thêm luồng RTSP (Camera IP / TV RTSP)
TVHeadend sử dụng `ffmpeg` có sẵn bên trong Add-on để đọc luồng `rtsp://`. Bạn chỉ cần thêm dòng sau vào file `.m3u` (hoặc mục URL của Mux):

```text
#EXTM3U
#EXTINF:-1,Camera Cong
pipe:///usr/bin/ffmpeg -loglevel fatal -rtsp_transport tcp -i rtsp://user:pass@IP:554/stream -c copy -f mpegts pipe:1
```

## Bắt đầu nhanh
1. Bấm **Start** để khởi chạy Add-on, sau đó bấm **Open Web UI** (hoặc mở `http://<IP-MAY-CHU>:9981`).
2. Làm theo trình hướng dẫn ban đầu để đặt ngôn ngữ và tài khoản quản trị.
3. Vào **Configuration → DVB Inputs → Networks** để thêm link IPTV `.m3u` (hoặc chọn đầu thu USB DVB-T2 ở mục **TV adapters**).
