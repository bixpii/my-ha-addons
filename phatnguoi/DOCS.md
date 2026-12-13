# Phạt Nguội API (Go)

REST API tra cứu thông tin vi phạm giao thông (phạt nguội) viết bằng **Go** dựa trên mã nguồn `chiraitori/phatnguoicheck-go` — gọn nhẹ, tốn ít RAM/CPU và hỗ trợ cả `aarch64` lẫn `amd64`.

## Cổng kết nối
- **`8080/tcp`**: HTTP REST API (có thể gọi nội bộ từ Home Assistant qua `http://local-phatnguoi:8080` hoặc từ ngoài nếu mở cổng `8080`).

## Tùy chọn cấu hình
- **`ocr_api_key`** *(không bắt buộc)*: API Key miễn phí từ [ocr.space](https://ocr.space/ocrapi) dùng làm phương án dự phòng khi cần (mặc định Add-on đã cài sẵn `tesseract-ocr` nội bộ).

## Cách gọi API
Endpoint: **`POST /check-license-plate`**

```bash
curl -X POST http://localhost:8080/check-license-plate \
  -H "Content-Type: application/json" \
  -d '{"license_plate":"30A-123.45"}'
```

## Tích hợp vào Home Assistant (`configuration.yaml`)
```yaml
rest_command:
  check_phat_nguoi:
    url: "http://local-phatnguoi:8080/check-license-plate"
    method: POST
    content_type: "application/json"
    payload: '{"license_plate": "{{ license_plate }}"}'
```
