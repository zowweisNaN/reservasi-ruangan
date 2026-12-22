"""Lapisan data MySQL untuk status ruangan dan jadwal booking.

Semua data ruangan, pengguna, dan booking disimpan di MySQL (lihat schema.sql
dan config.py). Fungsi publik di bawah ini mempertahankan signature yang sama
dengan versi penyimpanan memori sebelumnya, sehingga main.py tidak berubah.
"""

from contextlib import closing
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import mysql.connector

from config import ENV_PATH, get_db_config
from models import (
    BookingInfo,
    RoomStatusInfo,
    determine_room_status,
    format_short_datetime,
)

SCHEMA_PATH = Path(__file__).with_name("schema.sql")
_INITIALIZED = False

CURRENT_USER_ID: Optional[int] = None
CURRENT_USER_NAME: Optional[str] = None
CURRENT_USER_ROLE: Optional[str] = None


class DatabaseUnavailableError(RuntimeError):
    """MySQL tidak dapat dijangkau atau schema gagal dijalankan."""


def _connect(database: bool = True):
    """Buat koneksi baru ke MySQL. database=False dipakai untuk membuat DB."""
    try:
        cfg = get_db_config()
    except ValueError as exc:
        raise DatabaseUnavailableError(
            f"Konfigurasi .env tidak valid: {exc}"
        ) from exc

    try:
        return mysql.connector.connect(
            host=cfg.host,
            port=cfg.port,
            user=cfg.user,
            password=cfg.password,
            database=cfg.database if database else None,
            connection_timeout=5,
            autocommit=False,
        )
    except mysql.connector.Error as exc:
        env_hint = (
            ""
            if ENV_PATH.is_file()
            else " File .env belum ditemukan — salin .env.example menjadi .env "
            "(Windows: copy .env.example .env | macOS/Linux: cp .env.example .env) "
            "lalu sesuaikan DB_PASSWORD."
        )
        raise DatabaseUnavailableError(
            "Tidak bisa terhubung ke MySQL. Pastikan MySQL berjalan dan .env "
            f"berisi konfigurasi yang benar ({cfg.user}@{cfg.host}:{cfg.port})."
            f"{env_hint} Detail: {exc.msg}"
        ) from exc


def _split_sql(script: str) -> List[str]:
    """Memecah script SQL menjadi statement per statement (schema sederhana)."""
    statements: List[str] = []
    buffer: List[str] = []
    for line in script.splitlines(keepends=True):
        if line.lstrip().startswith("--"):
            continue
        if ";" in line:
            head, _, tail = line.partition(";")
            buffer.append(head)
            statements.append("".join(buffer).strip())
            buffer = [tail]
        else:
            buffer.append(line)
    remainder = "".join(buffer).strip()
    if remainder:
        statements.append(remainder)
    return [statement for statement in statements if statement]


def init_db() -> None:
    """Buat database/tabel bila perlu dan muat seed data (sekali per proses)."""
    global _INITIALIZED
    if _INITIALIZED:
        return

    if not SCHEMA_PATH.is_file():
        raise DatabaseUnavailableError(f"schema.sql tidak ditemukan di {SCHEMA_PATH}.")

    script = SCHEMA_PATH.read_text(encoding="utf-8")
    try:
        # schema.sql memuat CREATE DATABASE/USE, jadi koneksi awal tanpa database.
        with closing(_connect(database=False)) as conn, conn.cursor() as cur:
            for statement in _split_sql(script):
                cur.execute(statement)
            conn.commit()
    except mysql.connector.Error as exc:
        raise DatabaseUnavailableError(
            "Gagal menjalankan schema.sql. Pastikan akun MySQL punya izin "
            f"CREATE/INSERT. Detail: {exc.msg}"
        ) from exc

    _INITIALIZED = True


def _ensure_ready() -> None:
    if not _INITIALIZED:
        init_db()


def _fetch_all(cur, sql: str, params: Tuple = ()) -> List[dict]:
    cur.execute(sql, params)
    rows = cur.fetchall()
    if not rows:
        return []
    if isinstance(rows[0], dict):
        return rows
    columns = [column[0] for column in cur.description]
    return [dict(zip(columns, row)) for row in rows]


def _get_room(room_id: int) -> Optional[dict]:
    """Mengembalikan data ruangan berdasarkan id, atau None."""
    _ensure_ready()
    with closing(_connect()) as conn, conn.cursor(dictionary=True) as cur:
        rows = _fetch_all(
            cur,
            "SELECT id, code, name, building, capacity, is_active "
            "FROM rooms WHERE id = %s",
            (int(room_id),),
        )
    return rows[0] if rows else None


