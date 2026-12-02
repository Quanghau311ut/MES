# Tài Liệu Hệ Thống Giám Sát Thiết Bị ESP32 (M-V-C + Chart.js + SQL Server)

## 1. Kiến trúc M-V-C
- **Model (`app/models/telemetry_model.py`)**: Kết nối SQL Server (`IoT_TelemetryDB`), tự động thêm mã máy mới khi ESP32 gửi dữ liệu lần đầu, ghi bản ghi telemetry và tổng hợp báo cáo theo giờ/ngày/tuần/tháng/năm.
- **View (`app/views/`)**: Giao diện HTML (`dashboard.html`, `report_form.html`) và JavaScript (`dashboard.js`) sử dụng Chart.js để hiển thị thông tin máy, trạng thái Bật/Tắt, số lần bật/tắt, thời gian chạy, sản lượng, nhiệt độ và tốc độ.
- **Controller (`app/controllers/`)**: Nhận JSON từ ESP32 qua `POST /api/telemetry`, cung cấp dữ liệu dashboard và xuất báo cáo `.xlsx` / `.csv`.

## 2. Dữ liệu động từ ESP32
Khi lắp đặt ESP32 cho máy mới, chỉ cần đổi `MACHINE_ID` (ví dụ `MAY_CAT_LASER_01`, `MAY_CAT_TN2`) và trỏ URL tới `http://<IP_MAY_CHU>:3001/api/telemetry`. Hệ thống sẽ tự động ghi nhận máy mới và lưu dữ liệu vào bảng `dbo.MachineTelemetry`.

## 3. Báo cáo thống kê theo kỳ
Truy cập `/reports` để chọn kỳ thống kê (**Giờ**, **Ngày**, **Tuần**, **Tháng**, **Năm**), lọc theo máy và khoảng thời gian, sau đó tải file Excel (`.xlsx`) hoặc CSV.