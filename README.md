# Kampus Room Reservation TUI

Aplikasi Terminal User Interface (TUI) berbasis **Python (`rich`)** untuk memantau status ketersediaan ruangan kampus secara real-time dan melihat jadwal booking mendatang.

> **Status Proyek (v0.1 — Fitur Awal Tanpa MySQL)**
> Rilis awal ini berjalan langsung menggunakan data lokal (belum memerlukan server MySQL) agar bisa langsung dijalankan dan dilanjutkan bersama rekan tim pada commit berikutnya.

## Fitur yang Sudah Tersedia

- **Daftar Ruangan & Status Warna (Live Status)**:
  - **Merah (`BOOKED UNTIL HH.MM DD/MM/YYYY`)**: Ruangan sedang dipakai pada waktu sekarang (`NOW()`).
  - **Hijau (`AVAILABLE`)**: Ruangan kosong saat ini (dilengkapi info jadwal terdekat `Next: ...` jika ada).
  - **Kuning (`MAINTENANCE`)**: Ruangan sedang nonaktif / perbaikan (`is_active = FALSE`).
- **Panel Jadwal Ruangan Terpilih**:
  - Menampilkan daftar _upcoming bookings_ (`Tanggal`, `Jam`, `Kegiatan`, `Peminjam`, `Status`) serta detail booking aktif/terdekat.
- **Form Pembuatan Booking (`[B]`)**:
  - Tabel jadwal ruangan ditampilkan di atas form, agar bisa memilih slot yang masih kosong.
  - Input satu baris dengan nilai default: tanggal `DD-MM-YYYY`, jam `HH:MM` (enter memakai default).
  - Separator tidak wajib: `20122026` / `201226` otomatis jadi `20-12-2026`, `1000` otomatis jadi `10:00`.
  - Data masuk ditampilkan langsung di kontener booking; setelah semua field terisi, muncul konfirmasi `y` (simpan), `n` (edit), `0` (batal).
  - Jika `n`, pilih bagian yang ingin diperbaiki dengan `W/S`/panah lalu Enter (angka `1`-`4` juga bisa); `0`/`Q` batal dan kembali ke halaman utama.
  - Validasi wajib, jam selesai > jam mulai, waktu mulai di masa depan, ruangan aktif, dan bentrok jadwal (`start < end_existing AND end > start_existing`).
  - Booking baru langsung muncul di panel jadwal dan memengaruhi status ruangan.
- **Batalkan Booking (`[C]`)**:
  - Memilih booking aktif/mendatang milik sendiri pada ruangan terpilih, lalu konfirmasi pembatalan.

> Catatan: booking baru dan pembatalan disimpan di memori selama sesi (belum ada MySQL), jadi hilang setelah aplikasi ditutup.

## Rencana Pengembangan Selanjutnya (Untuk Commit Rekan Tim)

1. **Integrasi Database MySQL**
   - Gunakan `schema.sql` dan `config.py` yang sudah disiapkan untuk menghubungkan `db.py` ke MySQL.
   - Pindahkan `create_booking()` dan `cancel_booking()` dari penyimpanan sesi (memori) ke tabel `bookings`.
2. **Redesign UI**
   - Merubah design template dengan design baru

## Struktur Proyek

```text
reservasi-ruangan/
├── main.py              # Entry point & navigasi TUI
├── ui_screens.py        # Satu file TUI: Bagian 1 Zyuun (tabel), Bagian 2 Zowwe (seleksi), Bagian 3 shared (layout)
├── db.py                # Penyedia data lokal & booking Tahap 4 (MySQL masih TODO)
├── models.py            # Penentuan warna status & formatter tanggal/waktu
├── config.py            # Template konfigurasi koneksi MySQL (.env)
├── schema.sql           # Blueprint DDL MySQL (rooms, users, bookings) + seed data
├── requirements.txt     # Dependencies Python (saat ini hanya rich)
└── .env.example         # Template konfigurasi MySQL
```

## Cara Menjalankan

1. **Install dependency (`rich`)**

   ```bash
   pip install -r requirements.txt
   ```

2. **Jalankan Aplikasi**
   ```bash
   python main.py
   ```

### Kontrol di Dalam TUI

- `W` / `S` atau **Panah Atas / Bawah** (atau angka `1`–`4`): pilih ruangan
- `B`: form booking ruangan terpilih (dengan cek bentrok otomatis)
- `C`: batalkan booking milik sendiri pada ruangan terpilih
- `R`: refresh tampilan
- `Q`: keluar dari aplikasi