def get_user_by_nim(nim_or_id: str) -> Optional[dict]:
    """Mengembalikan data pengguna berdasarkan NIM, atau None bila tidak ada."""
    _ensure_ready()
    with closing(_connect()) as conn, conn.cursor(dictionary=True) as cur:
        rows = _fetch_all(
            cur,
            "SELECT id, nim_or_id, name, role FROM users WHERE nim_or_id = %s",
            (nim_or_id.strip(),),
        )
    return rows[0] if rows else None


def add_room(code: str, name: str, building: str, capacity: int) -> int:
    """Menambahkan ruangan aktif (bisa dipinjam); kembalikan id ruangan baru."""
    code = code.strip().upper()
    name = name.strip()
    building = building.strip()
    if not code or not name or not building:
        raise ValueError("Kode, nama, dan gedung ruangan wajib diisi.")
    if len(code) > 20 or len(name) > 100 or len(building) > 100:
        raise ValueError("Kode/nama/gedung terlalu panjang (maks. 20/100/100 karakter).")
    try:
        capacity = int(capacity)
    except (TypeError, ValueError):
        raise ValueError("Kapasitas harus angka.")
    if capacity <= 0:
        raise ValueError("Kapasitas harus lebih dari 0.")

    _ensure_ready()
    with closing(_connect()) as conn, conn.cursor() as cur:
        cur.execute("SELECT id FROM rooms WHERE code = %s", (code,))
        if cur.fetchone():
            raise ValueError(f"Kode ruangan '{code}' sudah ada.")
        cur.execute(
            "INSERT INTO rooms (code, name, building, capacity, is_active) "
            "VALUES (%s, %s, %s, %s, TRUE)",
            (code, name, building, capacity),
        )
        room_id = cur.lastrowid
        conn.commit()
    return int(room_id)


def set_room_active(room_id: int, is_active: bool) -> bool:
    """Aktifkan (aman/dapat dipinjam) atau nonaktifkan (maintenance) ruangan."""
    _ensure_ready()
    with closing(_connect()) as conn, conn.cursor() as cur:
        cur.execute(
            "UPDATE rooms SET is_active = %s WHERE id = %s",
            (1 if is_active else 0, int(room_id)),
        )
        changed = cur.rowcount == 1
        conn.commit()
    return changed


def _build_booking_info(row: dict) -> BookingInfo:
    return BookingInfo(
        id=int(row["id"]),
        room_id=int(row["room_id"]),
        user_id=int(row["user_id"]),
        user_name=str(row["user_name"]),
        title=str(row["title"]),
        start_datetime=row["start_datetime"],
        end_datetime=row["end_datetime"],
        status=str(row["status"]),
    )


_BOOKING_SELECT = """
    SELECT b.id, b.room_id, b.user_id, u.name AS user_name, b.title,
           b.start_datetime, b.end_datetime, b.status
    FROM bookings b
    JOIN users u ON u.id = b.user_id
"""


def _load_upcoming(room_id: int) -> List[BookingInfo]:
    """Ambil booking aktif/mendatang satu ruangan (status bukan cancelled)."""
    _ensure_ready()
    with closing(_connect()) as conn, conn.cursor(dictionary=True) as cur:
        rows = _fetch_all(
            cur,
            _BOOKING_SELECT
            + """
            WHERE b.room_id = %s
              AND b.status <> 'cancelled'
              AND b.end_datetime >= NOW()
            ORDER BY b.start_datetime
            """,
            (int(room_id),),
        )
    return [_build_booking_info(row) for row in rows]


