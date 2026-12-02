"""Controller điều phối trang Dashboard và dữ liệu biểu đồ Chart.js."""

from pathlib import Path
from typing import Optional
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from app.models.telemetry_model import TelemetryModel

router = APIRouter(tags=["Dashboard"])

BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATE_DIR = BASE_DIR / "views" / "templates"
templates = Jinja2Templates(directory=str(TEMPLATE_DIR))


def _build_summary(machines: list[dict]) -> dict:
    """Tổng hợp số liệu nhanh toàn hệ thống."""
    total = len(machines)
    online = sum(1 for m in machines if m.get("is_online"))
    running = sum(1 for m in machines if m.get("is_online") and m.get("status") == 1)
    stopped = sum(1 for m in machines if m.get("is_online") and m.get("status") == 0)
    return {
        "total_machines": total,
        "online_machines": online,
        "offline_machines": total - online,
        "running_machines": running,
        "stopped_machines": stopped,
        "total_products": sum(int(m.get("product_count") or 0) for m in machines),
    }


def _load_dashboard_payload(machine_id: Optional[str] = None, limit: int = 60) -> dict:
    """Nạp danh sách máy mới nhất và chuỗi bản ghi cho biểu đồ."""
    machines = TelemetryModel.latest_by_machine()
    selected = machine_id.strip() if machine_id and machine_id.strip() else (machines[0]["machine_id"] if machines else None)
    records = TelemetryModel.recent(limit=limit, machine_id=selected)
    return {
        "summary": _build_summary(machines),
        "machines": machines,
        "selected_machine": selected,
        "records": records,
    }


@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    """Render giao diện giám sát trực quan Chart.js."""
    try:
        payload = _load_dashboard_payload(limit=60)
        payload["error_message"] = None
    except Exception as exc:
        print(f"[DASHBOARD ERROR] {type(exc).__name__}: {exc}", flush=True)
        payload = {
            "summary": _build_summary([]),
            "machines": [],
            "selected_machine": None,
            "records": [],
            "error_message": f"Không đọc được dữ liệu SQL Server ({type(exc).__name__}: {exc})",
        }
    return templates.TemplateResponse(request=request, name="dashboard.html", context=payload)


@router.get("/api/machines")
def list_machines():
    """Trả danh sách thiết bị động và thẻ tổng hợp."""
    try:
        machines = TelemetryModel.latest_by_machine()
        return {"summary": _build_summary(machines), "machines": machines}
    except Exception as exc:
        print(f"[MACHINES API ERROR] {type(exc).__name__}: {exc}", flush=True)
        raise HTTPException(status_code=500, detail="Không đọc được danh sách thiết bị từ SQL Server")


@router.get("/api/dashboard-data")
def dashboard_data(machine_id: Optional[str] = None, limit: int = 60):
    """API cung cấp dữ liệu cho Chart.js và bảng trạng thái máy."""
    try:
        return _load_dashboard_payload(machine_id=machine_id, limit=limit)
    except Exception as exc:
        print(f"[DASHBOARD API ERROR] {type(exc).__name__}: {exc}", flush=True)
        raise HTTPException(status_code=500, detail="Không đọc được dữ liệu SQL Server")