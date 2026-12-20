"""Lapisan data lokal (tanpa MySQL) untuk status ruangan dan jadwal booking.

Data booking baru dan pembatalan disimpan di memori selama sesi agar bisa
dipakai langsung tanpa server. Integrasi MySQL (lihat schema.sql & config.py)
masih menjadi tugas commit berikutnya, dengan fungsi publik yang sama.
"""

from dataclasses import replace
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

from models import (
    BookingInfo,
    RoomStatusInfo,
    determine_room_status,
    format_short_datetime,
)

_SAMPLE_ROOMS = [
    {
        "id": 1,
        "code": "AUD-01",
        "name": "Auditorium",
        "building": "Gedung Primakara",
        "capacity": 150,
        "is_active": True,
    },
    {
        "id": 2,
        "code": "HIMA-01",
        "name": "Ruangan HIMA",
        "building": "Gedung Primakara",
        "capacity": 40,
        "is_active": True,
    },
    {
        "id": 3,
        "code": "LAB-01",
        "name": "Lab Komputer 1",
        "building": "Gedung Primakara",
        "capacity": 35,
        "is_active": True,
    },
    {
        "id": 4,
        "code": "RPT-01",
        "name": "Ruang Rapat",
        "building": "Gedung Primakara",
        "capacity": 20,
        "is_active": False,
    },
    {
        "id": 5,
        "code": "R-304",
        "name": "Ruang 304",
        "building": "Gedung Primakara",
        "capacity": 30,
        "is_active": True,
    },
]


CURRENT_USER_ID = 1
CURRENT_USER_NAME = "Nanda (Mahasiswa)"

# Booking yang dibuat/dibatalkan dalam sesi; menimpa data sampel berid sama.
_SESSION_BOOKINGS: Dict[int, BookingInfo] = {}


def _all_bookings() -> List[BookingInfo]:
    """Menggabungkan booking sampel dengan perubahan sesi."""
    bookings = {booking.id: booking for booking in _build_sample_bookings()}
    bookings.update(_SESSION_BOOKINGS)
    return list(bookings.values())


def _get_room(room_id: int) -> Optional[dict]:
    """Mengembalikan data ruangan berdasarkan id, atau None."""
    return next((room for room in _SAMPLE_ROOMS if int(room["id"]) == room_id), None)


def _build_sample_bookings() -> List[BookingInfo]:
    """Membuat jadwal contoh relatif terhadap waktu saat ini."""
    now = datetime.now().replace(second=0, microsecond=0)
    return [
        BookingInfo(
            id=1,
            room_id=1,
            user_id=2,
            user_name="Panitia Kegiatan Kampus",
            title="Rapat Besar UKM",
            start_datetime=now - timedelta(hours=1),
            end_datetime=now + timedelta(hours=3),
            status="confirmed",
        ),
        BookingInfo(
            id=2,
            room_id=1,
            user_id=2,
            user_name="Panitia Kegiatan Kampus",
            title="Seminar Nasional",
            start_datetime=now + timedelta(days=1),
            end_datetime=now + timedelta(days=1, hours=3),
            status="confirmed",
        ),
        BookingInfo(
            id=3,
            room_id=1,
            user_id=1,
            user_name="Nanda (Mahasiswa)",
            title="Workshop Desain UI/UX",
            start_datetime=now + timedelta(days=2),
            end_datetime=now + timedelta(days=2, hours=3),
            status="confirmed",
        ),
        BookingInfo(
            id=4,
            room_id=2,
            user_id=1,
            user_name="Nanda (Mahasiswa)",
            title="Rapat Pengurus HIMA",
            start_datetime=now + timedelta(hours=5),
            end_datetime=now + timedelta(hours=7),
            status="confirmed",
        ),
    ]


