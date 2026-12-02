"""Quản lý kết nối tới Microsoft SQL Server thông qua pyodbc."""

import pyodbc
from app.config import settings


def get_connection() -> pyodbc.Connection:
    """Tạo và trả về một kết nối pyodbc tới cơ sở dữ liệu SQL Server."""
    base_parts = [
        f"DRIVER={{{settings.DB_DRIVER}}}",
        f"SERVER={settings.DB_SERVER}",
        f"DATABASE={settings.DB_NAME}",
        f"TrustServerCertificate={settings.DB_TRUST_CERT}",
    ]

    if settings.DB_USER:
        base_parts.append(f"UID={settings.DB_USER}")
        base_parts.append(f"PWD={settings.DB_PASSWORD}")
    else:
        base_parts.append("Trusted_Connection=yes")

    conn_str = ";".join(base_parts) + ";"
    return pyodbc.connect(conn_str, timeout=10)
