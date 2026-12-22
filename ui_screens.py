"""Tampilan TUI dalam satu file, dibagi per bagian.

  BAGIAN 1 - ZYUUN: tabel daftar ruangan dan status
  BAGIAN 2 - ZOWWE: seleksi ruangan dan jadwal ruangan terpilih
  BAGIAN 3 - SHARED: header, footer, layout, render

Aturan: masing-masing hanya edit bagiannya; jangan menulis ulang bagian orang lain.
"""

from dataclasses import dataclass
from datetime import datetime
import sys
from typing import List, Optional

from rich.console import Console, Group
from rich.layout import Layout
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from models import (
    BookingInfo,
    RoomStatus,
    RoomStatusInfo,
    format_date,
    format_time_range,
)


# =============================================================================
# BAGIAN 1 - ZYUUN: Tabel daftar ruangan dan status
# =============================================================================

def status_badge(room: RoomStatusInfo) -> Text:
    """Membuat badge status ruangan (merah/hijau/kuning)."""
    badge = Text()
    if room.status == RoomStatus.BOOKED:
        badge.append(f"[MERAH] {room.status_label}", style="bold red")
    elif room.status == RoomStatus.AVAILABLE:
        badge.append(f"[HIJAU] {room.status_label}", style="bold green")
    else:
        badge.append(f"[KUNING] {room.status_label}", style="bold yellow")

    if room.next_info:
        badge.append(f"\n  ({room.next_info})", style="dim")
    return badge


def build_rooms_table(rooms: List[RoomStatusInfo], selected_index: int) -> Table:
    """Membuat tabel daftar ruangan beserta marker seleksi."""
    table = Table(show_header=False, box=None, expand=True, pad_edge=False)
    table.add_column("Marker", width=3, no_wrap=True)
    table.add_column("Ruangan")

    for idx, room in enumerate(rooms):
        is_selected = idx == selected_index
        marker = Text(">" if is_selected else " ", style="bold cyan")
        info = Text()
        name_style = "bold white on grey19" if is_selected else "bold white"
        info.append(f"{idx + 1}. {room.name}", style=name_style)
        info.append(f" ({room.code})\n", style="dim")
        info.append_text(status_badge(room))
        table.add_row(marker, info)
        if idx < len(rooms) - 1:
            table.add_row("", Text(""))

    return table


def build_rooms_panel(rooms: List[RoomStatusInfo], selected_index: int) -> Panel:
    """Membuat panel [1] daftar ruangan dan status."""
    if not rooms:
        return Panel(
            Text("Belum ada data ruangan di database.", style="yellow"),
            title="[1] Daftar Ruangan & Status",
            border_style="blue",
        )

    return Panel(
        build_rooms_table(rooms, selected_index),
        title="[1] Daftar Ruangan & Status",
        border_style="blue",
    )


# =============================================================================
# BAGIAN 2 - ZOWWE: Seleksi ruangan dan jadwal ruangan terpilih
# =============================================================================

def build_schedule_table(upcoming_bookings: List[BookingInfo]) -> Table:
    """Membuat tabel jadwal booking untuk ruangan terpilih."""
    table = Table(expand=True, show_lines=False, header_style="bold cyan")
    table.add_column("Tanggal", no_wrap=True)
    table.add_column("Jam", no_wrap=True)
    table.add_column("Kegiatan")
    table.add_column("Peminjam")
    table.add_column("Status", no_wrap=True)

    if upcoming_bookings:
        for booking in upcoming_bookings:
            status_style = "green" if booking.status == "confirmed" else "yellow"
            table.add_row(
                format_date(booking.start_datetime),
                format_time_range(booking.start_datetime, booking.end_datetime),
                booking.title,
                booking.user_name,
                Text(booking.status.capitalize(), style=status_style),
            )
    else:
        table.add_row("-", "-", "Belum ada jadwal mendatang", "-", "-")

    return table


def build_selection_detail(
    room: RoomStatusInfo,
    upcoming_bookings: List[BookingInfo],
) -> Text:
    """Membuat teks detail booking aktif/terdekat untuk ruangan terpilih."""
    detail = Text()
    highlight = room.active_booking or room.next_booking
    detail.append("\nDetail Booking Aktif / Terdekat:\n", style="bold white")
    if highlight is not None:
        detail.append(f"- Kegiatan : {highlight.title}\n")
        detail.append(f"- Peminjam : {highlight.user_name}\n")
        detail.append(
            f"- Waktu    : {format_date(highlight.start_datetime)} "
            f"{format_time_range(highlight.start_datetime, highlight.end_datetime)}\n"
        )
        detail.append(f"- Status   : {highlight.status.capitalize()}")
    else:
        detail.append("- Tidak ada booking aktif maupun terjadwal.", style="dim")
    return detail


