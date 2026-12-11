"""Entry point aplikasi TUI Sistem Reservasi Ruangan Kampus."""

import os
import sys
import time
from typing import List, Tuple

from rich.console import Console
from rich.live import Live

from db import get_rooms_with_status, get_upcoming_bookings
from models import BookingInfo, RoomStatusInfo
from ui_screens import (
    build_dashboard_layout,
    render_dashboard,
    show_booking_form_placeholder,
    show_cancel_booking_placeholder,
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
    if cmd == "B":
        return selected_index, show_booking_form_placeholder(), False
    if cmd == "C":
        return selected_index, show_cancel_booking_placeholder(), False
    return selected_index, "", False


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
