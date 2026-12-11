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

## Rencana Pengembangan Selanjutnya (Untuk Commit Rekan Tim)

1. **Integrasi Database MySQL**
   - Gunakan `schema.sql` dan `config.py` yang sudah disiapkan untuk menghubungkan `db.py` ke MySQL.
2. **Form Pembuatan Booking (`[B] Booking Ruangan`)**
   - Input tanggal, jam mulai, jam selesai, dan nama kegiatan (`create_booking()` di `db.py`).
3. **Validasi Bentrok Jadwal Otomatis**
   - Implementasi `check_booking_conflict()` di `db.py` menggunakan irisan waktu:
     `start_datetime < new_end AND end_datetime > new_start`.
4. **Ubah & Batalkan Booking (`[C] Batalkan Booking`)**
   - Implementasi `cancel_booking()` di `db.py` dan pemilihan user (Mahasiswa / Admin).
5. **Redesign UI**
   - Merubah design template dengan design baru

## Struktur Proyek

```text
reservasi-ruangan/
├── main.py              # Entry point & navigasi TUI
├── ui_screens.py        # Satu file TUI: Bagian 1 Zyuun (tabel), Bagian 2 Zowwe (seleksi), Bagian 3 shared (layout)
├── db.py                # Penyedia data lokal & stub integrasi MySQL / Tahap 4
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
- `R`: refresh tampilan
- `Q`: keluar dari aplikasi
