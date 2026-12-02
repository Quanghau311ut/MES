"""Cấu hình ứng dụng MES đọc từ biến môi trường và file .env."""

import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Chứa toàn bộ cấu hình ứng dụng và kết nối SQL Server."""

    APP_HOST: str = os.getenv("APP_HOST", "0.0.0.0")
    APP_PORT: int = int(os.getenv("APP_PORT", "3001"))
    OFFLINE_TIMEOUT_SECONDS: int = int(os.getenv("OFFLINE_TIMEOUT_SECONDS", "60"))

    DB_DRIVER: str = os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server")
    DB_SERVER: str = os.getenv("DB_SERVER", r"localhost\SQLEXPRESS")
    DB_NAME: str = os.getenv("DB_NAME", "IoT_TelemetryDB")
    DB_USER: str = os.getenv("DB_USER", "")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "")
    DB_TRUST_CERT: str = os.getenv("DB_TRUST_CERT", "yes")


settings = Settings()

APP_HOST = settings.APP_HOST
APP_PORT = settings.APP_PORT
OFFLINE_TIMEOUT_SECONDS = settings.OFFLINE_TIMEOUT_SECONDS
