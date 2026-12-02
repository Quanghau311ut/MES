"""Controller tìm kiếm dữ liệu và xuất file báo cáo theo giờ/ngày/tuần/tháng/năm."""

import csv
import io
from pathlib import Path
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from app.models.telemetry_model import TelemetryModel

router = APIRouter(prefix="/reports", tags=["Reports"])

BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATE_DIR = BASE_DIR / "views" / "templates"
templates = Jinja2Templates(directory=str(TEMPLATE_DIR))

PERIOD_LABELS = {
    "hour": "Theo Giờ",
    "day": "Theo Ngày",
    "week": "Theo Tuần",
    "month": "Theo Tháng",
    "year": "Theo Năm",
}


@router.get("", response_class=HTMLResponse)
def report_page(
    request: Request,
    period: str = "day",
    machine_id: str = "ALL",
    from_dt: str = "",
    to_dt: str = "",
):
    """Hiển thị màn hình lọc tìm kiếm và bảng thống kê theo kỳ."""
    machines = TelemetryModel.latest_by_machine()
    stats = TelemetryModel.periodic_report(
        period=period,
        machine_id=machine_id,
        from_dt=from_dt or None,
        to_dt=to_dt or None,
    )
    return templates.TemplateResponse(
        request=request,
        name="report_form.html",
        context={
            "machines": machines,
            "stats": stats,
            "selected_period": period,
            "selected_machine": machine_id,
            "from_dt": from_dt,
            "to_dt": to_dt,
            "period_title": PERIOD_LABELS.get(period, "Theo Ngày"),
        },
    )


@router.get("/export/excel")
def export_excel(
    period: str = "day",
    machine_id: str = "ALL",
    from_dt: str = "",
    to_dt: str = "",
):
    """Xuất báo cáo thống kê ra file Excel (.xlsx)."""
    stats = TelemetryModel.periodic_report(
        period=period,
        machine_id=machine_id,
        from_dt=from_dt or None,
        to_dt=to_dt or None,
    )
    wb = Workbook()
    ws = wb.active
    ws.title = "ThongKeMay"

    ws.append([f"BÁO CÁO THỐNG KÊ MÁY ({PERIOD_LABELS.get(period, 'Theo Ngày').upper()})"])
    ws.append([f"Mã máy: {machine_id}", f"Từ: {from_dt or 'Tất cả'}", f"Đến: {to_dt or 'Tất cả'}"])
    ws.append([])

    headers = [
        "Kỳ thống kê",
        "Mã máy",
        "Số bản ghi",
        "Sản lượng trong kỳ",
        "Sản lượng cộng dồn",
        "Thời gian chạy trong kỳ (giờ)",
        "Số lần bật/tắt trong kỳ",
        "Nhiệt độ TB (°C)",
        "Tốc độ TB (RPM)",
        "Tỷ lệ chạy (%)",
    ]
    ws.append(headers)

    fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    font = Font(color="FFFFFF", bold=True)
    for cell in ws[4]:
        cell.fill = fill
        cell.font = font

    for r in stats:
        ws.append([
            r["period_label"],
            r["machine_id"],
            r["sample_count"],
            r["produced_in_period"],
            r["latest_product_count"],
            r["runtime_in_period"],
            r["start_count_in_period"],
            r["avg_temperature"],
            r["avg_speed_rpm"],
            r["run_ratio_pct"],
        ])

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    filename = f"BaoCao_{machine_id}_{period}.xlsx"
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.get("/export/csv")
def export_csv(
    period: str = "day",
    machine_id: str = "ALL",
    from_dt: str = "",
    to_dt: str = "",
):
    """Xuất báo cáo thống kê ra file CSV có UTF-8 BOM."""
    stats = TelemetryModel.periodic_report(
        period=period,
        machine_id=machine_id,
        from_dt=from_dt or None,
        to_dt=to_dt or None,
    )
    out = io.StringIO()
    out.write("\ufeff")
    writer = csv.writer(out)
    writer.writerow([
        "Kỳ thống kê", "Mã máy", "Số bản ghi", "Sản lượng trong kỳ",
        "Sản lượng cộng dồn", "Thời gian chạy trong kỳ (giờ)", "Số lần bật/tắt trong kỳ",
        "Nhiệt độ TB (°C)", "Tốc độ TB (RPM)", "Tỷ lệ chạy (%)",
    ])
    for r in stats:
        writer.writerow([
            r["period_label"], r["machine_id"], r["sample_count"],
            r["produced_in_period"], r["latest_product_count"],
            r["runtime_in_period"], r["start_count_in_period"],
            r["avg_temperature"], r["avg_speed_rpm"], r["run_ratio_pct"],
        ])
    filename = f"BaoCao_{machine_id}_{period}.csv"
    return StreamingResponse(
        iter([out.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )