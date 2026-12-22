-- Kumpulan query laporan untuk Sistem Reservasi Ruangan Kampus.
-- Jalankan setelah schema.sql (USE kampus_room_reservation; atau pilih database saat menjalankan mysql).

-- 1. JOIN: detail booking beserta ruangan dan peminjam
SELECT b.id, r.code AS ruangan, r.name AS nama_ruangan,
       u.nim_or_id, u.name AS peminjam, b.title,
       b.start_datetime, b.end_datetime, b.status
FROM bookings b
JOIN rooms r ON r.id = b.room_id
JOIN users u ON u.id = b.user_id
ORDER BY b.start_datetime;

-- 2. GROUP BY + agregasi: jumlah booking per ruangan (termasuk ruangan tanpa booking)
SELECT r.code, r.name,
       COUNT(b.id) AS total_booking,
       COALESCE(SUM(CASE WHEN b.status = 'confirmed' THEN 1 ELSE 0 END), 0) AS aktif,
       COALESCE(SUM(CASE WHEN b.status = 'cancelled' THEN 1 ELSE 0 END), 0) AS batal
FROM rooms r
LEFT JOIN bookings b ON b.room_id = r.id
GROUP BY r.id, r.code, r.name
ORDER BY r.code;

-- 3. JOIN + GROUP BY: total booking per pengguna
SELECT u.nim_or_id, u.name,
       COUNT(b.id) AS total_booking,
       COALESCE(SUM(CASE WHEN b.status = 'confirmed' THEN 1 ELSE 0 END), 0) AS aktif
FROM users u
LEFT JOIN bookings b ON b.user_id = u.id
GROUP BY u.id, u.nim_or_id, u.name
ORDER BY total_booking DESC, u.name;

-- 4. JOIN + agregasi durasi: total jam booking terkonfirmasi per ruangan
SELECT r.code, r.name,
       COUNT(b.id) AS jumlah_booking,
       COALESCE(SUM(TIMESTAMPDIFF(MINUTE, b.start_datetime, b.end_datetime)), 0) / 60.0 AS total_jam
FROM rooms r
LEFT JOIN bookings b ON b.room_id = r.id AND b.status = 'confirmed'
GROUP BY r.id, r.code, r.name
ORDER BY total_jam DESC;

-- 5. JOIN + filter tanggal: booking terkonfirmasi yang masih mendatang
SELECT u.name AS peminjam, r.code AS ruangan, b.title, b.start_datetime, b.end_datetime
FROM bookings b
JOIN users u ON u.id = b.user_id
JOIN rooms r ON r.id = b.room_id
WHERE b.status = 'confirmed' AND b.start_datetime >= NOW()
ORDER BY b.start_datetime;