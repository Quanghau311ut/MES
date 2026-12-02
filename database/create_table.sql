-- Tạo cơ sở dữ liệu IoT_TelemetryDB nếu chưa có
IF DB_ID('IoT_TelemetryDB') IS NULL
BEGIN
    CREATE DATABASE IoT_TelemetryDB;
END;
GO

USE IoT_TelemetryDB;
GO

-- Bảng danh mục máy (tự động cập nhật khi ESP32 của máy mới gửi dữ liệu lần đầu)
IF OBJECT_ID('dbo.Machines', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.Machines (
        machine_id NVARCHAR(100) NOT NULL PRIMARY KEY,
        machine_name NVARCHAR(150) NOT NULL,
        device_model NVARCHAR(100) NOT NULL DEFAULT(N'Waveshare ESP32'),
        first_seen_at DATETIME2(0) NOT NULL DEFAULT(SYSDATETIME()),
        last_seen_at DATETIME2(0) NOT NULL DEFAULT(SYSDATETIME()),
        is_active BIT NOT NULL DEFAULT(1)
    );
END;
GO

-- Bảng lưu lịch sử dữ liệu vận hành gửi từ các thiết bị ESP32
IF OBJECT_ID('dbo.MachineTelemetry', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.MachineTelemetry (
        id BIGINT IDENTITY(1,1) PRIMARY KEY,
        machine_id NVARCHAR(100) NOT NULL,
        [timestamp] DATETIME2(0) NOT NULL CONSTRAINT DF_MachineTelemetry_timestamp DEFAULT(SYSDATETIME()),
        status TINYINT NOT NULL,                -- 1: Bật/Chạy, 0: Tắt/Dừng
        runtime_hours DECIMAL(18,4) NOT NULL,   -- Tổng thời gian chạy (giờ)
        start_count BIGINT NOT NULL,            -- Số lần bật/tắt
        temperature DECIMAL(8,2) NOT NULL CONSTRAINT DF_MachineTelemetry_temperature DEFAULT(0), -- Nhiệt độ (°C)
        product_count BIGINT NOT NULL,          -- Sản lượng cộng dồn
        frequency_hz FLOAT NOT NULL CONSTRAINT DF_MachineTelemetry_frequency_hz DEFAULT(0),      -- Tần số (Hz)
        speed_rpm INT NOT NULL CONSTRAINT DF_MachineTelemetry_speed_rpm DEFAULT(0),              -- Tốc độ (RPM)
        CONSTRAINT FK_MachineTelemetry_Machines FOREIGN KEY (machine_id) REFERENCES dbo.Machines(machine_id)
    );

    -- Chỉ mục hỗ trợ truy vấn biểu đồ theo máy & thời gian và xuất báo cáo
    CREATE INDEX IX_MachineTelemetry_Machine_Time
        ON dbo.MachineTelemetry (machine_id, [timestamp] DESC, id DESC);
END;
GO