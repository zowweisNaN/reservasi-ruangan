-- Skema Database Sistem Reservasi Ruangan Kampus
-- Jalankan file ini di MySQL untuk membuat database, tabel, dan seed data awal.

CREATE DATABASE IF NOT EXISTS kampus_room_reservation
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE kampus_room_reservation;

CREATE TABLE IF NOT EXISTS rooms (
    id INT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(20) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    building VARCHAR(100) NOT NULL,
    capacity INT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nim_or_id VARCHAR(30) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    role ENUM('user', 'admin') NOT NULL DEFAULT 'user'
);

CREATE TABLE IF NOT EXISTS bookings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    room_id INT NOT NULL,
    user_id INT NOT NULL,
    title VARCHAR(150) NOT NULL,
    start_datetime DATETIME NOT NULL,
    end_datetime DATETIME NOT NULL,
    status ENUM('confirmed', 'cancelled', 'completed') NOT NULL DEFAULT 'confirmed',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_bookings_room FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE,
    CONSTRAINT fk_bookings_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_bookings_room_status_time (room_id, status, start_datetime, end_datetime)
);

-- Seed Data Ruangan
INSERT IGNORE INTO rooms (code, name, building, capacity, is_active) VALUES
('AUD-01', 'Auditorium', 'Gedung A', 150, TRUE),
('HIMA-01', 'Ruangan HIMA', 'Gedung B', 40, TRUE),
('LAB-01', 'Lab Komputer 1', 'Gedung C', 35, TRUE),
('R-304', 'Ruang 304', 'Gedung Primakara', 30, TRUE),
('RPT-01', 'Ruang Rapat', 'Gedung Rektorat', 20, FALSE),
('LAB-02', 'Lab Komputer 2', 'Gedung C', 40, TRUE),
('LAB-03', 'Lab Komputer 3', 'Gedung C', 30, TRUE),
('R-305', 'Ruang 305', 'Gedung Primakara', 25, TRUE),
('RPT-02', 'Ruang Rapat 2', 'Gedung Rektorat', 12, FALSE),
('AUD-02', 'Auditorium 2', 'Gedung A', 100, TRUE);

-- Seed Data Pengguna
INSERT IGNORE INTO users (nim_or_id, name, role) VALUES
('2301001', 'Nanda (Mahasiswa)', 'user'),
('2301003', 'Budi (Mahasiswa)', 'user'),
('2301004', 'Siti (Mahasiswa)', 'user'),
('2301005', 'Andi (Mahasiswa)', 'user'),
('2301006', 'Rina (Mahasiswa)', 'user'),
('2301007', 'Dodi (Mahasiswa)', 'user'),
('2301008', 'Euis (Mahasiswa)', 'user'),
('2301009', 'Fajar (Mahasiswa)', 'user'),
('ADM-01', 'Admin Sarpras', 'admin'),
('ADM-02', 'Admin Sarpras 2', 'admin');

-- Seed Data Booking (menggunakan waktu relatif terhadap NOW() agar langsung terlihat statusnya)
INSERT INTO bookings (room_id, user_id, title, start_datetime, end_datetime, status)
SELECT r.id, u.id, 'Rapat Besar UKM',
       DATE_SUB(NOW(), INTERVAL 1 HOUR),
       DATE_ADD(NOW(), INTERVAL 3 HOUR),
       'confirmed'
FROM rooms r, users u
WHERE r.code = 'AUD-01' AND u.nim_or_id = '2301001'
  AND NOT EXISTS (
      SELECT 1 FROM bookings b WHERE b.room_id = r.id AND b.title = 'Rapat Besar UKM'
  );

INSERT INTO bookings (room_id, user_id, title, start_datetime, end_datetime, status)
SELECT r.id, u.id, 'Seminar Nasional',
       DATE_ADD(NOW(), INTERVAL 1 DAY),
       DATE_ADD(DATE_ADD(NOW(), INTERVAL 1 DAY), INTERVAL 3 HOUR),
       'confirmed'
FROM rooms r, users u
WHERE r.code = 'AUD-01' AND u.nim_or_id = '2301001'
  AND NOT EXISTS (
      SELECT 1 FROM bookings b WHERE b.room_id = r.id AND b.title = 'Seminar Nasional'
  );

INSERT INTO bookings (room_id, user_id, title, start_datetime, end_datetime, status)
SELECT r.id, u.id, 'Workshop Desain UI/UX',
       DATE_ADD(NOW(), INTERVAL 2 DAY),
       DATE_ADD(DATE_ADD(NOW(), INTERVAL 2 DAY), INTERVAL 3 HOUR),
       'confirmed'