def build_schedule_panel(
    room: Optional[RoomStatusInfo],
    upcoming_bookings: List[BookingInfo],
) -> Panel:
    """Membuat panel [2] jadwal ruangan terpilih."""
    if room is None:
        return Panel(
            Text("Pilih ruangan untuk melihat jadwal.", style="dim"),
            title="[2] Jadwal Ruangan Terpilih",
            border_style="blue",
        )

    header_info = Text()
    header_info.append(f"Ruangan: {room.name} ", style="bold white")
    header_info.append(f"({room.building} | Kapasitas: {room.capacity})\n", style="dim")
    header_info.append("Status Saat Ini: ", style="white")
    header_info.append(room.status_label, style=f"bold {room.color}")

    body = Group(
        header_info,
        Text(""),
        build_schedule_table(upcoming_bookings),
        build_selection_detail(room, upcoming_bookings),
    )
    return Panel(body, title="[2] Jadwal Ruangan Terpilih", border_style="blue")


PRIMAKARA_LOGO_ASCII = """\
                    @@@@@@
                   @@@@@@@@@
                 @@@@@@@@@@@
                @@@@@@  @@@@@
              @@@@@
############ @@@@@@@ #################
 #########  @@@@@@  ###################
           @@@@@               #######
         @@@@@@        @@@@@ ########
        @@@@@          @@@@@ #####
       @@@@@        ## @@@@@  #
     @@@@@@     ###### @@@@@
    @@@@@   ########## @@@@@
   @@@@@  #########    @@@@@
  @@@@@ #######        @@@@@
   @@@@ #####           @@@@
      ##                 @@@
"""

HEADER_LOGO_LINES = len(PRIMAKARA_LOGO_ASCII.splitlines())
HEADER_HEIGHT = HEADER_LOGO_LINES + 2
COMPACT_HEADER_SIZE = 3


def _colored_logo(text: str) -> Text:
    """Render ASCII logo dengan warna: @ = 149FA9, # = 1C2A58."""
    logo = Text()
    lines = text.splitlines()
    for idx, line in enumerate(lines):
        if idx:
            logo.append("\n")
        for char in line:
            if char == "@":
                logo.append(char, style="#149FA9")
            elif char == "#":
                logo.append(char, style="#1C2A58")
            else:
                logo.append(char)
    return logo


def _use_full_header() -> bool:
    console = Console()
    return console.width >= 120 and console.height >= HEADER_HEIGHT + 8


