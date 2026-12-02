"""Kiểm tra các route đã đăng ký trong ứng dụng FastAPI."""

from app.main import app

print("\n===== DANH SACH ROUTE =====")
for route in app.routes:
    print(getattr(route, "path", "UNKNOWN"), getattr(route, "methods", None))