FROM rooms r, users u
WHERE r.code = 'AUD-01' AND u.nim_or_id = '2301001'
  AND NOT EXISTS (
      SELECT 1 FROM bookings b WHERE b.room_id = r.id AND b.title = 'Workshop Desain UI/UX'
  );

INSERT INTO bookings (room_id, user_id, title, start_datetime, end_datetime, status)
SELECT r.id, u.id, 'Rapat Pengurus HIMA',
       DATE_ADD(NOW(), INTERVAL 5 HOUR),
       DATE_ADD(NOW(), INTERVAL 7 HOUR),
       'confirmed'
FROM rooms r, users u
WHERE r.code = 'HIMA-01' AND u.nim_or_id = '2301001'
  AND NOT EXISTS (
      SELECT 1 FROM bookings b WHERE b.room_id = r.id AND b.title = 'Rapat Pengurus HIMA'
  );

INSERT INTO bookings (room_id, user_id, title, start_datetime, end_datetime, status)
SELECT r.id, u.id, 'Rapat Kerja Departemen',
       DATE_ADD(NOW(), INTERVAL 4 HOUR),
       DATE_ADD(NOW(), INTERVAL 6 HOUR),
       'confirmed'
FROM rooms r, users u
WHERE r.code = 'AUD-02' AND u.nim_or_id = '2301003'
  AND NOT EXISTS (
      SELECT 1 FROM bookings b WHERE b.room_id = r.id AND b.title = 'Rapat Kerja Departemen'
  );

INSERT INTO bookings (room_id, user_id, title, start_datetime, end_datetime, status)
SELECT r.id, u.id, 'Presentasi Proposal',
       DATE_ADD(DATE_ADD(NOW(), INTERVAL 1 DAY), INTERVAL 2 HOUR),
       DATE_ADD(DATE_ADD(NOW(), INTERVAL 1 DAY), INTERVAL 4 HOUR),
       'confirmed'
FROM rooms r, users u
WHERE r.code = 'LAB-01' AND u.nim_or_id = '2301004'
  AND NOT EXISTS (
      SELECT 1 FROM bookings b WHERE b.room_id = r.id AND b.title = 'Presentasi Proposal'
  );

INSERT INTO bookings (room_id, user_id, title, start_datetime, end_datetime, status)
SELECT r.id, u.id, 'Penyuluhan Kampus',
       DATE_ADD(NOW(), INTERVAL 8 HOUR),
       DATE_ADD(NOW(), INTERVAL 10 HOUR),
       'confirmed'
FROM rooms r, users u
WHERE r.code = 'HIMA-01' AND u.nim_or_id = '2301005'
  AND NOT EXISTS (
      SELECT 1 FROM bookings b WHERE b.room_id = r.id AND b.title = 'Penyuluhan Kampus'
  );

INSERT INTO bookings (room_id, user_id, title, start_datetime, end_datetime, status)
SELECT r.id, u.id, 'Latihan Lab',
       DATE_ADD(NOW(), INTERVAL 3 DAY),
       DATE_ADD(DATE_ADD(NOW(), INTERVAL 3 DAY), INTERVAL 2 HOUR),
       'confirmed'
FROM rooms r, users u
WHERE r.code = 'LAB-02' AND u.nim_or_id = '2301006'
  AND NOT EXISTS (
      SELECT 1 FROM bookings b WHERE b.room_id = r.id AND b.title = 'Latihan Lab'
  );

INSERT INTO bookings (room_id, user_id, title, start_datetime, end_datetime, status)
SELECT r.id, u.id, 'Rapat Departemen',
       DATE_ADD(DATE_ADD(NOW(), INTERVAL 1 DAY), INTERVAL 5 HOUR),
       DATE_ADD(DATE_ADD(NOW(), INTERVAL 1 DAY), INTERVAL 7 HOUR),
       'confirmed'
FROM rooms r, users u
WHERE r.code = 'R-304' AND u.nim_or_id = '2301007'
  AND NOT EXISTS (
      SELECT 1 FROM bookings b WHERE b.room_id = r.id AND b.title = 'Rapat Departemen'
  );

INSERT INTO bookings (room_id, user_id, title, start_datetime, end_datetime, status)
SELECT r.id, u.id, 'Seminar Alumni',
       DATE_ADD(DATE_ADD(NOW(), INTERVAL 2 DAY), INTERVAL 4 HOUR),
       DATE_ADD(DATE_ADD(NOW(), INTERVAL 2 DAY), INTERVAL 7 HOUR),
       'confirmed'
FROM rooms r, users u
WHERE r.code = 'AUD-02' AND u.nim_or_id = '2301008'
  AND NOT EXISTS (
      SELECT 1 FROM bookings b WHERE b.room_id = r.id AND b.title = 'Seminar Alumni'
  );