def build_header(
    user_label: str,
    auto_refresh: bool = True,
    full_logo: Optional[bool] = None,
) -> Panel:
    now_str = datetime.now().strftime("%H:%M:%S")
    if full_logo is None:
        full_logo = _use_full_header()

    if not full_logo:
        title = Text(no_wrap=True, overflow="ellipsis")
        title.append("APLIKASI PEMINJAMAN RUANGAN", style="bold cyan")
        title.append(f" | {user_label}", style="white")
        title.append(f" | {now_str}", style="dim")
        if auto_refresh:
            title.append(" [AUTO]", style="bold green")
        return Panel(title, border_style="cyan", padding=(0, 1))

    logo = _colored_logo(PRIMAKARA_LOGO_ASCII)
    console = Console()
    separator_width = 3
    separator = Text(
        "\n".join("│" for _ in range(HEADER_LOGO_LINES)),
        style="cyan",
    )
    last_line = f"{user_label} | {now_str}"
    if auto_refresh:
        last_line += " [AUTO]"
    title_lines = [
        ("APLIKASI PEMINJAMAN RUANGAN", "bold cyan"),
        ("PRIMAKARA UNIVERSITY", "bold white"),
        (last_line, "dim"),
    ]

    pad_top = max(0, (HEADER_LOGO_LINES - len(title_lines)) // 2)
    pad_bottom = max(0, HEADER_LOGO_LINES - len(title_lines) - pad_top)

    # Blok judul di-center di kolom sisanya, tapi barisnya tetap justify left.
    logo_width = max(len(line) for line in PRIMAKARA_LOGO_ASCII.splitlines())
    title_width = max(0, console.width - 2 - logo_width - separator_width)
    leading = max(0, (title_width - max(len(text) for text, _ in title_lines)) // 2)

    title_block = Text(no_wrap=True, overflow="ellipsis")
    for _ in range(pad_top):
        title_block.append("\n")
    for idx, (text, style) in enumerate(title_lines):
        if idx:
            title_block.append("\n")
        if text:
            title_block.append(" " * leading)
            title_block.append(text, style=style)
    for _ in range(pad_bottom):
        title_block.append("\n")

    table = Table(show_header=False, box=None, expand=True, padding=0, pad_edge=False)
    table.add_column("logo", no_wrap=True)
    table.add_column("separator", width=separator_width, justify="center")
    table.add_column("title", ratio=1, justify="left")
    table.add_row(logo, separator, title_block)

    return Panel(table, border_style="cyan", padding=(0, 1))


@dataclass
class BookingDraft:
    """Data booking yang sedang diisi dan ditampilkan langsung di form."""

    title: str = ""
    date: str = ""
    start: str = ""
    end: str = ""

    def is_complete(self) -> bool:
        return bool(self.title and self.date and self.start and self.end)


FIX_OPTIONS = (
    ("title", "1. Nama kegiatan"),
    ("date", "2. Tanggal"),
    ("start", "3. Jam mulai"),
    ("end", "4. Jam selesai"),
    (None, "0. Batal / kembali ke halaman utama"),
)
FIX_OPTION_KEYS = tuple(key for key, _ in FIX_OPTIONS)


def build_booking_form_panel(
    room: RoomStatusInfo,
    draft: BookingDraft,
    error: str = "",
) -> Panel:
    """Membuat panel form booking dengan pratinjau data secara langsung."""
    content = Text()
    content.append(f"Ruangan : {room.name} ({room.code})\n", style="bold white")
    content.append(f"Lokasi  : {room.building} | Kapasitas: {room.capacity}\n", style="dim")
    content.append(f"Status  : {room.status_label}\n\n")
    content.append("Data Booking\n", style="bold cyan")
    content.append(f"  Nama kegiatan : {draft.title or '-'}\n", style="white")
    content.append(f"  Tanggal       : {draft.date or '-'}\n", style="white")
    content.append(f"  Jam mulai     : {draft.start or '-'}\n", style="white")
    content.append(f"  Jam selesai   : {draft.end or '-'}\n\n")

    if error:
        content.append(f"{error}\n", style="red")
    if draft.is_complete():
        content.append(
            "Semua data diisi. Konfirmasi: y = simpan, n = edit, 0 = batal\n",
            style="green",
        )
    else:
        content.append("Lengkapi semua field untuk melanjutkan.\n", style="dim")
    return Panel(content, title="[B] Booking Ruangan", border_style="cyan")


def build_booking_screen(
    room: RoomStatusInfo,
    upcoming_bookings: List[BookingInfo],
    draft: BookingDraft,
    error: str = "",
) -> Group:
    """Menyusun layar booking: tabel jadwal ruangan di atas form."""
    header = Text()
    header.append(f"Jadwal Ruangan: {room.name} ({room.code})", style="bold cyan")
    header.append(f"  |  {room.building}  |  Kapasitas: {room.capacity}  |  Status: ", style="dim")
    header.append(room.status_label, style=f"bold {room.color}")

    schedule_panel = Panel(
        Group(header, Text(""), build_schedule_table(upcoming_bookings)),
        title="Jadwal Ruangan",
        border_style="blue",
    )
    return Group(schedule_panel, build_booking_form_panel(room, draft, error))


def build_booking_fix_panel(
    draft: BookingDraft,
    selected: int = 0,
    error: str = "",
) -> Panel:
    """Membuat panel pilihan data yang bisa di-navigasi seperti tabel."""
    body = []
    if error:
        body.append(Text(f"{error}\n", style="red"))
    body.append(Text("Pilih bagian data yang ingin diperbaiki:\n", style="bold cyan"))
    body.append(Text(""))

    table = Table(show_header=False, box=None, expand=True, padding=(0, 1))
    table.add_column("Marker", width=3, no_wrap=True)
    table.add_column("Pilihan", no_wrap=True)
    table.add_column("Value")

    for idx, (key, label) in enumerate(FIX_OPTIONS):
        is_selected = idx == selected
        marker = Text(">" if is_selected else " ", style="bold cyan")
        value_text = "" if key is None else (getattr(draft, key) or "-")
        label_style = "bold white on grey19" if is_selected else "bold white"
        value_style = "white on grey19" if is_selected else "white"
        table.add_row(
            marker,
            Text(label, style=label_style),
            Text(value_text, style=value_style),
        )

    body.append(table)
    body.append(Text(""))
    body.append(Text("W/S atau Panah: pilih   Enter: konfirmasi   (0/Q: batal)\n", style="dim"))
    return Panel(Group(*body), title="Perbaiki Data", border_style="yellow")


def build_cancel_form_panel(
    room: RoomStatusInfo,
    bookings: List[BookingInfo],
) -> Panel:
    """Membuat panel form pemilihan booking untuk dibatalkan."""
    content = Text()
    content.append(f"Ruangan: {room.name} ({room.code})\n\n", style="bold white")
    content.append("Booking aktif/mendatang:\n", style="bold cyan")
    for idx, booking in enumerate(bookings, start=1):
        content.append(f"{idx}. {booking.title}\n", style="white")
        content.append(
            f"   {format_date(booking.start_datetime)} "
            f"{format_time_range(booking.start_datetime, booking.end_datetime)}"
            f" — {booking.user_name} ({booking.status.capitalize()})\n",
            style="dim",
        )
    return Panel(content, title="[C] Batalkan Booking", border_style="cyan")


def build_footer(status_message: str = "", is_admin: bool = False) -> Panel:
    controls = (
        "[W/S atau Panah] Pilih Ruangan   "
        "[R] Refresh   "
        "[B] Booking   "
        "[C] Batalkan   "
        "[L] Laporan   "
    )
    if is_admin:
        controls += "[A] Manajemen Ruangan   "
    controls += "[Q] Keluar"
    content = Text()
    content.append(controls, style="bold white")
    if status_message:
        content.append(f"\nInfo: {status_message}", style="yellow")
    return Panel(content, border_style="cyan", padding=(0, 1))


def build_dashboard_layout(
    rooms: List[RoomStatusInfo],
    selected_index: int,
    upcoming_bookings: List[BookingInfo],
    user_label: str = "Nanda (Mahasiswa)",
    status_message: str = "",
    auto_refresh: bool = True,
    is_admin: bool = False,
) -> Layout:
    """Menyusun Layout Rich untuk dashboard TUI (dipakai oleh Live auto_refresh)."""
    selected_room = rooms[selected_index] if rooms and 0 <= selected_index < len(rooms) else None

    full_header = _use_full_header()
    header_size = HEADER_HEIGHT if full_header else COMPACT_HEADER_SIZE

    layout = Layout()
    layout.split_column(
        Layout(name="header", size=header_size),
        Layout(name="main", ratio=1),
        Layout(name="footer", size=5 if status_message else 3),
    )
    layout["main"].split_row(
        Layout(name="left", ratio=2),
        Layout(name="right", ratio=3),
    )

    layout["header"].update(
        build_header(
            user_label=user_label,
            auto_refresh=auto_refresh,
            full_logo=full_header,
        )
    )
    layout["left"].update(build_rooms_panel(rooms=rooms, selected_index=selected_index))
    layout["right"].update(
        build_schedule_panel(room=selected_room, upcoming_bookings=upcoming_bookings)
    )
    layout["footer"].update(build_footer(status_message=status_message, is_admin=is_admin))
    return layout


def clear_screen(console: Console) -> None:
    """Bersihkan layar terminal, termasuk scrollback bila terminal mendukung."""
    console.clear()
    if sys.stdout.isatty():
        sys.stdout.write("\x1b[2J\x1b[H\x1b[3J")
        sys.stdout.flush()


def render_dashboard(
    console: Console,
    rooms: List[RoomStatusInfo],
    selected_index: int,
    upcoming_bookings: List[BookingInfo],
    user_label: str = "Nanda (Mahasiswa)",
    status_message: str = "",
    auto_refresh: bool = True,
    is_admin: bool = False,
) -> None:
    """Merender layar dashboard TUI ke terminal (mode non-Live)."""
    layout = build_dashboard_layout(
        rooms=rooms,
        selected_index=selected_index,
        upcoming_bookings=upcoming_bookings,
        user_label=user_label,
        status_message=status_message,
        auto_refresh=auto_refresh,
        is_admin=is_admin,
    )
    clear_screen(console)
    console.print(layout)
