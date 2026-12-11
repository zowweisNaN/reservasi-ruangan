"""Lapisan data lokal sementara (tanpa MySQL) untuk status ruangan dan jadwal booking.

Catatan: Integrasi MySQL (lihat schema.sql & config.py) serta fitur Tahap 4
disiapkan sebagai TODO untuk commit berikutnya.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

from models import BookingInfo, RoomStatusInfo, determine_room_status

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
    bookings = _build_sample_bookings()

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
    """Mengambil daftar ruangan beserta status warna (Merah/Hijau/Kuning)."""
    rooms, _ = _load_local_snapshot()
    return rooms


def get_upcoming_bookings(room_id: int) -> List[BookingInfo]:
    """Mengambil jadwal booking mendatang (dan yang sedang berjalan) untuk satu ruangan."""
    _, upcoming_by_room = _load_local_snapshot()
    return upcoming_by_room.get(room_id, [])


# ==============================================================================
# TODO (Commit Lanjutan — Integrasi MySQL & Tahap 4)
# 1. Sambungkan get_rooms_with_status() & get_upcoming_bookings() ke MySQL (schema.sql).
# 2. Implementasikan fungsi pembuatan, validasi bentrok, dan pembatalan booking di bawah.
# ==============================================================================


def check_booking_conflict(
    room_id: int,
    start_dt: datetime,
    end_dt: datetime,
    exclude_booking_id: Optional[int] = None,
) -> bool:
    """Cek bentrok jadwal: start_datetime < new_end AND end_datetime > new_start."""
    raise NotImplementedError("TODO: Implementasikan pengecekan bentrok jadwal.")


def create_booking(
    room_id: int,
    user_id: int,
    title: str,
    start_dt: datetime,
    end_dt: datetime,
) -> int:
    """Validasi bentrok lalu simpan booking baru."""
    raise NotImplementedError("TODO: Implementasikan pembuatan booking baru.")


def cancel_booking(booking_id: int, user_id: int) -> bool:
    """Ubah status booking menjadi 'cancelled' oleh peminjam atau admin."""
    raise NotImplementedError("TODO: Implementasikan pembatalan booking.")
