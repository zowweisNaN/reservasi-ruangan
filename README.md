# Kampus Room Reservation TUI

Aplikasi Terminal User Interface (TUI) berbasis **Python (`rich`)** untuk memantau status ketersediaan ruangan kampus secara real-time dan melihat jadwal booking mendatang.

> **Status Proyek (v0.2 — Data di MySQL)**
> Rilis ini menyimpan ruangan, pengguna, dan booking di **MySQL**. Data booking
> bertahan setelah aplikasi ditutup dan bisa dilihat lagi saat aplikasi dibuka.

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
- **Login NIM**:
  - Saat aplikasi dibuka, dimasukkan NIM terdaftar (contoh `2301001`) untuk menentukan peminjam.
  - NIM tidak ditemukan akan diminta ulang; `Q` keluar dari login.
- **Manajemen Ruangan (Admin)**:
  - Admin dapat menambah ruangan aktif (siap dipinjam) dan mengubah kondisi menjadi Aman/Maintenance.
  - Peng biasa tidak bisa mengakses menu manajemen ruangan.
- **Laporan Booking ([L])**:
  - Menampilkan tabel booking per ruangan (total, aktif, batal, dan durasi) memakai `JOIN` + `GROUP BY`.
  - Ruangan tanpa booking tetap muncul dengan nilai nol.

> Catatan: data booking disimpan di MySQL, jadi tetap ada setelah aplikasi ditutup.
> Pastikan MySQL berjalan dan `.env` sudah sesuai sebelum membuka aplikasi.

## Rencana Pengembangan Selanjutnya

1. **Redesign UI**
   - Merubah design template dengan design baru

## Struktur Proyek

```text
reservasi-ruangan/
├── main.py              # Entry point & navigasi TUI
├── ui_screens.py        # Satu file TUI: Bagian 1 Zyuun (tabel), Bagian 2 Zowwe (seleksi), Bagian 3 shared (layout)
├── db.py                # Lapisan data MySQL (query ruangan & booking)
├── models.py            # Penentuan warna status & formatter tanggal/waktu
├── config.py            # Konfigurasi koneksi MySQL dari environment variables
├── schema.sql           # Blueprint DDL MySQL (rooms, users, bookings) + seed data 10 baris
├── queries.sql          # 5 query laporan: JOIN, GROUP BY, dan agregasi
├── deletes.sql          # Contoh DELETE bookings/rooms dalam transaction + ROLLBACK
├── requirements.txt     # Dependencies Python (rich, mysql-connector-python, python-dotenv)
└── .env.example         # Template konfigurasi MySQL
```

## Cara Menjalankan

### Prasyarat
- **Python 3.8+** (`python --version` atau `python3 --version`)
- **MySQL Server** atau **MariaDB** (misalnya via XAMPP, Laragon, atau installer MySQL)

### Langkah Instalasi

1. **Clone repository** lalu masuk ke folder proyek:

   ```bash
   git clone https://github.com/zowweisNaN/reservasi-ruangan.git
   cd reservasi-ruangan
   ```

2. **(Disarankan) Buat & aktifkan virtual environment**:

   - Windows (PowerShell):
     ```powershell
     python -m venv .venv
     .venv\Scripts\Activate.ps1
     ```
   - macOS / Linux:
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Install dependency**:

   ```bash
   pip install -r requirements.txt
   ```

4. **Jalankan MySQL / MariaDB** (pastikan service aktif di port `3306` atau sesuai konfigurasi Anda).

5. **Buat file `.env`** dengan menyalin `.env.example`:

   - Windows (PowerShell / CMD):
     ```bash
     copy .env.example .env
     ```
   - macOS / Linux:
     ```bash
     cp .env.example .env
     ```

   Isi sesuai pengaturan MySQL lokal Anda:

   ```env
   DB_HOST=localhost
   DB_PORT=3306
   DB_USER=root
   DB_PASSWORD=
   DB_NAME=kampus_room_reservation
   ```

   Isi `DB_PASSWORD` dengan kata sandi MySQL Anda (biarkan kosong jika memakai default XAMPP/Laragon tanpa password).

6. **Jalankan Aplikasi**:

   ```bash
   python main.py
   ```

   Pertama kali dijalankan, aplikasi otomatis membuat database `kampus_room_reservation`,
   tabel `rooms`, `users`, dan `bookings`, lalu memuat data contoh (waktu relatif
   terhadap saat schema dijalankan).

   > **Catatan Troubleshooting:**
   > - `Dependency '...' belum terinstall`: jalankan ulang `pip install -r requirements.txt`.
   > - `Tidak bisa terhubung ke MySQL`: pastikan MySQL/MariaDB sudah *Start*, file `.env` ada, dan `DB_HOST`/`DB_PORT`/`DB_USER`/`DB_PASSWORD` sesuai.
   > - `Access denied for user`: periksa kembali `DB_USER` dan `DB_PASSWORD` di `.env`.
   > - Pada macOS/Linux, gunakan `python3` dan `pip3` jika perintah `python`/`pip` tidak tersedia.

Data booking bisa diperiksa langsung dengan client MySQL:

```sql
SELECT * FROM bookings ORDER BY start_datetime;
```

## Query SQL & DELETE

- `queries.sql` berisi 5 query laporan: detail booking dengan JOIN, jumlah booking per ruangan dengan GROUP BY/agregasi, total booking per pengguna, agregasi durasi booking, dan filter booking mendatang.
- `deletes.sql` berisi contoh operasi DELETE untuk `bookings` (berdasarkan id, seluruh booking sebuah ruangan, dan booking milik pengguna) serta DELETE `rooms`. Semua contoh dibungkus `START TRANSACTION ... ROLLBACK` agar aman; ganti `ROLLBACK` menjadi `COMMIT` bila memang ingin menghapus permanen.
- `schema.sql` memuat 10 baris data contoh: 10 ruangan, 10 pengguna, dan 10 booking.

### Kontrol di Dalam TUI

- `W` / `S` atau **Panah Atas / Bawah** (atau angka `1`–`4`): pilih ruangan
- `B`: form booking ruangan terpilih (dengan cek bentrok otomatis)
- `C`: batalkan booking milik sendiri pada ruangan terpilih
- `L`: laporan booking per ruangan (`JOIN` + `GROUP BY`)
- `R`: refresh tampilan
- `Q`: keluar dari aplikasi
