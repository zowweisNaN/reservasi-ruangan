"""Entry point aplikasi TUI Sistem Reservasi Ruangan Kampus."""

import os
import sys
import time
from datetime import date, datetime, time as dt_time, timedelta
from typing import List, Optional, Tuple

try:
    from rich.console import Console
    from rich.live import Live
    from rich.table import Table
    import db
except ModuleNotFoundError as exc:
    raise SystemExit(
        f"Dependency '{exc.name}' belum terinstall.\n"
        "Jalankan: pip install -r requirements.txt"
    ) from exc
from db import get_rooms_with_status, get_upcoming_bookings
from models import BookingInfo, RoomStatusInfo, format_date, format_time_range
from ui_screens import (
    BookingDraft,
    FIX_OPTION_KEYS,
    build_dashboard_layout,
    render_dashboard,
    build_booking_screen,
    build_booking_fix_panel,
    build_cancel_form_panel,
    clear_screen,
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


def _parse_date(raw: str) -> date:
    """Menerima DD-MM-YYYY, DD/MM/YYYY, YYYY-MM-DD, DDMMYYYY, atau DDMMYY."""
    text = raw.strip()
    if not text:
        raise ValueError(
            "Format tanggal: DD-MM-YYYY, DD/MM/YYYY, YYYY-MM-DD, DDMMYYYY, atau DDMMYY."
        )
    if text.isdigit() and len(text) == 8:
        text = f"{text[:2]}-{text[2:4]}-{text[4:]}"
    elif text.isdigit() and len(text) == 6:
        text = f"{text[:2]}-{text[2:4]}-20{text[4:]}"
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise ValueError(
        "Format tanggal: DD-MM-YYYY, DD/MM/YYYY, YYYY-MM-DD, DDMMYYYY, atau DDMMYY."
    )


def _parse_time(raw: str) -> dt_time:
    """Menerima HH:MM, HH.MM, HHMM 4 digit, atau HH 2 digit."""
    text = raw.strip()
    if not text:
        raise ValueError("Format jam harus HH:MM, HH.MM, HHMM, atau HH.")
    if text.isdigit():
        if len(text) == 4:
            text = f"{text[:2]}:{text[2:]}"
        elif len(text) == 2:
            text = f"{text}:00"
    for fmt in ("%H:%M", "%H.%M"):
        try:
            return datetime.strptime(text, fmt).time()
        except ValueError:
            continue
    raise ValueError("Format jam harus HH:MM, HH.MM, HHMM, atau HH.")


def _normalize_date(raw: str, default: str) -> str:
    """Kembalikan tanggal dengan format DD-MM-YYYY, atau raw jika tidak valid."""
    raw = raw.strip()
    if not raw:
        return default
    try:
        return _parse_date(raw).strftime("%d-%m-%Y")
    except ValueError:
        return raw


def _normalize_time(raw: str, default: str) -> str:
    """Kembalikan jam dengan format HH:MM, atau raw jika tidak valid."""
    raw = raw.strip()
    if not raw:
        return default
    try:
        return _parse_time(raw).strftime("%H:%M")
    except ValueError:
        return raw


def _prompt_line(label: str, default: str = "") -> str:
    """Membaca satu baris input dengan label rata dan nilai default."""
    hint = f" [{default}]" if default else ""
    raw = input(f"  {label:<16}{hint}: ").strip()
    return raw or default


def _selected_room(
    rooms: List[RoomStatusInfo],
    selected_index: int,
) -> Optional[RoomStatusInfo]:
    if rooms and 0 <= selected_index < len(rooms):
        return rooms[selected_index]
    return None


BOOKING_FIELDS = (
    ("title", "Nama kegiatan"),
    ("date", "Tanggal"),
    ("start", "Jam mulai"),
    ("end", "Jam selesai"),
)


def _parse_booking_datetimes(draft: BookingDraft) -> Tuple[datetime, datetime]:
    """Mengubah draft menjadi datetime valid, atau menjalankan ValueError."""
    booking_date = _parse_date(draft.date)
    start_dt = datetime.combine(booking_date, _parse_time(draft.start))
    end_dt = datetime.combine(booking_date, _parse_time(draft.end))
    if end_dt <= start_dt:
        raise ValueError("Jam selesai harus setelah jam mulai.")
    if start_dt <= datetime.now():
        raise ValueError("Waktu mulai harus di masa depan.")
    return start_dt, end_dt


def _read_fix_key() -> str:
    """Baca satu tombol untuk navigasi pilihan data."""
    while True:
        cmd = read_command(timeout=0.2)
        if cmd:
            return cmd


def _ask_fix_field(
    console: Console,
    draft: BookingDraft,
    error: str = "",
) -> Optional[str]:
    """Memilih bagian data seperti tabel; None berarti batal."""
    if not sys.stdin.isatty():
        while True:
            clear_screen(console)
            console.print(build_booking_fix_panel(draft, 0, error))
            raw = input("  Pilih bagian (1-4, 0 = batal): ").strip()
            if raw in ("0", ""):
                return None
            if raw.isdigit() and 1 <= int(raw) <= 4:
                return FIX_OPTION_KEYS[int(raw) - 1]
            print("  Pilihan tidak valid.")

    selected = 0
    while True:
        clear_screen(console)
        console.print(build_booking_fix_panel(draft, selected, error))
        cmd = _read_fix_key()
        if cmd in ("UP", "W", "\x1b[D"):
            selected = (selected - 1) % len(FIX_OPTION_KEYS)
        elif cmd in ("DOWN", "S", "\x1b[C"):
            selected = (selected + 1) % len(FIX_OPTION_KEYS)
        elif cmd in ("\r", "\n", "ENTER"):
            return FIX_OPTION_KEYS[selected]
        elif cmd in ("0", "Q", "\x03", "\x1b"):
            return None
        elif cmd in ("1", "2", "3", "4"):
            return FIX_OPTION_KEYS[int(cmd) - 1]


def _default_slot(room_id: int) -> Tuple[datetime, datetime]:
    """Cari slot dua jam pertama yang tidak bentrok, mulai dari jam depan."""
    start = datetime.now().replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    for _ in range(48):
        end = start + timedelta(hours=2)
        if end.date() != start.date():
            end = start.replace(hour=23, minute=59)
        if end > start and not db.check_booking_conflict(room_id, start, end):
            return start, end
        start += timedelta(hours=1)
    start = (datetime.now() + timedelta(days=1)).replace(
        hour=9, minute=0, second=0, microsecond=0
    )
    return start, start + timedelta(hours=2)


def _current_user_id() -> int:
    """Mengembalikan id pengguna aktif (pastikan sudah login)."""
    if db.CURRENT_USER_ID is None:
        raise RuntimeError("Pengguna belum login.")
    return db.CURRENT_USER_ID


def _booking_form(console: Console, rooms: List[RoomStatusInfo], selected_index: int) -> str:
    """Form pembuatan booking dengan pratinjau live; kembalikan pesan status."""
    room = _selected_room(rooms, selected_index)
    if room is None:
        return "Pilih ruangan terlebih dahulu."
    if not room.is_active:
        return f"Ruangan {room.name} sedang maintenance dan tidak bisa dipinjam."

    upcoming = db.get_upcoming_bookings(room.id)
    draft = BookingDraft()
    default_start, default_end = _default_slot(room.id)

    def default_for(key: str) -> str:
        return {
            "date": default_start.date().strftime("%d-%m-%Y"),
            "start": default_start.strftime("%H:%M"),
            "end": default_end.strftime("%H:%M"),
        }.get(key, "")

    def prompt_field(key: str) -> bool:
        label = dict(BOOKING_FIELDS)[key]
        default = getattr(draft, key) or default_for(key)
        raw = _prompt_line(label, default)
        if key == "date":
            raw = _normalize_date(raw, default)
        elif key in ("start", "end"):
            raw = _normalize_time(raw, default)
        setattr(draft, key, raw)
        return not (key == "title" and not raw)

    while True:
        clear_screen(console)
        console.print(build_booking_screen(room, upcoming, draft))

        if not draft.is_complete():
            missing = next(key for key, _ in BOOKING_FIELDS if not getattr(draft, key))
            if not prompt_field(missing):
                return "Booking dibatalkan."
            continue

        try:
            start_dt, end_dt = _parse_booking_datetimes(draft)
            if db.check_booking_conflict(room.id, start_dt, end_dt):
                raise ValueError("Jadwal bentrok dengan booking lain pada ruangan ini.")
        except ValueError as exc:
            action = _ask_fix_field(console, draft, str(exc))
            if action is None:
                return "Booking dibatalkan."
            clear_screen(console)
            console.print(build_booking_screen(room, upcoming, draft))
            if not prompt_field(action):
                return "Booking dibatalkan."
            continue

        choice = input("  Konfirmasi (y/n/0): ").strip().lower()
        if choice in ("y", "yes"):
            try:
                booking_id = db.create_booking(
                    room.id, _current_user_id(), draft.title, start_dt, end_dt
                )
                return (
                    f"Booking berhasil #{booking_id}: {draft.title} "
                    f"({format_date(start_dt)} {format_time_range(start_dt, end_dt)})"
                )
            except ValueError as exc:
                console.print(f"  [red]Gagal:[/] {exc}")
                console.print("  Tekan enter untuk kembali ke form...")
                input()
                return "Booking dibatalkan."
        if choice in ("n", "tidak", "no"):
            action = _ask_fix_field(console, draft)
            if action is None:
                return "Booking dibatalkan."
            clear_screen(console)
            console.print(build_booking_screen(room, upcoming, draft))
            if not prompt_field(action):
                return "Booking dibatalkan."
            continue
        if choice in ("0", ""):
            return "Booking dibatalkan."
        console.print("  [yellow]Input tidak valid. Ketik y, n, atau 0.[/]")


def _cancel_form(console: Console, rooms: List[RoomStatusInfo], selected_index: int) -> str:
    """Form pembatalan booking milik sendiri; mengembalikan pesan status."""
    room = _selected_room(rooms, selected_index)
    if room is None:
        return "Pilih ruangan terlebih dahulu."

    bookings = db.get_upcoming_bookings(room.id)
    if not bookings:
        return "Tidak ada booking aktif atau mendatang untuk ruangan ini."

    clear_screen(console)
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
    if booking.user_id != _current_user_id():
        return "Anda hanya bisa membatalkan booking milik sendiri."
    if input(f"Batalkan '{booking.title}'? [y/N]: ").strip().lower() not in ("y", "yes"):
        return "Pembatalan dibatalkan."
    if db.cancel_booking(booking.id, _current_user_id()):
        return f"Booking '{booking.title}' dibatalkan."
    return "Gagal membatalkan booking."


def _login(console: Console) -> bool:
    """Meminta NIM pengguna aktif. Mengembalikan False bila user batal."""
    console.print()
    console.print("[bold]Sistem Reservasi Ruangan[/]")
    console.print("Masukkan NIM terdaftar (Q untuk keluar).")
    while True:
        try:
            nim = input("  NIM: ").strip()
        except EOFError:
            console.print()
            return False
        if nim.lower() in ("q", "quit", "0"):
            return False
        if not nim:
            console.print("  [yellow]NIM tidak boleh kosong.[/]")
            continue
        user = db.get_user_by_nim(nim)
        if user is None:
            console.print(f"  [red]NIM '{nim}' tidak ditemukan.[/] Coba lagi.")
            continue
        db.CURRENT_USER_ID = int(user["id"])
        db.CURRENT_USER_NAME = str(user["name"])
        db.CURRENT_USER_ROLE = str(user["role"])
        console.print(f"  [green]Login sebagai[/] {user['name']} ({user['nim_or_id']}).")
        return True


def _admin_room_menu(console: Console) -> None:
    """Menu admin: tambah ruangan dan ubah kondisi ruangan."""
    while True:
        clear_screen(console)
        console.print("[bold]Manajemen Ruangan (Admin)[/]")
        console.print("  1) Tambah ruangan")
        console.print("  2) Ubah kondisi ruangan")
        console.print("  0) Kembali")
        choice = input("  Pilih: ").strip()
        if choice == "0":
            return
        if choice == "1":
            _admin_add_room(console)
        elif choice == "2":
            _admin_change_condition(console)
        else:
            console.print("  [yellow]Pilihan tidak valid.[/]")
            input("  Enter untuk kembali...")


def _admin_add_room(console: Console) -> None:
    console.print()
    code = input("  Kode ruangan (mis. LAB-02): ").strip().upper()
    name = input("  Nama ruangan: ").strip()
    building = input("  Gedung: ").strip()
    capacity_raw = input("  Kapasitas: ").strip()

    if not code or not name or not building:
        console.print("  [red]Kode, nama, dan gedung wajib diisi.[/]")
        input("  Enter...")
        return
    try:
        capacity = int(capacity_raw)
    except ValueError:
        console.print("  [red]Kapasitas harus angka.[/]")
        input("  Enter...")
        return
    try:
        room_id = db.add_room(code, name, building, capacity)
    except ValueError as exc:
        console.print(f"  [red]Gagal:[/] {exc}")
        input("  Enter...")
        return
    console.print(f"  [green]Ruangan {code} ditambahkan (ID {room_id}).[/]")
    input("  Enter...")


def _admin_change_condition(console: Console) -> None:
    rooms = db.get_rooms_with_status()
    if not rooms:
        console.print("  [yellow]Belum ada ruangan.[/]")
        input("  Enter...")
        return
    console.print()
    for idx, room in enumerate(rooms, start=1):
        status = "MAINTENANCE" if not room.is_active else "AVAILABLE"
        console.print(f"  {idx}) {room.code} - {room.name} ({status})")
    raw = input("  Nomor ruangan (0 = batal): ").strip()
    if not raw.isdigit() or not 1 <= int(raw) <= len(rooms):
        console.print("  [yellow]Pilihan tidak valid.[/]")
        input("  Enter...")
        return
    room = rooms[int(raw) - 1]
    console.print("  1) Aman (available)")
    console.print("  2) Maintenance")
    kondisi = input("  Kondisi baru (1/2): ").strip()
    if kondisi == "1":
        changed = db.set_room_active(room.id, True)
        label = "Aman"
    elif kondisi == "2":
        changed = db.set_room_active(room.id, False)
        label = "Maintenance"
    else:
        console.print("  [yellow]Pilihan tidak valid.[/]")
        input("  Enter...")
        return
    if changed:
        console.print(f"  [green]{room.code} sekarang: {label}.[/]")
    else:
        console.print("  [red]Gagal mengubah kondisi.[/]")
    input("  Enter...")


def _show_report(console: Console) -> None:
    rows = db.get_booking_report()
    clear_screen(console)
    console.print("[bold]Laporan Booking per Ruangan[/]")
    console.print("[dim]Memakai JOIN bookings + rooms dan GROUP BY.[/]\n")

    table = Table(show_header=True, header_style="cyan")
    table.add_column("Kode", style="cyan")
    table.add_column("Ruangan")
    table.add_column("Total", justify="right")
    table.add_column("Aktif", justify="right")
    table.add_column("Batal", justify="right")
    table.add_column("Durasi (jam)", justify="right")

    total_booking = 0
    for row in rows:
        total_booking += int(row["total_booking"])
        table.add_row(
            str(row["code"]),
            str(row["name"]),
            str(row["total_booking"]),
            str(row["aktif"]),
            str(row["batal"]),
            f"{int(row['total_menit']) / 60:.1f}",
        )
    console.print(table)
    console.print(
        f"\n[bold]Total booking:[/] {total_booking}   "
        f"[bold]Jumlah ruangan:[/] {len(rows)}"
    )
    input("  Enter untuk kembali...")


def main() -> int:
    console = Console()
    try:
        db.init_db()
    except db.DatabaseUnavailableError as exc:
        console.print(f"[red]Database tidak tersedia:[/] {exc}")
        console.print("[yellow]Pastikan MySQL berjalan dan file .env sudah benar, lalu coba lagi.[/]")
        return 1

    if not _login(console):
        console.print("Sampai jumpa!")
        return 0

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
                user_label=db.CURRENT_USER_NAME or "User",
                status_message=status_message,
                auto_refresh=AUTO_REFRESH,
                is_admin=db.CURRENT_USER_ROLE == "admin",
            )
            cmd = read_command()
            if cmd in ("A", "ADMIN"):
                if db.CURRENT_USER_ROLE == "admin":
                    clear_screen(console)
                    _admin_room_menu(console)
                    status_message = "Data ruangan diperbarui."
                    status_expires_at = time.monotonic() + 3.0
                    continue
                status_message = "Akses ditolak: hanya admin."
                status_expires_at = time.monotonic() + 3.0
                continue
            if cmd == "L":
                clear_screen(console)
                _show_report(console)
                status_message = "Laporan ditampilkan."
                status_expires_at = time.monotonic() + 3.0
                continue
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
        user_label=db.CURRENT_USER_NAME or "User",
        status_message=status_message,
        auto_refresh=AUTO_REFRESH,
        is_admin=db.CURRENT_USER_ROLE == "admin",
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
                    user_label=db.CURRENT_USER_NAME or "User",
                    status_message=status_message,
                    auto_refresh=AUTO_REFRESH,
                    is_admin=db.CURRENT_USER_ROLE == "admin",
                )
            )

            cmd = read_command(timeout=REFRESH_INTERVAL_SECONDS)
            if not cmd:
                continue

            if cmd in ("A", "ADMIN"):
                if db.CURRENT_USER_ROLE == "admin":
                    live.stop()
                    clear_screen(console)
                    _admin_room_menu(console)
                    clear_screen(console)
                    live.start(refresh=True)
                    continue
                status_message = "Akses ditolak: hanya admin."
                status_expires_at = time.monotonic() + 3.0
                continue

            if cmd == "L":
                live.stop()
                clear_screen(console)
                _show_report(console)
                clear_screen(console)
                live.start(refresh=True)
                continue

            if cmd in ("B", "C"):
                live.stop()
                clear_screen(console)
                if cmd == "B":
                    status_message = _booking_form(console, rooms, selected_index)
                else:
                    status_message = _cancel_form(console, rooms, selected_index)
                status_expires_at = time.monotonic() + 6.0
                clear_screen(console)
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
