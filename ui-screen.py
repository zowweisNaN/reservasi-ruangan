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
# ZYUUN: Tabel daftar ruangan dan status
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