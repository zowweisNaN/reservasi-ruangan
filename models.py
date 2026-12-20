"""Model data, penentuan warna status ruangan, dan helper format tanggal/waktu."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional


class RoomStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    BOOKED = "BOOKED"
    MAINTENANCE = "MAINTENANCE"


@dataclass
class BookingInfo:
    id: int
    room_id: int
    user_id: int
    user_name: str
    title: str
    start_datetime: datetime
    end_datetime: datetime
    status: str


@dataclass
class RoomStatusInfo:
    id: int
    code: str
    name: str
    building: str
    capacity: int
    is_active: bool
    status: RoomStatus
    color: str
    status_label: str
    next_info: Optional[str] = None
    active_booking: Optional[BookingInfo] = None
    next_booking: Optional[BookingInfo] = None


def format_short_datetime(dt: datetime) -> str:
    """Format waktu ke 'HH.MM DD/MM/YYYY' sesuai tampilan TUI."""
    return dt.strftime("%H.%M %d/%m/%Y")


def format_date(dt: datetime) -> str:
    """Format tanggal ke 'DD/MM/YYYY'."""
    return dt.strftime("%d/%m/%Y")


def format_time_range(start_dt: datetime, end_dt: datetime) -> str:
    """Format rentang jam ke 'HH.MM-HH.MM'."""
    return f"{start_dt.strftime('%H.%M')}-{end_dt.strftime('%H.%M')}"


def determine_room_status(
    room: dict,
    active_booking: Optional[BookingInfo],
    next_booking: Optional[BookingInfo],
) -> RoomStatusInfo:
    """Hitung status warna ruangan dari flag is_active dan data booking."""
    is_active = bool(room["is_active"])

    if not is_active:
        status = RoomStatus.MAINTENANCE
        color = "yellow"
        status_label = "MAINTENANCE"
        next_info = None
    elif active_booking is not None:
        status = RoomStatus.BOOKED
        color = "red"
        status_label = f"BOOKED UNTIL {format_short_datetime(active_booking.end_datetime)}"
        next_info = (
            f"Next: {format_short_datetime(next_booking.start_datetime)}"
            if next_booking is not None
            else None
        )
    else:
        status = RoomStatus.AVAILABLE
        color = "green"
        status_label = "AVAILABLE"
        next_info = (
            f"Next: {format_short_datetime(next_booking.start_datetime)}"
            if next_booking is not None
            else None
        )

    return RoomStatusInfo(
        id=int(room["id"]),
        code=str(room["code"]),
        name=str(room["name"]),
        building=str(room["building"]),
        capacity=int(room["capacity"]),
        is_active=is_active,
        status=status,
        color=color,
        status_label=status_label,
        next_info=next_info,
        active_booking=active_booking,
        next_booking=next_booking,
    )
