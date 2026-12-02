"""Model xử lý ghi nhận telemetry động và truy vấn dữ liệu/báo cáo trên SQL Server."""

from contextlib import closing
from typing import Any, Dict, List, Optional
import pyodbc
from app.config import settings
from app.database import get_connection


class TelemetryModel:
    """Thao tác dữ liệu danh mục thiết bị, bản ghi telemetry và báo cáo thống kê."""

    @staticmethod
    def ensure_machine_exists(conn: pyodbc.Connection, machine_id: str) -> None:
        """Tự động thêm máy mới vào dbo.Machines khi ESP32 gửi dữ liệu lần đầu."""
        cur = conn.cursor()
        sql = """
        IF OBJECT_ID('dbo.Machines', 'U') IS NOT NULL
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM dbo.Machines WHERE machine_id = ?)
            BEGIN
                INSERT INTO dbo.Machines (machine_id, machine_name, first_seen_at, last_seen_at, is_active)
                VALUES (?, ?, SYSDATETIME(), SYSDATETIME(), 1);
            END
            ELSE
            BEGIN
                UPDATE dbo.Machines
                SET last_seen_at = SYSDATETIME(), is_active = 1
                WHERE machine_id = ?;
            END
        END;
        """
        cur.execute(sql, (machine_id, machine_id, machine_id, machine_id))

    @staticmethod
    def insert(payload: Dict[str, Any]) -> None:
        """Ghi nhận bản tin JSON từ ESP32 vào dbo.MachineTelemetry."""
        machine_id = str(payload["machine_id"]).strip()
        sql = """
        INSERT INTO dbo.MachineTelemetry (
            machine_id, [timestamp], status, runtime_hours, start_count,
            temperature, product_count, frequency_hz, speed_rpm
        )
        VALUES (?, SYSDATETIME(), ?, ?, ?, ?, ?, ?, ?);
        """
        args = (
            machine_id,
            int(payload["status"]),
            float(payload["runtime_hours"]),
            int(payload["start_count"]),
            float(payload.get("temperature", 0.0)),
            int(payload["product_count"]),
            float(payload.get("frequency_hz", 0.0)),
            int(round(float(payload.get("speed_rpm", 0)))),
        )
        with closing(get_connection()) as conn:
            try:
                TelemetryModel.ensure_machine_exists(conn, machine_id)
                conn.cursor().execute(sql, args)
                conn.commit()
            except Exception:
                conn.rollback()
                raise

    @staticmethod
    def latest_by_machine() -> List[Dict[str, Any]]:
        """Lấy thông tin trạng thái mới nhất của từng máy và xác định online/offline."""
        sql = """
        WITH x AS (
            SELECT
                t.machine_id,
                t.[timestamp],
                t.status,
                t.runtime_hours,
                t.start_count,
                t.temperature,
                t.product_count,
                t.frequency_hz,
                t.speed_rpm,
                DATEDIFF(SECOND, t.[timestamp], SYSDATETIME()) AS seconds_since_last,
                ROW_NUMBER() OVER(PARTITION BY t.machine_id ORDER BY t.[timestamp] DESC, t.id DESC) AS rn
            FROM dbo.MachineTelemetry t
        )
        SELECT
            x.machine_id,
            COALESCE(m.machine_name, x.machine_id) AS machine_name,
            x.[timestamp],
            x.status,
            x.runtime_hours,
            x.start_count,
            x.temperature,
            x.product_count,
            x.frequency_hz,
            x.speed_rpm,
            x.seconds_since_last
        FROM x
        LEFT JOIN dbo.Machines m ON x.machine_id = m.machine_id
        WHERE x.rn = 1
        ORDER BY x.machine_id;
        """
        with closing(get_connection()) as conn:
            cur = conn.cursor()
            cur.execute(sql)
            cols = [c[0] for c in cur.description]
            items = []
            for row in cur.fetchall():
                item = dict(zip(cols, row))
                sec = max(0, int(item.get("seconds_since_last") or 0))
                is_online = sec <= settings.OFFLINE_TIMEOUT_SECONDS
                item["seconds_since_last"] = sec
                item["is_online"] = is_online
                item["status"] = int(item["status"]) if is_online else 0
                item["runtime_hours"] = float(item["runtime_hours"] or 0.0)
                item["start_count"] = int(item["start_count"] or 0)
                item["temperature"] = float(item["temperature"] or 0.0)
                item["product_count"] = int(item["product_count"] or 0)
                item["frequency_hz"] = float(item["frequency_hz"] or 0.0)
                item["speed_rpm"] = int(item["speed_rpm"] or 0)
                item["timestamp"] = item["timestamp"].strftime("%Y-%m-%d %H:%M:%S") if item["timestamp"] else ""
                items.append(item)
            return items

    @staticmethod
    def recent(limit: int = 100, machine_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Lấy chuỗi bản ghi gần nhất để vẽ biểu đồ Chart.js theo chiều thời gian tăng dần."""
        safe_limit = max(1, min(int(limit), 500))
        clean_id = machine_id.strip() if machine_id else ""
        if clean_id:
            sql = f"""
            SELECT TOP ({safe_limit})
                machine_id, [timestamp], status, runtime_hours, start_count,
                temperature, product_count, frequency_hz, speed_rpm
            FROM dbo.MachineTelemetry
            WHERE machine_id = ?
            ORDER BY [timestamp] DESC, id DESC;
            """
        else:
            sql = f"""
            SELECT TOP ({safe_limit})
                machine_id, [timestamp], status, runtime_hours, start_count,
                temperature, product_count, frequency_hz, speed_rpm
            FROM dbo.MachineTelemetry
            ORDER BY [timestamp] DESC, id DESC;
            """
        with closing(get_connection()) as conn:
            cur = conn.cursor()
            if clean_id:
                cur.execute(sql, (clean_id,))
            else:
                cur.execute(sql)
            cols = [c[0] for c in cur.description]
            records = []
            for row in cur.fetchall():
                rec = dict(zip(cols, row))
                rec["timestamp"] = rec["timestamp"].strftime("%H:%M:%S") if rec["timestamp"] else ""
                rec["status"] = int(rec["status"] or 0)
                rec["runtime_hours"] = float(rec["runtime_hours"] or 0.0)
                rec["start_count"] = int(rec["start_count"] or 0)
                rec["temperature"] = float(rec["temperature"] or 0.0)
                rec["product_count"] = int(rec["product_count"] or 0)
                rec["frequency_hz"] = float(rec["frequency_hz"] or 0.0)
                rec["speed_rpm"] = int(rec["speed_rpm"] or 0)
                records.append(rec)
            records.reverse()
            return records

    @staticmethod
    def periodic_report(
        period: str = "day",
        machine_id: Optional[str] = None,
        from_dt: Optional[str] = None,
        to_dt: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Thống kê dữ liệu máy theo giờ, ngày, tuần, tháng hoặc năm."""
        period_map = {
            "hour": "FORMAT([timestamp], 'yyyy-MM-dd HH:00')",
            "day": "FORMAT([timestamp], 'yyyy-MM-dd')",
            "week": "CONCAT(YEAR([timestamp]), '-W', RIGHT('0' + CAST(DATEPART(ISO_WEEK, [timestamp]) AS VARCHAR(2)), 2))",
            "month": "FORMAT([timestamp], 'yyyy-MM')",
            "year": "CAST(YEAR([timestamp]) AS VARCHAR(4))",
        }
        group_expr = period_map.get(period, period_map["day"])

        where_parts = ["1=1"]
        params: List[Any] = []
        if machine_id and machine_id.strip() and machine_id.strip().upper() != "ALL":
            where_parts.append("machine_id = ?")
            params.append(machine_id.strip())
        if from_dt:
            where_parts.append("[timestamp] >= ?")
            params.append(from_dt.replace("T", " "))
        if to_dt:
            where_parts.append("[timestamp] <= ?")
            params.append(to_dt.replace("T", " "))

        where_sql = " AND ".join(where_parts)
        sql = f"""
        SELECT
            {group_expr} AS period_label,
            machine_id,
            COUNT(*) AS sample_count,
            MAX(product_count) - MIN(product_count) AS produced_in_period,
            MAX(product_count) AS latest_product_count,
            ROUND(CAST(MAX(runtime_hours) - MIN(runtime_hours) AS FLOAT), 4) AS runtime_in_period,
            MAX(start_count) - MIN(start_count) AS start_count_in_period,
            ROUND(AVG(CAST(temperature AS FLOAT)), 2) AS avg_temperature,
            ROUND(AVG(CAST(speed_rpm AS FLOAT)), 0) AS avg_speed_rpm,
            ROUND(AVG(CAST(status AS FLOAT)) * 100.0, 1) AS run_ratio_pct
        FROM dbo.MachineTelemetry
        WHERE {where_sql}
        GROUP BY {group_expr}, machine_id
        ORDER BY period_label DESC, machine_id ASC;
        """
        with closing(get_connection()) as conn:
            cur = conn.cursor()
            cur.execute(sql, params)
            rows = []
            for r in cur.fetchall():
                rows.append({
                    "period_label": str(r.period_label),
                    "machine_id": str(r.machine_id),
                    "sample_count": int(r.sample_count or 0),
                    "produced_in_period": int(r.produced_in_period or 0),
                    "latest_product_count": int(r.latest_product_count or 0),
                    "runtime_in_period": float(r.runtime_in_period or 0.0),
                    "start_count_in_period": int(r.start_count_in_period or 0),
                    "avg_temperature": float(r.avg_temperature or 0.0),
                    "avg_speed_rpm": int(r.avg_speed_rpm or 0),
                    "run_ratio_pct": float(r.run_ratio_pct or 0.0),
                })
            return rows