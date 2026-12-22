-- Contoh operasi DELETE untuk tabel bookings dan rooms.
-- Aman: setiap contoh dibungkus START TRANSACTION ... ROLLBACK, sehingga data
-- tidak berubah hanya dengan menjalankan file ini. Untuk menghapus permanen,
-- ganti ROLLBACK menjadi COMMIT (hanya sesuai jalur/izin yang berlaku).

-- 1) Hapus satu booking berdasarkan id (ganti id sesuai data yang diinginkan)
START TRANSACTION;

SELECT id, title, status FROM bookings WHERE id = 1;

DELETE FROM bookings WHERE id = 1;

SELECT COUNT(*) AS jumlah_sisa FROM bookings WHERE id = 1;

ROLLBACK;

-- 2) Hapus semua booking milik ruangan, lalu hapus ruangan itu
--    (FK bookings.room_id ON DELETE CASCADE; dibuat eksplisit agar jelas)
START TRANSACTION;

SELECT id, code FROM rooms WHERE code = 'LAB-02';

SELECT COUNT(*) AS booking_terkait
FROM bookings
WHERE room_id = (SELECT id FROM rooms WHERE code = 'LAB-02');

DELETE FROM bookings WHERE room_id = (SELECT id FROM rooms WHERE code = 'LAB-02');
DELETE FROM rooms WHERE code = 'LAB-02';

SELECT COUNT(*) AS ruangan_sisa FROM rooms WHERE code = 'LAB-02';

ROLLBACK;

-- 3) Hapus booking milik pengguna tertentu
START TRANSACTION;

SELECT id, nim_or_id, name FROM users WHERE nim_or_id = '2301009';

DELETE FROM bookings
WHERE user_id = (SELECT id FROM users WHERE nim_or_id = '2301009');

SELECT COUNT(*) AS sisa_booking_user
FROM bookings
WHERE user_id = (SELECT id FROM users WHERE nim_or_id = '2301009');

ROLLBACK;