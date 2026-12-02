"""Controller tiếp nhận dữ liệu JSON gửi lên từ các thiết bị ESP32."""

import traceback
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator
from app.models.telemetry_model import TelemetryModel

router = APIRouter(prefix="/api", tags=["Telemetry"])


class TelemetryIn(BaseModel):
    """Schema khớp với bản tin JSON từ code ESP32."""
    machine_id: str = Field(min_length=1, max_length=100)
    status: int = Field(ge=0, le=1)
    runtime_hours: float = Field(ge=0)
    start_count: int = Field(ge=0)
    temperature: float = 0.0
    product_count: int = Field(ge=0)
    frequency_hz: float = Field(default=0.0, ge=0)
    speed_rpm: float = Field(default=0.0, ge=0)

    @field_validator("machine_id")
    @classmethod
    def normalize_machine_id(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("machine_id không được để trống")
        return cleaned


@router.post("/telemetry")
def receive_telemetry(data: TelemetryIn):
    """Nhận dữ liệu từ ESP32, tự động nhận diện máy mới và lưu vào SQL Server."""
    try:
        payload = data.model_dump()
        TelemetryModel.insert(payload)
        print(
            f"[TELEMETRY OK] machine_id={data.machine_id} status={data.status} "
            f"product={data.product_count} freq={data.frequency_hz} speed={data.speed_rpm}",
            flush=True,
        )
        return {
            "success": True,
            "message": "Đã lưu dữ liệu thành công",
            "machine_id": data.machine_id,
        }
    except Exception as exc:
        print("\n========== DATABASE ERROR ==========", flush=True)
        print("Loại lỗi:", type(exc).__name__, flush=True)
        print("Chi tiết:", str(exc), flush=True)
        traceback.print_exc()
        print("====================================\n", flush=True)
        raise HTTPException(status_code=500, detail="Không thể lưu dữ liệu vào SQL Server")