def get_rooms_with_status() -> List[RoomStatusInfo]:
    """Mengambil daftar ruangan beserta status warna (Merah/Hijau/Kuning)."""
    _ensure_ready()
    now = datetime.now()
    with closing(_connect()) as conn, conn.cursor(dictionary=True) as cur:
        rows = _fetch_all(
            cur,
            """
            SELECT r.id, r.code, r.name, r.building, r.capacity, r.is_active,
                   b.id AS booking_id, b.user_id, b.title, b.start_datetime,
                   b.end_datetime, b.status, u.name AS user_name
            FROM rooms r
            LEFT JOIN bookings b
              ON b.room_id = r.id
             AND b.status <> 'cancelled'
             AND b.end_datetime >= NOW()
            LEFT JOIN users u ON u.id = b.user_id
            ORDER BY r.id, b.start_datetime
            """,
        )

    rooms: Dict[int, dict] = {}
    upcoming_by_room: Dict[int, List[BookingInfo]] = {}
    for row in rows:
        room_id = int(row["id"])
        rooms.setdefault(room_id, row)
        if row["booking_id"] is None:
            continue
        upcoming_by_room.setdefault(room_id, []).append(
            _build_booking_info(
                {
                    "id": row["booking_id"],
                    "room_id": room_id,
                    "user_id": row["user_id"],
                    "user_name": row["user_name"],
                    "title": row["title"],
                    "start_datetime": row["start_datetime"],
                    "end_datetime": row["end_datetime"],
                    "status": row["status"],
                }
            )
        )

    result: List[RoomStatusInfo] = []
    for room_id, room in rooms.items():
        upcoming = upcoming_by_room.get(room_id, [])
        active_booking = next(
            (
                booking
                for booking in upcoming
                if booking.start_datetime <= now <= booking.end_datetime
            ),
            None,
        )
        next_booking = next(
            (booking for booking in upcoming if booking.start_datetime > now),
            None,
        )
        result.append(
            determine_room_status(
                room=room,
                active_booking=active_booking,
                next_booking=next_booking,
            )
        )
    return result


def get_booking_report() -> List[dict]:
    """Laporan booking per ruangan memakai JOIN + GROUP BY.

    Ruangan tanpa booking tetap muncul dengan nol (LEFT JOIN).
    """
    _ensure_ready()
    with closing(_connect()) as conn, conn.cursor(dictionary=True) as cur:
        rows = _fetch_all(
            cur,
            """
            SELECT r.id, r.code, r.name,
                   COUNT(b.id) AS total_booking,
                   COALESCE(SUM(CASE WHEN b.status = 'confirmed' THEN 1 ELSE 0 END), 0) AS aktif,
                   COALESCE(SUM(CASE WHEN b.status = 'cancelled' THEN 1 ELSE 0 END), 0) AS batal,
                   COALESCE(SUM(CASE WHEN b.status = 'confirmed'
                                    THEN TIMESTAMPDIFF(MINUTE, b.start_datetime, b.end_datetime)
                                    ELSE 0 END), 0) AS total_menit
            FROM rooms r
            LEFT JOIN bookings b ON b.room_id = r.id
            GROUP BY r.id, r.code, r.name
            ORDER BY r.code
            """,
        )
    return rows


def get_upcoming_bookings(room_id: int) -> List[BookingInfo]:
    """Mengambil jadwal booking mendatang (dan yang sedang berjalan) untuk satu ruangan."""
    return _load_upcoming(room_id)


# ==============================================================================
# Integrasi booking (Tahap 4) — backend MySQL
# ==============================================================================

def _find_conflict(
    room_id: int,
    start_dt: datetime,
    end_dt: datetime,
    exclude_booking_id: Optional[int] = None,
) -> Optional[BookingInfo]:
    """Mengembalikan booking yang menyebabkan bentrok, jika ada."""
    _ensure_ready()
    sql = _BOOKING_SELECT + """
        WHERE b.room_id = %s
          AND b.status <> 'cancelled'
          AND b.start_datetime < %s
          AND b.end_datetime > %s
    """
    params: Tuple = (int(room_id), end_dt, start_dt)
    if exclude_booking_id is not None:
        sql += " AND b.id <> %s"
        params += (int(exclude_booking_id),)
    sql += " ORDER BY b.start_datetime LIMIT 1"

    with closing(_connect()) as conn, conn.cursor(dictionary=True) as cur:
        rows = _fetch_all(cur, sql, params)
    return _build_booking_info(rows[0]) if rows else None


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
    """Validasi booking lalu simpan ke tabel bookings; kembalikan id booking baru."""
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

    _ensure_ready()
    with closing(_connect()) as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO bookings (room_id, user_id, title, start_datetime, "
            "end_datetime, status) VALUES (%s, %s, %s, %s, %s, 'confirmed')",
            (int(room_id), int(user_id), title, start_dt, end_dt),
        )
        booking_id = cur.lastrowid
        conn.commit()
    return int(booking_id)


def cancel_booking(booking_id: int, user_id: int) -> bool:
    """Tandai booking sebagai 'cancelled' milik peminjam yang sama."""
    _ensure_ready()
    with closing(_connect()) as conn, conn.cursor() as cur:
        cur.execute(
            "UPDATE bookings SET status = 'cancelled' "
            "WHERE id = %s AND user_id = %s AND status <> 'cancelled'",
            (int(booking_id), int(user_id)),
        )
        changed = cur.rowcount == 1
        conn.commit()
    return changed