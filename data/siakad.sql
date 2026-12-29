-- ==========================================================
-- Mini SIAKAD TIF RP 25F
-- Skema Database MySQL / MariaDB (Laragon / phpMyAdmin)
-- Diselaraskan dengan config/database.py, admin.py, dan mahasiswa.py
-- ==========================================================

CREATE DATABASE IF NOT EXISTS `siakad`
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE `siakad`;

-- ==========================================================
-- 1. TABEL USERS (Induk akun Admin, Dosen, Mahasiswa)
-- ==========================================================
CREATE TABLE IF NOT EXISTS `users` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `username` VARCHAR(50) NOT NULL UNIQUE,
    `password` VARCHAR(255) NOT NULL,
    `nama` VARCHAR(100) NOT NULL,
    `role` ENUM('admin', 'dosen', 'mahasiswa') NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ==========================================================
-- 2. TABEL MAHASISWA
-- ==========================================================
CREATE TABLE IF NOT EXISTS `mahasiswa` (
    `nim` VARCHAR(20) PRIMARY KEY,
    `user_id` INT UNIQUE,
    `prodi` VARCHAR(100) NOT NULL,
    `angkatan` INT NOT NULL,
    CONSTRAINT `fk_mahasiswa_user`
        FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ==========================================================
-- 3. TABEL DOSEN
-- ==========================================================
CREATE TABLE IF NOT EXISTS `dosen` (
    `nidn` VARCHAR(20) PRIMARY KEY,
    `user_id` INT UNIQUE,
    `prodi` VARCHAR(100) NOT NULL,
    CONSTRAINT `fk_dosen_user`
        FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ==========================================================
-- 4. TABEL MATA KULIAH
-- ==========================================================
CREATE TABLE IF NOT EXISTS `mata_kuliah` (
    `kode_mk` VARCHAR(20) PRIMARY KEY,
    `nama_mk` VARCHAR(100) NOT NULL,
    `sks` INT NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ==========================================================
-- 5. TABEL KELAS PERKULIAHAN
-- ==========================================================
CREATE TABLE IF NOT EXISTS `kelas` (
    `id_kelas` INT AUTO_INCREMENT PRIMARY KEY,
    `kode_mk` VARCHAR(20) NOT NULL,
    `nidn_dosen` VARCHAR(20) NOT NULL,
    `kapasitas` INT NOT NULL,
    `hari` VARCHAR(20) NOT NULL,
    `jam` VARCHAR(20) NOT NULL,
    `ruangan` VARCHAR(50) NOT NULL,
    CONSTRAINT `fk_kelas_mk`
        FOREIGN KEY (`kode_mk`) REFERENCES `mata_kuliah` (`kode_mk`)
        ON DELETE CASCADE,
    CONSTRAINT `fk_kelas_dosen`
        FOREIGN KEY (`nidn_dosen`) REFERENCES `dosen` (`nidn`)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ==========================================================
-- 6. TABEL KRS (Kartu Rencana Studi)
-- ==========================================================
CREATE TABLE IF NOT EXISTS `krs` (
    `id_krs` INT AUTO_INCREMENT PRIMARY KEY,
    `nim` VARCHAR(20) NOT NULL,
    `id_kelas` INT NOT NULL,
    UNIQUE KEY `uq_krs_nim_kelas` (`nim`, `id_kelas`),
    CONSTRAINT `fk_krs_mahasiswa`
        FOREIGN KEY (`nim`) REFERENCES `mahasiswa` (`nim`)
        ON DELETE CASCADE,
    CONSTRAINT `fk_krs_kelas`
        FOREIGN KEY (`id_kelas`) REFERENCES `kelas` (`id_kelas`)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ==========================================================
-- 7. TABEL NILAI
-- Rumus: NA = (0.1 * kehadiran) + (0.2 * tugas) + (0.3 * uts) + (0.4 * uas)
-- ==========================================================
CREATE TABLE IF NOT EXISTS `nilai` (
    `id_nilai` INT AUTO_INCREMENT PRIMARY KEY,
    `id_krs` INT NOT NULL UNIQUE,
    `kehadiran` FLOAT DEFAULT 0,
    `tugas` FLOAT DEFAULT 0,
    `uts` FLOAT DEFAULT 0,
    `uas` FLOAT DEFAULT 0,
    `nilai_akhir` FLOAT DEFAULT 0,
    `nilai_huruf` VARCHAR(2) DEFAULT 'E',
    CONSTRAINT `fk_nilai_krs`
        FOREIGN KEY (`id_krs`) REFERENCES `krs` (`id_krs`)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ==========================================================
-- DATA AWAL (SEED DATA) - AMAN DIJALANKAN ULANG (IDEMPOTENT)
-- ==========================================================

-- Akun default sesuai config/database.py + contoh akun tambahan
INSERT IGNORE INTO `users` (`username`, `password`, `nama`, `role`) VALUES
    ('admin',  'admin123', 'Administrator BAAK',    'admin'),
    ('dosen1', 'dosen123', 'Erryck Norrys, S.Kom.', 'dosen'),
    ('dosen2', 'dosen123', 'Rina Wulandari, M.Kom.', 'dosen'),
    ('mhs1',   'mhs123',   'Budi Santoso',          'mahasiswa'),
    ('mhs2',   'mhs123',   'Siti Aminah',           'mahasiswa');

INSERT IGNORE INTO `dosen` (`nidn`, `user_id`, `prodi`) VALUES
    ('0412345601', (SELECT `id` FROM `users` WHERE `username` = 'dosen1'), 'Teknik Informatika'),
    ('0412345602', (SELECT `id` FROM `users` WHERE `username` = 'dosen2'), 'Teknik Informatika');

INSERT IGNORE INTO `mahasiswa` (`nim`, `user_id`, `prodi`, `angkatan`) VALUES
    ('25110001', (SELECT `id` FROM `users` WHERE `username` = 'mhs1'), 'Teknik Informatika', 2025),
    ('25110002', (SELECT `id` FROM `users` WHERE `username` = 'mhs2'), 'Teknik Informatika', 2025);

INSERT IGNORE INTO `mata_kuliah` (`kode_mk`, `nama_mk`, `sks`) VALUES
    ('TIF101', 'Pemrograman Berorientasi Objek 1', 3),
    ('TIF102', 'Basis Data', 3),
    ('TIF103', 'Struktur Data', 3);

-- Kelas perkuliahan (tanpa bentrok ruangan maupun jadwal dosen)
INSERT INTO `kelas` (`kode_mk`, `nidn_dosen`, `kapasitas`, `hari`, `jam`, `ruangan`)
SELECT 'TIF101', '0412345601', 30, 'Senin', '08:00-10:30', 'Lab RPL 1'
WHERE NOT EXISTS (
    SELECT 1 FROM `kelas`
    WHERE `kode_mk` = 'TIF101' AND `nidn_dosen` = '0412345601'
      AND `hari` = 'Senin' AND `jam` = '08:00-10:30' AND `ruangan` = 'Lab RPL 1'
);

INSERT INTO `kelas` (`kode_mk`, `nidn_dosen`, `kapasitas`, `hari`, `jam`, `ruangan`)
SELECT 'TIF102', '0412345602', 30, 'Selasa', '10:00-12:30', 'Lab DB 2'
WHERE NOT EXISTS (
    SELECT 1 FROM `kelas`
    WHERE `kode_mk` = 'TIF102' AND `nidn_dosen` = '0412345602'
      AND `hari` = 'Selasa' AND `jam` = '10:00-12:30' AND `ruangan` = 'Lab DB 2'
);

INSERT INTO `kelas` (`kode_mk`, `nidn_dosen`, `kapasitas`, `hari`, `jam`, `ruangan`)
SELECT 'TIF103', '0412345601', 30, 'Rabu', '13:00-15:30', 'Ruang 301'
WHERE NOT EXISTS (
    SELECT 1 FROM `kelas`
    WHERE `kode_mk` = 'TIF103' AND `nidn_dosen` = '0412345601'
      AND `hari` = 'Rabu' AND `jam` = '13:00-15:30' AND `ruangan` = 'Ruang 301'
);

-- Contoh pengisian KRS
INSERT IGNORE INTO `krs` (`nim`, `id_kelas`)
SELECT '25110001', `id_kelas` FROM `kelas` WHERE `kode_mk` = 'TIF101' LIMIT 1;

INSERT IGNORE INTO `krs` (`nim`, `id_kelas`)
SELECT '25110001', `id_kelas` FROM `kelas` WHERE `kode_mk` = 'TIF102' LIMIT 1;

INSERT IGNORE INTO `krs` (`nim`, `id_kelas`)
SELECT '25110002', `id_kelas` FROM `kelas` WHERE `kode_mk` = 'TIF101' LIMIT 1;

-- Contoh nilai akhir (sesuai rumus NA = 0.1*K + 0.2*T + 0.3*U + 0.4*A)
INSERT IGNORE INTO `nilai` (`id_krs`, `kehadiran`, `tugas`, `uts`, `uas`, `nilai_akhir`, `nilai_huruf`)
SELECT krs.`id_krs`, 90, 85, 80, 88, 85.2, 'A'
FROM `krs`
JOIN `kelas` k ON krs.`id_kelas` = k.`id_kelas`
WHERE krs.`nim` = '25110001' AND k.`kode_mk` = 'TIF101'
LIMIT 1;

INSERT IGNORE INTO `nilai` (`id_krs`, `kehadiran`, `tugas`, `uts`, `uas`, `nilai_akhir`, `nilai_huruf`)
SELECT krs.`id_krs`, 80, 75, 72, 78, 75.8, 'B'
FROM `krs`
JOIN `kelas` k ON krs.`id_kelas` = k.`id_kelas`
WHERE krs.`nim` = '25110002' AND k.`kode_mk` = 'TIF101'
LIMIT 1;
