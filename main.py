"""Entry point aplikasi TUI Sistem Reservasi Ruangan Kampus."""

import os
import sys
import time
from datetime import datetime
from typing import List, Optional, Tuple

from rich.console import Console
from rich.live import Live

import db
from db import get_rooms_with_status, get_upcoming_bookings
from models import BookingInfo, RoomStatusInfo, format_date, format_time_range
from ui_screens import (
    build_dashboard_layout,
    render_dashboard,
    build_booking_form_panel,
    build_cancel_form_panel,
)

AUTO_REFRESH = True
REFRESH_INTERVAL_SECONDS = 1.0
REFRESH_PER_SECOND = 4


def _read_windows_key(timeout: float) -> str:
    import msvcrt

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if msvcrt.kbhit():
            ch = msvcrt.getwch()
            if ch in ("\x00", "\xe0"):
                ext = msvcrt.getwch()
                return {"H": "UP", "P": "DOWN"}.get(ext, "")
            return ch.upper()
        time.sleep(0.05)
    return ""


def _read_posix_key(timeout: float) -> str:
    import select
    import termios
    import tty

    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        ready, _, _ = select.select([sys.stdin], [], [], timeout)
        if not ready:
            return ""
        ch = sys.stdin.read(1)
        if ch == "\x1b":
            seq_ready, _, _ = select.select([sys.stdin], [], [], 0.05)
            if seq_ready:
                seq = sys.stdin.read(2)
                return {"[A": "UP", "[B": "DOWN"}.get(seq, "")
            return ""
        return ch.upper()
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)


def read_command(timeout: float = REFRESH_INTERVAL_SECONDS) -> str:
    """Membaca tombol navigasi tanpa memblokir auto-refresh pada terminal interaktif."""
    if os.name == "nt" and sys.stdin.isatty():
        return _read_windows_key(timeout)
    if sys.stdin.isatty():
        return _read_posix_key(timeout)

    try:
        return input("Perintah [W/S/R/B/C/Q]: ").strip().upper()
    except EOFError:
        return "Q"


def load_state(selected_index: int) -> Tuple[List[RoomStatusInfo], List[BookingInfo], int]:
    """Memuat daftar ruangan dan jadwal upcoming ruangan terpilih."""
    rooms = get_rooms_with_status()
    if not rooms:
        return [], [], 0
    idx = max(0, min(selected_index, len(rooms) - 1))
    upcoming = get_upcoming_bookings(rooms[idx].id)
    return rooms, upcoming, idx


def _handle_command(
    cmd: str,
    rooms: List[RoomStatusInfo],
    selected_index: int,
) -> Tuple[int, str, bool]:
    """Memproses tombol pengguna dan mengembalikan (selected_index, status_message, should_quit)."""
    if cmd in ("Q", "\x03"):
        return selected_index, "", True
    if cmd in ("W", "UP", "K") and rooms:
        return (selected_index - 1) % len(rooms), "", False
    if cmd in ("S", "DOWN", "J") and rooms:
        return (selected_index + 1) % len(rooms), "", False
    if cmd.isdigit() and rooms:
        num = int(cmd)
        if 1 <= num <= len(rooms):
            return num - 1, "", False
    if cmd == "R":
        return selected_index, "Data berhasil diperbarui.", False
    return selected_index, "", False


def _parse_datetime_input(date_raw: str, time_raw: str) -> datetime:
    """Memparsing tanggal dan jam dari input form booking."""
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            day = datetime.strptime(date_raw.strip(), fmt).date()
            break
        except ValueError:
            continue
    else:
        raise ValueError("Format tanggal harus YYYY-MM-DD atau DD/MM/YYYY.")

    clock_raw = time_raw.strip().replace(".", ":")
    for fmt in ("%H:%M", "%H%M"):
        try:
            clock = datetime.strptime(clock_raw, fmt).time()
            break
        except ValueError:
            continue
    else:
        raise ValueError("Format jam harus HH.MM atau HH:MM.")
    return datetime.combine(day, clock)


def _selected_room(
    rooms: List[RoomStatusInfo],
    selected_index: int,
) -> Optional[RoomStatusInfo]:
    if rooms and 0 <= selected_index < len(rooms):
        return rooms[selected_index]
    return None


