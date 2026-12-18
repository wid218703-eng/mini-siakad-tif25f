import sqlite3
import os

DB_PATH = os.path.join("data", "siakad.db")


def get_connection():
    os.makedirs("data", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            nama TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin', 'dosen', 'mahasiswa'))
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS mahasiswa (
            nim TEXT PRIMARY KEY,
            user_id INTEGER UNIQUE,
            prodi TEXT NOT NULL,
            angkatan INTEGER NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS dosen (
            nidn TEXT PRIMARY KEY,
            user_id INTEGER UNIQUE,
            prodi TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS mata_kuliah (
            kode_mk TEXT PRIMARY KEY,
            nama_mk TEXT NOT NULL,
            sks INTEGER NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS kelas (
            id_kelas INTEGER PRIMARY KEY AUTOINCREMENT,
            kode_mk TEXT NOT NULL,
            nidn_dosen TEXT NOT NULL,
            kapasitas INTEGER NOT NULL,
            hari TEXT NOT NULL,
            jam TEXT NOT NULL,
            ruangan TEXT NOT NULL,
            FOREIGN KEY (kode_mk) REFERENCES mata_kuliah(kode_mk) ON DELETE CASCADE,
            FOREIGN KEY (nidn_dosen) REFERENCES dosen(nidn) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS krs (
            id_krs INTEGER PRIMARY KEY AUTOINCREMENT,
            nim TEXT NOT NULL,
            id_kelas INTEGER NOT NULL,
            UNIQUE(nim, id_kelas),
            FOREIGN KEY (nim) REFERENCES mahasiswa(nim) ON DELETE CASCADE,
            FOREIGN KEY (id_kelas) REFERENCES kelas(id_kelas) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS nilai (
            id_nilai INTEGER PRIMARY KEY AUTOINCREMENT,
            id_krs INTEGER UNIQUE NOT NULL,
            kehadiran REAL DEFAULT 0,
            tugas REAL DEFAULT 0,
            uts REAL DEFAULT 0,
            uas REAL DEFAULT 0,
            nilai_akhir REAL DEFAULT 0,
            nilai_huruf TEXT DEFAULT 'E',
            FOREIGN KEY (id_krs) REFERENCES krs(id_krs) ON DELETE CASCADE
        )
    """)

    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] == 0:
        cursor.execute(
            "INSERT INTO users (username, password, nama, role) VALUES (?, ?, ?, ?)",
            ("admin", "admin123", "Administrator BAAK", "admin")
        )
        cursor.execute(
            "INSERT INTO users (username, password, nama, role) VALUES (?, ?, ?, ?)",
            ("dosen1", "dosen123", "Erryck Norrys, S.Kom.", "dosen")
        )
        dosen_user_id = cursor.lastrowid
        cursor.execute(
            "INSERT INTO dosen (nidn, user_id, prodi) VALUES (?, ?, ?)",
            ("0412345601", dosen_user_id, "Teknik Informatika")
        )
        cursor.execute(
            "INSERT INTO users (username, password, nama, role) VALUES (?, ?, ?, ?)",
            ("mhs1", "mhs123", "Budi Santoso", "mahasiswa")
        )
        mhs_user_id = cursor.lastrowid
        cursor.execute(
            "INSERT INTO mahasiswa (nim, user_id, prodi, angkatan) VALUES (?, ?, ?, ?)",
            ("25110001", mhs_user_id, "Teknik Informatika", 2025)
        )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Database berhasil diinisialisasi di:", DB_PATH)