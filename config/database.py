import pymysql
import pymysql.cursors

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",  # default Laragon kosong
    "database": "siakad",
    "cursorclass": pymysql.cursors.DictCursor
}


def get_connection():
    return pymysql.connect(**DB_CONFIG)


def init_db():
    conn_init = pymysql.connect(
        host=DB_CONFIG["host"],
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"]
    )
    with conn_init.cursor() as cursor:
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']}")
    conn_init.close()

    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(50) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                nama VARCHAR(100) NOT NULL,
                role ENUM('admin', 'dosen', 'mahasiswa') NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS mahasiswa (
                nim VARCHAR(20) PRIMARY KEY,
                user_id INT UNIQUE,
                prodi VARCHAR(100) NOT NULL,
                angkatan INT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS dosen (
                nidn VARCHAR(20) PRIMARY KEY,
                user_id INT UNIQUE,
                prodi VARCHAR(100) NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS mata_kuliah (
                kode_mk VARCHAR(20) PRIMARY KEY,
                nama_mk VARCHAR(100) NOT NULL,
                sks INT NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS kelas (
                id_kelas INT AUTO_INCREMENT PRIMARY KEY,
                kode_mk VARCHAR(20) NOT NULL,
                nidn_dosen VARCHAR(20) NOT NULL,
                kapasitas INT NOT NULL,
                hari VARCHAR(20) NOT NULL,
                jam VARCHAR(20) NOT NULL,
                ruangan VARCHAR(50) NOT NULL,
                FOREIGN KEY (kode_mk) REFERENCES mata_kuliah(kode_mk) ON DELETE CASCADE,
                FOREIGN KEY (nidn_dosen) REFERENCES dosen(nidn) ON DELETE CASCADE
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS krs (
                id_krs INT AUTO_INCREMENT PRIMARY KEY,
                nim VARCHAR(20) NOT NULL,
                id_kelas INT NOT NULL,
                UNIQUE(nim, id_kelas),
                FOREIGN KEY (nim) REFERENCES mahasiswa(nim) ON DELETE CASCADE,
                FOREIGN KEY (id_kelas) REFERENCES kelas(id_kelas) ON DELETE CASCADE
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS nilai (
                id_nilai INT AUTO_INCREMENT PRIMARY KEY,
                id_krs INT UNIQUE NOT NULL,
                kehadiran FLOAT DEFAULT 0,
                tugas FLOAT DEFAULT 0,
                uts FLOAT DEFAULT 0,
                uas FLOAT DEFAULT 0,
                nilai_akhir FLOAT DEFAULT 0,
                nilai_huruf VARCHAR(2) DEFAULT 'E',
                FOREIGN KEY (id_krs) REFERENCES krs(id_krs) ON DELETE CASCADE
            )
        """)

        cursor.execute("SELECT COUNT(*) AS total FROM users")
        if cursor.fetchone()["total"] == 0:
            cursor.execute(
                "INSERT INTO users (username, password, nama, role) VALUES (%s, %s, %s, %s)",
                ("admin", "admin123", "Administrator BAAK", "admin")
            )
            cursor.execute(
                "INSERT INTO users (username, password, nama, role) VALUES (%s, %s, %s, %s)",
                ("dosen1", "dosen123", "Erryck Norrys, S.Kom.", "dosen")
            )
            dosen_user_id = cursor.lastrowid
            cursor.execute(
                "INSERT INTO dosen (nidn, user_id, prodi) VALUES (%s, %s, %s)",
                ("0412345601", dosen_user_id, "Teknik Informatika")
            )
            cursor.execute(
                "INSERT INTO users (username, password, nama, role) VALUES (%s, %s, %s, %s)",
                ("mhs1", "mhs123", "Budi Santoso", "mahasiswa")
            )
            mhs_user_id = cursor.lastrowid
            cursor.execute(
                "INSERT INTO mahasiswa (nim, user_id, prodi, angkatan) VALUES (%s, %s, %s, %s)",
                ("25110001", mhs_user_id, "Teknik Informatika", 2025)
            )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Database MySQL 'siakad' berhasil diinisialisasi di Laragon!")