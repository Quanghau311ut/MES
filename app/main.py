"""Điểm khởi chạy chính của ứng dụng MES theo kiến trúc M-V-C."""

from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.config import APP_HOST, APP_PORT
from app.controllers import dashboard_controller, report_controller, telemetry_controller

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "views" / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="MES Telemetry Monitoring",
    description="Hệ thống thu thập dữ liệu ESP32, hiển thị biểu đồ Chart.js và xuất báo cáo theo kỳ",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

app.include_router(dashboard_controller.router)
app.include_router(telemetry_controller.router)
app.include_router(report_controller.router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host=APP_HOST, port=APP_PORT, reload=True)