def _load_local_snapshot() -> Tuple[List[RoomStatusInfo], Dict[int, List[BookingInfo]]]:
    now = datetime.now()
    bookings = _all_bookings()

    upcoming_by_room: Dict[int, List[BookingInfo]] = {
        int(room["id"]): [] for room in _SAMPLE_ROOMS
    }
    for booking in sorted(bookings, key=lambda b: b.start_datetime):
        if booking.end_datetime >= now and booking.status != "cancelled":
            upcoming_by_room.setdefault(booking.room_id, []).append(booking)

    rooms: List[RoomStatusInfo] = []
    for room in _SAMPLE_ROOMS:
        room_id = int(room["id"])
        room_bookings = upcoming_by_room.get(room_id, [])

        active_booking = next(
            (
                b
                for b in room_bookings
                if b.status == "confirmed"
                and b.start_datetime <= now <= b.end_datetime
            ),
            None,
        )
        next_booking = next(
            (
                b
                for b in room_bookings
                if b.status == "confirmed" and b.start_datetime > now
            ),
            None,
        )

        rooms.append(
            determine_room_status(
                room=room,
                active_booking=active_booking,
                next_booking=next_booking,
            )
        )

    return rooms, upcoming_by_room


def get_rooms_with_status() -> List[RoomStatusInfo]:
    """Mengambil daft ar ruangan beserta status warna (Merah/Hijau/Kuning)."""
    rooms, _ = _load_local_snapshot()
    return rooms


def get_upcoming_bookings(room_id: int) -> List[BookingInfo]:
    """Mengambil jadwal booking mendatang (dan yang sedang berjalan) untuk satu ruangan."""
    _, upcoming_by_room = _load_local_snapshot()
    return upcoming_by_room.get(room_id, [])


# ==============================================================================
# Integrasi booking (Tahap 4) — backend lokal, siap pindah ke MySQL
# ==============================================================================

def _find_conflict(
    room_id: int,
    start_dt: datetime,
    end_dt: datetime,
    exclude_booking_id: Optional[int] = None,
) -> Optional[BookingInfo]:
    """Mengembalikan booking yang menyebabkan bentrok, jika ada."""
    for booking in _all_bookings():
        if booking.room_id != room_id or booking.status == "cancelled":
            continue
        if exclude_booking_id is not None and booking.id == exclude_booking_id:
            continue
        if booking.start_datetime < end_dt and booking.end_datetime > start_dt:
            return booking
    return None


def check_booking_conflict(
    room_id: int,
    start_dt: datetime,
    end_dt: datetime,
    exclude_booking_id: Optional[int] = None,
) -> bool:
    """Cek bentrok jadwal: start_datetime < new_end AND end_datetime > new_start."""
    return _find_conflict(room_id, start_dt, end_dt, exclude_booking_id) is not None


def create_booking(
    room_id: int,
    user_id: int,
    title: str,
    start_dt: datetime,
    end_dt: datetime,
) -> int:
    """Validasi booking lalu simpan ke data sesi; kembalikan id booking baru."""
    title = title.strip()
    if not title:
        raise ValueError("Nama kegiatan tidak boleh kosong.")
    if len(title) > 150:
        raise ValueError("Nama kegiatan maksimal 150 karakter.")
    if end_dt <= start_dt:
        raise ValueError("Jam selesai harus setelah jam mulai.")
    if start_dt <= datetime.now():
        raise ValueError("Waktu mulai harus di masa depan.")

    room = _get_room(room_id)
    if room is None:
        raise ValueError("Ruangan tidak ditemukan.")
    if not room["is_active"]:
        raise ValueError(f"Ruangan {room['code']} sedang maintenance dan tidak bisa dipinjam.")

    conflict = _find_conflict(room_id, start_dt, end_dt)
    if conflict is not None:
        raise ValueError(
            "Jadwal bentrok dengan "
            f"'{conflict.title}' "
            f"({format_short_datetime(conflict.start_datetime)} - "
            f"{format_short_datetime(conflict.end_datetime)})."
        )

    booking_id = max([booking.id for booking in _all_bookings()] + [0]) + 1
    _SESSION_BOOKINGS[booking_id] = BookingInfo(
        id=booking_id,
        room_id=room_id,
        user_id=user_id,
        user_name=CURRENT_USER_NAME,
        title=title,
        start_datetime=start_dt,
        end_datetime=end_dt,
        status="confirmed",
    )
    return booking_id


def cancel_booking(booking_id: int, user_id: int) -> bool:
    """Tandai booking sebagai 'cancelled' milik peminjam yang sama."""
    booking = next((item for item in _all_bookings() if item.id == booking_id), None)
    if booking is None or booking.user_id != user_id or booking.status == "cancelled":
        return False
    _SESSION_BOOKINGS[booking_id] = replace(booking, status="cancelled")
    return True
