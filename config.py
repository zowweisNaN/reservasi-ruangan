"""Konfigurasi koneksi database MySQL untuk Sistem Reservasi Ruangan Kampus."""

from dataclasses import dataclass
import os
from pathlib import Path
from typing import Optional

ENV_PATH = Path(__file__).with_name(".env")

try:
    from dotenv import load_dotenv

    load_dotenv(dotenv_path=ENV_PATH)
except ImportError:
    pass


def _parse_port(value: Optional[str]) -> int:
    text = (value or "").strip()
    if not text:
        return 3306
    try:
        port = int(text)
    except ValueError as exc:
        raise ValueError(f"DB_PORT harus berupa angka, bukan '{text}'.") from exc
    if not 1 <= port <= 65535:
        raise ValueError(f"DB_PORT harus antara 1-65535, bukan {port}.")
    return port


@dataclass(frozen=True)
class DBConfig:
    host: str = "localhost"
    port: int = 3306
    user: str = "root"
    password: str = ""
    database: str = "kampus_room_reservation"


def get_db_config() -> DBConfig:
    """Mengembalikan konfigurasi database dari environment variables."""
    return DBConfig(
        host=os.getenv("DB_HOST", "localhost").strip() or "localhost",
        port=_parse_port(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root").strip() or "root",
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "kampus_room_reservation").strip()
        or "kampus_room_reservation",
    )
