"""Tampilan TUI dalam satu file, dibagi per bagian.

  BAGIAN 1 - ZYUUN: tabel daftar ruangan dan status
  BAGIAN 2 - ZOWWE: seleksi ruangan dan jadwal ruangan terpilih
  BAGIAN 3 - SHARED: header, footer, layout, render, placeholder

Aturan: masing-masing hanya edit bagiannya; jangan menulis ulang bagian orang lain.
"""

from datetime import datetime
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
HEADER_HEIGHT = HEADER_LOGO_LINES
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


def _logo_art() -> str:
    """Buang spasi kiri/kanan tiap baris logo; isi gambar tidak diubah."""
    return "\n".join(line.lstrip().rstrip() for line in PRIMAKARA_LOGO_ASCII.splitlines())


BLOCK_FONT = {
    "A": (".###.", "#...#", "#####"),
    "B": ("####.", "#...#", "####."),
    "C": (".###.", "#....", ".###."),
    "D": ("####.", "#...#", "####."),
    "E": ("#####", "#....", "#####"),
    "F": ("#####", "#....", "####."),
    "G": (".###.", "#..##", ".###."),
    "H": ("#...#", "#####", "#...#"),
    "I": ("#####", "..#..", "#####"),
    "J": ("..###", "...##", ".###."),
    "K": ("#...#", "##..#", "#.#.#"),
    "L": ("#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#...#"),
    "N": ("#...#", "##..#", "#..##"),
    "O": (".###.", "#...#", ".###."),
    "P": ("####.", "#...#", "####."),
    "Q": (".###.", "#...#", ".##.#"),
    "R": ("####.", "#...#", "#.#.#"),
    "S": (".####", "#....", "####."),
    "T": ("#####", "..#..", "..#.."),
    "U": ("#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", ".#.#."),
    "W": ("#...#", "#.#.#", "#...#"),
    "X": ("#...#", ".#.#.", "..#.."),
    "Y": ("#...#", ".#.#.", "..#.."),
    "Z": ("#####", "...#", ".###."),
    " ": ("     ", "     ", "     "),
}


def _block_lines(text: str) -> List[str]:
    """Render teks sebagai huruf blok 5×3."""
    glyphs = [BLOCK_FONT.get(ch, BLOCK_FONT[" "]) for ch in text.upper()]
    lines = []
    for row in range(3):
        line = ""
        for idx, glyph in enumerate(glyphs):
            line += glyph[row].replace("#", "█")
            if idx < len(glyphs) - 1:
                line += " "
        lines.append(line)
    return lines


def _use_full_header() -> bool:
    console = Console()
    return console.width >= 99 and console.height >= HEADER_HEIGHT + 12


def build_header(
    user_label: str,
    auto_refresh: bool = True,
    full_logo: bool | None = None,
) -> Panel | Table:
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

    logo = _colored_logo(_logo_art())
    separator = Text(
        "\n".join("│" for _ in range(HEADER_LOGO_LINES)),
        style="cyan",
    )

    title_rows: List[tuple[str, str]] = []
    for word in ("APLIKASI", "PEMINJAMAN", "RUANGAN"):
        for line in _block_lines(word):
            title_rows.append((line, "bold cyan"))
    title_rows.append(("", ""))
    for word in ("PRIMAKARA", "UNIVERSITY"):
        for line in _block_lines(word):
            title_rows.append((line, "bold white"))
    meta_line = f"{user_label} | {now_str}" + (" [AUTO]" if auto_refresh else "")
    title_rows.append((meta_line, "dim"))

    pad_top = max(0, (HEADER_LOGO_LINES - len(title_rows)) // 2)
    pad_bottom = max(0, HEADER_LOGO_LINES - len(title_rows) - pad_top)

    title_block = Text(no_wrap=True, overflow="ellipsis")
    for _ in range(pad_top):
        title_block.append("\n")
    for idx, (text, style) in enumerate(title_rows):
        if idx:
            title_block.append("\n")
        if text:
            title_block.append(text, style=style)
    for _ in range(pad_bottom):
        title_block.append("\n")

    console = Console()
    separator_width = 2 if console.width < 104 else 3

    table = Table(show_header=False, box=None, expand=True, padding=0, pad_edge=False)
    table.add_column("logo", no_wrap=True)
    table.add_column("separator", width=separator_width, justify="center")
    table.add_column("title", ratio=1, justify="center")
    table.add_row(logo, separator, title_block)

    return table


def build_footer(status_message: str = "") -> Panel:
    controls = (
        "[W/S atau Panah] Pilih Ruangan   "
        "[R] Refresh   "
        "[B] Booking (TODO)   "
        "[C] Batalkan (TODO)   "
        "[Q] Keluar"
    )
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
) -> Layout:
    """Menyusun Layout Rich untuk dashboard TUI (dipakai oleh Live auto_refresh)."""
    selected_room = rooms[selected_index] if rooms and 0 <= selected_index < len(rooms) else None

    full_header = _use_full_header()
    header_size = HEADER_HEIGHT if full_header else COMPACT_HEADER_SIZE

    layout = Layout()
    layout.split_column(
        Layout(name="header", size=header_size),
        Layout(name="main", ratio=1),
        Layout(name="footer", size=4 if status_message else 3),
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
    layout["footer"].update(build_footer(status_message=status_message))
    return layout


def render_dashboard(
    console: Console,
    rooms: List[RoomStatusInfo],
    selected_index: int,
    upcoming_bookings: List[BookingInfo],
    user_label: str = "Nanda (Mahasiswa)",
    status_message: str = "",
    auto_refresh: bool = True,
) -> None:
    """Merender layar dashboard TUI ke terminal (mode non-Live)."""
    layout = build_dashboard_layout(
        rooms=rooms,
        selected_index=selected_index,
        upcoming_bookings=upcoming_bookings,
        user_label=user_label,
        status_message=status_message,
        auto_refresh=auto_refresh,
    )
    console.clear()
    console.print(layout)


def show_booking_form_placeholder() -> str:
    """Placeholder untuk Tahap 4: form pembuatan booking & validasi bentrok."""
    return "Fitur [B] Booking Ruangan belum diimplementasikan (Tahap 4 — tugas commit berikutnya)."


def show_cancel_booking_placeholder() -> str:
    """Placeholder untuk Tahap 4: pembatalan/pengubahan jadwal booking."""
    return "Fitur [C] Batalkan Booking Not existed yet."