def _booking_form(console: Console, rooms: List[RoomStatusInfo], selected_index: int) -> str:
    """Form pembuatan booking; mengembalikan pesan status untuk dashboard."""
    room = _selected_room(rooms, selected_index)
    if room is None:
        return "Pilih ruangan terlebih dahulu."
    if not room.is_active:
        return f"Ruangan {room.name} sedang maintenance dan tidak bisa dipinjam."

    while True:
        console.clear()
        console.print(build_booking_form_panel(room))
        title = input("Nama kegiatan (kosong = batal): ").strip()
        if not title:
            return "Booking dibatalkan."

        default_date = datetime.now().strftime("%Y-%m-%d")
        date_raw = input(f"Tanggal YYYY-MM-DD [default {default_date}]: ").strip() or default_date
        start_raw = input("Jam mulai HH.MM: ").strip()
        end_raw = input("Jam selesai HH.MM: ").strip()

        try:
            start_dt = _parse_datetime_input(date_raw, start_raw)
            end_dt = _parse_datetime_input(date_raw, end_raw)
            booking_id = db.create_booking(
                room.id, db.CURRENT_USER_ID, title, start_dt, end_dt
            )
            return (
                f"Booking berhasil #{booking_id}: {title} "
                f"({format_date(start_dt)} {format_time_range(start_dt, end_dt)})"
            )
        except ValueError as exc:
            console.print(f"[red]Gagal:[/] {exc}")
            if input("Coba lagi? [Y/n]: ").strip().lower() in ("n", "tidak", "no"):
                return "Booking dibatalkan."


def _cancel_form(console: Console, rooms: List[RoomStatusInfo], selected_index: int) -> str:
    """Form pembatalan booking milik sendiri; mengembalikan pesan status."""
    room = _selected_room(rooms, selected_index)
    if room is None:
        return "Pilih ruangan terlebih dahulu."

    bookings = db.get_upcoming_bookings(room.id)
    if not bookings:
        return "Tidak ada booking aktif atau mendatang untuk ruangan ini."

    console.clear()
    console.print(build_cancel_form_panel(room, bookings))
    raw = input("Nomor booking yang ingin dibatalkan (kosong = batal): ").strip()
    if not raw:
        return "Pembatalan dibatalkan."
    if not raw.isdigit():
        return "Nomor booking harus angka."
    idx = int(raw)
    if not 1 <= idx <= len(bookings):
        return f"Nomor harus antara 1 dan {len(bookings)}."

    booking = bookings[idx - 1]
    if booking.user_id != db.CURRENT_USER_ID:
        return "Anda hanya bisa membatalkan booking milik sendiri."
    if input(f"Batalkan '{booking.title}'? [y/N]: ").strip().lower() not in ("y", "yes"):
        return "Pembatalan dibatalkan."
    if db.cancel_booking(booking.id, db.CURRENT_USER_ID):
        return f"Booking '{booking.title}' dibatalkan."
    return "Gagal membatalkan booking."


def main() -> int:
    console = Console()
    selected_index = 0
    status_message = ""
    status_expires_at = 0.0

    if not sys.stdin.isatty():
        while True:
            rooms, upcoming, selected_index = load_state(selected_index=selected_index)
            render_dashboard(
                console=console,
                rooms=rooms,
                selected_index=selected_index,
                upcoming_bookings=upcoming,
                status_message=status_message,
                auto_refresh=AUTO_REFRESH,
            )
            cmd = read_command()
            if cmd in ("B", "C"):
                if cmd == "B":
                    status_message = _booking_form(console, rooms, selected_index)
                else:
                    status_message = _cancel_form(console, rooms, selected_index)
                status_expires_at = time.monotonic() + 6.0
                continue
            selected_index, status_message, should_quit = _handle_command(
                cmd, rooms, selected_index
            )
            if should_quit:
                console.print("\nSampai jumpa!")
                return 0

    rooms, upcoming, selected_index = load_state(selected_index=selected_index)
    initial_layout = build_dashboard_layout(
        rooms=rooms,
        selected_index=selected_index,
        upcoming_bookings=upcoming,
        status_message=status_message,
        auto_refresh=AUTO_REFRESH,
    )

    with Live(
        initial_layout,
        console=console,
        auto_refresh=AUTO_REFRESH,
        refresh_per_second=REFRESH_PER_SECOND,
        screen=True,
    ) as live:
        while True:
            if status_message and time.monotonic() >= status_expires_at:
                status_message = ""

            rooms, upcoming, selected_index = load_state(selected_index=selected_index)
            live.update(
                build_dashboard_layout(
                    rooms=rooms,
                    selected_index=selected_index,
                    upcoming_bookings=upcoming,
                    status_message=status_message,
                    auto_refresh=AUTO_REFRESH,
                )
            )

            cmd = read_command(timeout=REFRESH_INTERVAL_SECONDS)
            if not cmd:
                continue

            if cmd in ("B", "C"):
                live.stop()
                if cmd == "B":
                    status_message = _booking_form(console, rooms, selected_index)
                else:
                    status_message = _cancel_form(console, rooms, selected_index)
                status_expires_at = time.monotonic() + 6.0
                live.start(refresh=True)
                continue

            selected_index, new_message, should_quit = _handle_command(
                cmd, rooms, selected_index
            )
            if should_quit:
                break
            if new_message:
                status_message = new_message
                status_expires_at = time.monotonic() + 3.0

    console.print("Sampai jumpa!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
