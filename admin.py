"""Fitur Admin / BAAK Mini SIAKAD dalam bentuk Object-Oriented Programming."""

from datetime import datetime
import re
from typing import Any, Mapping, Optional

import pymysql

from pengguna import Pengguna

# Mendukung posisi database.py baik di root maupun di dalam folder config/
try:
    from config.database import get_connection
except ImportError:
    from database import get_connection


HARI_VALID = (
    "Senin",
    "Selasa",
    "Rabu",
    "Kamis",
    "Jumat",
    "Sabtu",
    "Minggu",
)

URUTAN_HARI_SQL = (
    "FIELD(k.hari, 'Senin', 'Selasa', 'Rabu', 'Kamis', "
    "'Jumat', 'Sabtu', 'Minggu')"
)

POLA_JAM = re.compile(r"^(\d{2}):(\d{2})-(\d{2}):(\d{2})$")

MIN_SKS = 1
MAX_SKS = 8
MIN_ANGKATAN = 1990


class Admin(Pengguna):
    """Admin / BAAK mewarisi identitas dan perilaku dasar dari Pengguna."""

    def __init__(self, data_pengguna: Mapping[str, Any]) -> None:
        super().__init__(data_pengguna)

        if self.role != "admin":
            raise ValueError("Akun yang diberikan bukan akun admin.")

    # ==========================================
    # HELPER KONEKSI & VALIDASI INPUT
    # ==========================================
    def _get_conn(self):
        """Membuka koneksi database dengan penanganan error yang aman."""
        try:
            return get_connection()
        except pymysql.MySQLError as error:
            print(f"[!] Gagal terhubung ke database: {error}")
            return None

    @staticmethod
    def _input_teks(
        prompt: str,
        label: str,
        default: Optional[str] = None,
        upper: bool = False,
    ) -> Optional[str]:
        """Membaca input teks non-kosong; mendukung nilai default saat ubah."""
        nilai = input(prompt).strip()
        if not nilai:
            if default is not None:
                return default
            print(f"[!] {label} tidak boleh kosong.")
            return None
        return nilai.upper() if upper else nilai

    @staticmethod
    def _input_int(
        prompt: str,
        label: str,
        min_val: Optional[int] = None,
        max_val: Optional[int] = None,
        default: Optional[int] = None,
    ) -> Optional[int]:
        """Membaca input bilangan bulat dengan validasi tipe dan rentang."""
        mentah = input(prompt).strip()
        if not mentah:
            if default is not None:
                return default
            print(f"[!] {label} tidak boleh kosong.")
            return None
        try:
            angka = int(mentah)
        except ValueError:
            print(f"[!] {label} harus berupa angka bulat.")
            return None
        if min_val is not None and angka < min_val:
            print(f"[!] {label} minimal {min_val}.")
            return None
        if max_val is not None and angka > max_val:
            print(f"[!] {label} maksimal {max_val}.")
            return None
        return angka

    @staticmethod
    def _input_hari(
        prompt: str,
        default: Optional[str] = None,
    ) -> Optional[str]:
        """Membaca dan memvalidasi nama hari perkuliahan."""
        mentah = input(prompt).strip()
        if not mentah:
            if default is not None:
                return default
            print(f"[!] Hari wajib diisi ({', '.join(HARI_VALID)}).")
            return None
        hari = mentah.title()
        if hari not in HARI_VALID:
            print(f"[!] Hari tidak valid. Pilihan: {', '.join(HARI_VALID)}.")
            return None
        return hari

    @staticmethod
    def _parse_jam(jam_str: str) -> Optional[tuple[int, int]]:
        """Mengubah format 'HH:MM-HH:MM' menjadi rentang menit (mulai, selesai)."""
        cocok = POLA_JAM.match(jam_str.strip())
        if not cocok:
            return None
        j1, m1, j2, m2 = (int(x) for x in cocok.groups())
        if not (0 <= j1 <= 23 and 0 <= j2 <= 23 and 0 <= m1 <= 59 and 0 <= m2 <= 59):
            return None
        mulai = j1 * 60 + m1
        selesai = j2 * 60 + m2
        if mulai >= selesai:
            return None
        return (mulai, selesai)

    def _input_jam(
        self,
        prompt: str,
        default: Optional[str] = None,
    ) -> Optional[str]:
        """Membaca dan memvalidasi format jam perkuliahan (HH:MM-HH:MM)."""
        mentah = input(prompt).strip()
        if not mentah:
            if default is not None:
                return default
            print("[!] Jam tidak boleh kosong (contoh: 08:00-10:00).")
            return None
        if self._parse_jam(mentah) is None:
            print(
                "[!] Format jam tidak valid. Gunakan HH:MM-HH:MM "
                "dengan jam selesai > jam mulai (contoh: 08:00-10:00)."
            )
            return None
        return mentah

    def _jam_bentrok(self, jam_a: str, jam_b: str) -> bool:
        """Mengecek apakah dua rentang jam saling tumpang tindih."""
        rentang_a = self._parse_jam(jam_a)
        rentang_b = self._parse_jam(jam_b)
        if rentang_a and rentang_b:
            return rentang_a[0] < rentang_b[1] and rentang_b[0] < rentang_a[1]
        # Fallback jika ada data lama yang tidak memakai format HH:MM-HH:MM
        return jam_a.strip().lower() == jam_b.strip().lower()

    @staticmethod
    def _konfirmasi(prompt: str) -> bool:
        """Meminta konfirmasi y/n sebelum operasi destruktif."""
        jawab = input(prompt).strip().lower()
        return jawab in ("y", "ya")

    def _cek_bentrok_jadwal(
        self,
        cursor,
        hari: str,
        jam: str,
        ruangan: str,
        nidn_dosen: str,
        exclude_id_kelas: Optional[int] = None,
    ) -> tuple[Optional[str], Optional[str]]:
        """Mengecek bentrok ruangan dan bentrok jadwal dosen pada hari yang sama."""
        query = """
            SELECT k.id_kelas, k.kode_mk, mk.nama_mk,
                   k.nidn_dosen, u.nama AS nama_dosen,
                   k.hari, k.jam, k.ruangan
            FROM kelas k
            JOIN mata_kuliah mk ON k.kode_mk = mk.kode_mk
            JOIN dosen d ON k.nidn_dosen = d.nidn
            JOIN users u ON d.user_id = u.id
            WHERE LOWER(k.hari) = LOWER(%s)
        """
        params: list[Any] = [hari]
        if exclude_id_kelas is not None:
            query += " AND k.id_kelas != %s"
            params.append(exclude_id_kelas)

        cursor.execute(query, tuple(params))
        for kls in cursor.fetchall():
            if not self._jam_bentrok(jam, kls["jam"]):
                continue
            if kls["ruangan"].strip().lower() == ruangan.strip().lower():
                return (
                    "ruangan",
                    f"Ruangan {ruangan} sudah terpakai pada {hari} ({kls['jam']}) "
                    f"oleh kelas #{kls['id_kelas']} {kls['kode_mk']} - {kls['nama_mk']}.",
                )
            if kls["nidn_dosen"] == nidn_dosen:
                return (
                    "dosen",
                    f"Dosen {kls['nama_dosen']} sudah mengajar pada {hari} ({kls['jam']}) "
                    f"di kelas #{kls['id_kelas']} {kls['kode_mk']} - {kls['nama_mk']} "
                    f"(Ruang {kls['ruangan']}).",
                )
        return (None, None)

    def _cek_bentrok_mahasiswa(
        self,
        cursor,
        id_kelas: int,
        hari: str,
        jam: str,
    ) -> list[dict[str, Any]]:
        """Mengecek apakah perubahan jadwal membuat mahasiswa bentrok dengan kelas lain."""
        cursor.execute(
            """
            SELECT m.nim, u.nama AS nama_mhs,
                   k2.id_kelas AS id_kelas_lain, mk2.kode_mk,
                   k2.jam, k2.ruangan
            FROM krs krs1
            JOIN mahasiswa m ON krs1.nim = m.nim
            JOIN users u ON m.user_id = u.id
            JOIN krs krs2 ON krs2.nim = m.nim AND krs2.id_kelas != krs1.id_kelas
            JOIN kelas k2 ON krs2.id_kelas = k2.id_kelas
            JOIN mata_kuliah mk2 ON k2.kode_mk = mk2.kode_mk
            WHERE krs1.id_kelas = %s AND LOWER(k2.hari) = LOWER(%s)
            ORDER BY m.nim ASC
            """,
            (id_kelas, hari),
        )
        bentrok = []
        for row in cursor.fetchall():
            if self._jam_bentrok(jam, row["jam"]):
                bentrok.append(row)
        return bentrok

    # ==========================================
    # 1. KELOLA DATA MAHASISWA (CRUD)
    # ==========================================
    def lihat_mahasiswa(self) -> list[dict[str, Any]]:
        conn = self._get_conn()
        if not conn:
            return []
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT m.nim, u.nama, u.username, m.prodi, m.angkatan
                    FROM mahasiswa m
                    JOIN users u ON m.user_id = u.id
                    ORDER BY m.nim ASC
                    """
                )
                rows = cursor.fetchall()
            print("\n=== DAFTAR MAHASISWA ===")
            if not rows:
                print("Belum ada data mahasiswa.")
                return []
            print(f"{'NIM':<15} {'Nama':<25} {'Username':<15} {'Prodi':<22} {'Angkatan':<8}")
            print("-" * 90)
            for r in rows:
                print(
                    f"{r['nim']:<15} {r['nama'][:24]:<25} {r['username'][:14]:<15} "
                    f"{r['prodi'][:21]:<22} {r['angkatan']:<8}"
                )
            print(f"Total: {len(rows)} mahasiswa")
            return rows
        except pymysql.MySQLError as error:
            print(f"[!] Gagal mengambil data mahasiswa: {error}")
            return []
        finally:
            conn.close()

    def tambah_mahasiswa(self) -> None:
        print("\n=== TAMBAH MAHASISWA ===")
        nim = self._input_teks("NIM      : ", "NIM")
        if not nim:
            return
        nama = self._input_teks("Nama     : ", "Nama")
        if not nama:
            return
        username = self._input_teks("Username : ", "Username")
        if not username:
            return
        password = self._input_teks("Password : ", "Password")
        if not password:
            return
        prodi = self._input_teks("Prodi    : ", "Prodi")
        if not prodi:
            return
        max_angkatan = datetime.now().year + 1
        angkatan = self._input_int(
            "Angkatan : ",
            "Angkatan",
            min_val=MIN_ANGKATAN,
            max_val=max_angkatan,
        )
        if angkatan is None:
            return

        conn = self._get_conn()
        if not conn:
            return
        try:
            with conn.cursor() as cursor:
                cursor.execute("SELECT nim FROM mahasiswa WHERE nim = %s", (nim,))
                if cursor.fetchone():
                    print(f"[!] NIM '{nim}' sudah terdaftar.")
                    return

                cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
                if cursor.fetchone():
                    print(f"[!] Username '{username}' sudah digunakan.")
                    return

                cursor.execute(
                    "INSERT INTO users (username, password, nama, role) "
                    "VALUES (%s, %s, %s, 'mahasiswa')",
                    (username, password, nama),
                )
                user_id = cursor.lastrowid
                cursor.execute(
                    "INSERT INTO mahasiswa (nim, user_id, prodi, angkatan) "
                    "VALUES (%s, %s, %s, %s)",
                    (nim, user_id, prodi, angkatan),
                )
            conn.commit()
            print("[✓] Data mahasiswa berhasil ditambahkan.")
        except pymysql.MySQLError as error:
            conn.rollback()
            print(f"[!] Gagal menambahkan mahasiswa: {error}")
        finally:
            conn.close()

    def ubah_mahasiswa(self) -> None:
        if not self.lihat_mahasiswa():
            return
        nim = self._input_teks("\nMasukkan NIM mahasiswa yang akan diubah: ", "NIM")
        if not nim:
            return

        conn = self._get_conn()
        if not conn:
            return
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT m.nim, m.user_id, u.nama, m.prodi, m.angkatan
                    FROM mahasiswa m
                    JOIN users u ON m.user_id = u.id
                    WHERE m.nim = %s
                    """,
                    (nim,),
                )
                mhs = cursor.fetchone()
                if not mhs:
                    print("[!] Mahasiswa tidak ditemukan.")
                    return

                print("Kosongkan input jika tidak ingin mengubah data.")
                nama = self._input_teks(
                    f"Nama [{mhs['nama']}]: ",
                    "Nama",
                    default=mhs["nama"],
                )
                prodi = self._input_teks(
                    f"Prodi [{mhs['prodi']}]: ",
                    "Prodi",
                    default=mhs["prodi"],
                )
                max_angkatan = datetime.now().year + 1
                angkatan = self._input_int(
                    f"Angkatan [{mhs['angkatan']}]: ",
                    "Angkatan",
                    min_val=MIN_ANGKATAN,
                    max_val=max_angkatan,
                    default=mhs["angkatan"],
                )
                if angkatan is None:
                    return
                password_baru = input(
                    "Password baru (kosongkan jika tidak diubah): "
                ).strip()

                cursor.execute(
                    "UPDATE users SET nama = %s WHERE id = %s",
                    (nama, mhs["user_id"]),
                )
                if password_baru:
                    cursor.execute(
                        "UPDATE users SET password = %s WHERE id = %s",
                        (password_baru, mhs["user_id"]),
                    )
                cursor.execute(
                    "UPDATE mahasiswa SET prodi = %s, angkatan = %s WHERE nim = %s",
                    (prodi, angkatan, nim),
                )
            conn.commit()
            print("[✓] Data mahasiswa berhasil diperbarui.")
        except pymysql.MySQLError as error:
            conn.rollback()
            print(f"[!] Gagal mengubah mahasiswa: {error}")
        finally:
            conn.close()

    def hapus_mahasiswa(self) -> None:
        if not self.lihat_mahasiswa():
            return
        nim = self._input_teks("\nMasukkan NIM mahasiswa yang akan dihapus: ", "NIM")
        if not nim:
            return

        conn = self._get_conn()
        if not conn:
            return
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT m.user_id, u.nama,
                           (SELECT COUNT(*) FROM krs WHERE nim = m.nim) AS total_krs
                    FROM mahasiswa m
                    JOIN users u ON m.user_id = u.id
                    WHERE m.nim = %s
                    """,
                    (nim,),
                )
                mhs = cursor.fetchone()
                if not mhs:
                    print("[!] Mahasiswa tidak ditemukan.")
                    return

                if mhs["total_krs"] > 0:
                    print(
                        f"[!] Peringatan: {mhs['total_krs']} data KRS (beserta nilainya) "
                        "milik mahasiswa ini juga akan terhapus."
                    )
                if not self._konfirmasi(
                    f"Yakin ingin menghapus mahasiswa '{mhs['nama']}' ({nim})? (y/n): "
                ):
                    print("Penghapusan dibatalkan.")
                    return

                # Menghapus user otomatis menghapus data mahasiswa, KRS, dan nilai (CASCADE)
                cursor.execute("DELETE FROM users WHERE id = %s", (mhs["user_id"],))
            conn.commit()
            print("[✓] Data mahasiswa dan akun loginnya berhasil dihapus.")
        except pymysql.MySQLError as error:
            conn.rollback()
            print(f"[!] Gagal menghapus mahasiswa: {error}")
        finally:
            conn.close()

    def menu_kelola_mahasiswa(self) -> None:
        while True:
            print("\n--- KELOLA DATA MAHASISWA ---")
            print("1. Lihat Mahasiswa")
            print("2. Tambah Mahasiswa")
            print("3. Ubah Mahasiswa")
            print("4. Hapus Mahasiswa")
            print("0. Kembali")
            pilih = input("Pilih menu: ").strip()
            if pilih == "1":
                self.lihat_mahasiswa()
            elif pilih == "2":
                self.tambah_mahasiswa()
            elif pilih == "3":
                self.ubah_mahasiswa()
            elif pilih == "4":
                self.hapus_mahasiswa()
            elif pilih == "0":
                break
            else:
                print("[!] Pilihan tidak valid.")

    # ==========================================
    # 2. KELOLA DATA DOSEN (CRUD)
    # ==========================================
    def lihat_dosen(self) -> list[dict[str, Any]]:
        conn = self._get_conn()
        if not conn:
            return []
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT d.nidn, u.nama, u.username, d.prodi
                    FROM dosen d
                    JOIN users u ON d.user_id = u.id
                    ORDER BY d.nidn ASC
                    """
                )
                rows = cursor.fetchall()
            print("\n=== DAFTAR DOSEN ===")
            if not rows:
                print("Belum ada data dosen.")
                return []
            print(f"{'NIDN':<15} {'Nama':<28} {'Username':<15} {'Prodi':<25}")
            print("-" * 85)
            for r in rows:
                print(
                    f"{r['nidn']:<15} {r['nama'][:27]:<28} "
                    f"{r['username'][:14]:<15} {r['prodi'][:24]:<25}"
                )
            print(f"Total: {len(rows)} dosen")
            return rows
        except pymysql.MySQLError as error:
            print(f"[!] Gagal mengambil data dosen: {error}")
            return []
        finally:
            conn.close()

    def tambah_dosen(self) -> None:
        print("\n=== TAMBAH DOSEN ===")
        nidn = self._input_teks("NIDN     : ", "NIDN")
        if not nidn:
            return
        nama = self._input_teks("Nama     : ", "Nama")
        if not nama:
            return
        username = self._input_teks("Username : ", "Username")
        if not username:
            return
        password = self._input_teks("Password : ", "Password")
        if not password:
            return
        prodi = self._input_teks("Prodi    : ", "Prodi")
        if not prodi:
            return

        conn = self._get_conn()
        if not conn:
            return
        try:
            with conn.cursor() as cursor:
                cursor.execute("SELECT nidn FROM dosen WHERE nidn = %s", (nidn,))
                if cursor.fetchone():
                    print(f"[!] NIDN '{nidn}' sudah terdaftar.")
                    return

                cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
                if cursor.fetchone():
                    print(f"[!] Username '{username}' sudah digunakan.")
                    return

                cursor.execute(
                    "INSERT INTO users (username, password, nama, role) "
                    "VALUES (%s, %s, %s, 'dosen')",
                    (username, password, nama),
                )
                user_id = cursor.lastrowid
                cursor.execute(
                    "INSERT INTO dosen (nidn, user_id, prodi) VALUES (%s, %s, %s)",
                    (nidn, user_id, prodi),
                )
            conn.commit()
            print("[✓] Data dosen berhasil ditambahkan.")
        except pymysql.MySQLError as error:
            conn.rollback()
            print(f"[!] Gagal menambahkan dosen: {error}")
        finally:
            conn.close()

    def ubah_dosen(self) -> None:
        if not self.lihat_dosen():
            return
        nidn = self._input_teks("\nMasukkan NIDN dosen yang akan diubah: ", "NIDN")
        if not nidn:
            return

        conn = self._get_conn()
        if not conn:
            return
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT d.nidn, d.user_id, u.nama, d.prodi
                    FROM dosen d
                    JOIN users u ON d.user_id = u.id
                    WHERE d.nidn = %s
                    """,
                    (nidn,),
                )
                dsn = cursor.fetchone()
                if not dsn:
                    print("[!] Dosen tidak ditemukan.")
                    return

                print("Kosongkan input jika tidak ingin mengubah data.")
                nama = self._input_teks(
                    f"Nama [{dsn['nama']}]: ",
                    "Nama",
                    default=dsn["nama"],
                )
                prodi = self._input_teks(
                    f"Prodi [{dsn['prodi']}]: ",
                    "Prodi",
                    default=dsn["prodi"],
                )
                password_baru = input(
                    "Password baru (kosongkan jika tidak diubah): "
                ).strip()

                cursor.execute(
                    "UPDATE users SET nama = %s WHERE id = %s",
                    (nama, dsn["user_id"]),
                )
                if password_baru:
                    cursor.execute(
                        "UPDATE users SET password = %s WHERE id = %s",
                        (password_baru, dsn["user_id"]),
                    )
                cursor.execute(
                    "UPDATE dosen SET prodi = %s WHERE nidn = %s",
                    (prodi, nidn),
                )
            conn.commit()
            print("[✓] Data dosen berhasil diperbarui.")
        except pymysql.MySQLError as error:
            conn.rollback()
            print(f"[!] Gagal mengubah dosen: {error}")
        finally:
            conn.close()

    def hapus_dosen(self) -> None:
        if not self.lihat_dosen():
            return
        nidn = self._input_teks("\nMasukkan NIDN dosen yang akan dihapus: ", "NIDN")
        if not nidn:
            return

        conn = self._get_conn()
        if not conn:
            return
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT d.user_id, u.nama,
                           (SELECT COUNT(*) FROM kelas WHERE nidn_dosen = d.nidn) AS total_kelas
                    FROM dosen d
                    JOIN users u ON d.user_id = u.id
                    WHERE d.nidn = %s
                    """,
                    (nidn,),
                )
                dsn = cursor.fetchone()
                if not dsn:
                    print("[!] Dosen tidak ditemukan.")
                    return

                if dsn["total_kelas"] > 0:
                    print(
                        f"[!] Peringatan: Dosen ini mengampu {dsn['total_kelas']} kelas. "
                        "Menghapus dosen juga akan menghapus kelas, KRS, dan nilai terkait."
                    )
                if not self._konfirmasi(
                    f"Yakin ingin menghapus dosen '{dsn['nama']}' ({nidn})? (y/n): "
                ):
                    print("Penghapusan dibatalkan.")
                    return

                cursor.execute("DELETE FROM users WHERE id = %s", (dsn["user_id"],))
            conn.commit()
            print("[✓] Data dosen dan akun loginnya berhasil dihapus.")
        except pymysql.MySQLError as error:
            conn.rollback()
            print(f"[!] Gagal menghapus dosen: {error}")
        finally:
            conn.close()

    def menu_kelola_dosen(self) -> None:
        while True:
            print("\n--- KELOLA DATA DOSEN ---")
            print("1. Lihat Dosen")
            print("2. Tambah Dosen")
            print("3. Ubah Dosen")
            print("4. Hapus Dosen")
            print("0. Kembali")
            pilih = input("Pilih menu: ").strip()
            if pilih == "1":
                self.lihat_dosen()
            elif pilih == "2":
                self.tambah_dosen()
            elif pilih == "3":
                self.ubah_dosen()
            elif pilih == "4":
                self.hapus_dosen()
            elif pilih == "0":
                break
            else:
                print("[!] Pilihan tidak valid.")

    # ==========================================
    # 3. KELOLA MATA KULIAH (CRUD)
    # ==========================================
    def lihat_mata_kuliah(self) -> list[dict[str, Any]]:
        conn = self._get_conn()
        if not conn:
            return []
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT kode_mk, nama_mk, sks FROM mata_kuliah ORDER BY kode_mk ASC"
                )
                rows = cursor.fetchall()
            print("\n=== DAFTAR MATA KULIAH ===")
            if not rows:
                print("Belum ada data mata kuliah.")
                return []
            print(f"{'Kode MK':<15} {'Nama Mata Kuliah':<35} {'SKS':<5}")
            print("-" * 60)
            for r in rows:
                print(f"{r['kode_mk']:<15} {r['nama_mk'][:34]:<35} {r['sks']:<5}")
            print(f"Total: {len(rows)} mata kuliah")
            return rows
        except pymysql.MySQLError as error:
            print(f"[!] Gagal mengambil data mata kuliah: {error}")
            return []
        finally:
            conn.close()

    def tambah_mata_kuliah(self) -> None:
        print("\n=== TAMBAH MATA KULIAH ===")
        kode_mk = self._input_teks("Kode MK : ", "Kode MK", upper=True)
        if not kode_mk:
            return
        nama_mk = self._input_teks("Nama MK : ", "Nama MK")
        if not nama_mk:
            return
        sks = self._input_int("SKS     : ", "SKS", min_val=MIN_SKS, max_val=MAX_SKS)
        if sks is None:
            return

        conn = self._get_conn()
        if not conn:
            return
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT kode_mk FROM mata_kuliah WHERE kode_mk = %s",
                    (kode_mk,),
                )
                if cursor.fetchone():
                    print(f"[!] Kode MK '{kode_mk}' sudah terdaftar.")
                    return

                cursor.execute(
                    "INSERT INTO mata_kuliah (kode_mk, nama_mk, sks) "
                    "VALUES (%s, %s, %s)",
                    (kode_mk, nama_mk, sks),
                )
            conn.commit()
            print("[✓] Mata kuliah berhasil ditambahkan.")
        except pymysql.MySQLError as error:
            conn.rollback()
            print(f"[!] Gagal menambahkan mata kuliah: {error}")
        finally:
            conn.close()

    def ubah_mata_kuliah(self) -> None:
        if not self.lihat_mata_kuliah():
            return
        kode_mk = self._input_teks(
            "\nMasukkan Kode MK yang akan diubah: ",
            "Kode MK",
            upper=True,
        )
        if not kode_mk:
            return

        conn = self._get_conn()
        if not conn:
            return
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT kode_mk, nama_mk, sks FROM mata_kuliah WHERE kode_mk = %s",
                    (kode_mk,),
                )
                mk = cursor.fetchone()
                if not mk:
                    print("[!] Mata kuliah tidak ditemukan.")
                    return

                print("Kosongkan input jika tidak ingin mengubah data.")
                nama_mk = self._input_teks(
                    f"Nama MK [{mk['nama_mk']}]: ",
                    "Nama MK",
                    default=mk["nama_mk"],
                )
                sks = self._input_int(
                    f"SKS [{mk['sks']}]: ",
                    "SKS",
                    min_val=MIN_SKS,
                    max_val=MAX_SKS,
                    default=mk["sks"],
                )
                if sks is None:
                    return

                cursor.execute(
                    "UPDATE mata_kuliah SET nama_mk = %s, sks = %s WHERE kode_mk = %s",
                    (nama_mk, sks, kode_mk),
                )
            conn.commit()
            print("[✓] Mata kuliah berhasil diperbarui.")
        except pymysql.MySQLError as error:
            conn.rollback()
            print(f"[!] Gagal mengubah mata kuliah: {error}")
        finally:
            conn.close()

    def hapus_mata_kuliah(self) -> None:
        if not self.lihat_mata_kuliah():
            return
        kode_mk = self._input_teks(
            "\nMasukkan Kode MK yang akan dihapus: ",
            "Kode MK",
            upper=True,
        )
        if not kode_mk:
            return

        conn = self._get_conn()
        if not conn:
            return
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT mk.kode_mk, mk.nama_mk,
                           (SELECT COUNT(*) FROM kelas WHERE kode_mk = mk.kode_mk) AS total_kelas
                    FROM mata_kuliah mk
                    WHERE mk.kode_mk = %s
                    """,
                    (kode_mk,),
                )
                mk = cursor.fetchone()
                if not mk:
                    print("[!] Mata kuliah tidak ditemukan.")
                    return

                if mk["total_kelas"] > 0:
                    print(
                        f"[!] Peringatan: Mata kuliah ini memiliki {mk['total_kelas']} kelas. "
                        "Menghapus mata kuliah akan menghapus kelas, KRS, dan nilai terkait."
                    )
                if not self._konfirmasi(
                    f"Yakin ingin menghapus '{mk['kode_mk']} - {mk['nama_mk']}'? (y/n): "
                ):
                    print("Penghapusan dibatalkan.")
                    return

                cursor.execute(
                    "DELETE FROM mata_kuliah WHERE kode_mk = %s",
                    (kode_mk,),
                )
            conn.commit()
            print("[✓] Mata kuliah berhasil dihapus.")
        except pymysql.MySQLError as error:
            conn.rollback()
            print(f"[!] Gagal menghapus mata kuliah: {error}")
        finally:
            conn.close()

    def menu_kelola_mk(self) -> None:
        while True:
            print("\n--- KELOLA MATA KULIAH ---")
            print("1. Lihat Mata Kuliah")
            print("2. Tambah Mata Kuliah")
            print("3. Ubah Mata Kuliah")
            print("4. Hapus Mata Kuliah")
            print("0. Kembali")
            pilih = input("Pilih menu: ").strip()
            if pilih == "1":
                self.lihat_mata_kuliah()
            elif pilih == "2":
                self.tambah_mata_kuliah()
            elif pilih == "3":
                self.ubah_mata_kuliah()
            elif pilih == "4":
                self.hapus_mata_kuliah()
            elif pilih == "0":
                break
            else:
                print("[!] Pilihan tidak valid.")

    # ==========================================
    # 4. KELOLA KELAS PERKULIAHAN (CRUD)
    # ==========================================
    def lihat_kelas(self) -> list[dict[str, Any]]:
        conn = self._get_conn()
        if not conn:
            return []
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    f"""
                    SELECT k.id_kelas, k.kode_mk, mk.nama_mk, mk.sks,
                           k.nidn_dosen, u.nama AS nama_dosen,
                           k.kapasitas, k.hari, k.jam, k.ruangan,
                           (SELECT COUNT(*) FROM krs WHERE id_kelas = k.id_kelas) AS terisi
                    FROM kelas k
                    JOIN mata_kuliah mk ON k.kode_mk = mk.kode_mk
                    JOIN dosen d ON k.nidn_dosen = d.nidn
                    JOIN users u ON d.user_id = u.id
                    ORDER BY k.id_kelas ASC
                    """
                )
                rows = cursor.fetchall()
            print("\n=== DAFTAR KELAS PERKULIAHAN ===")
            if not rows:
                print("Belum ada data kelas.")
                return []
            print(
                f"{'ID':<4} {'Kode':<10} {'Mata Kuliah':<24} {'Dosen':<22} "
                f"{'Kuota':<8} {'Hari':<9} {'Jam':<13} {'Ruangan':<12}"
            )
            print("-" * 108)
            for r in rows:
                kuota = f"{r['terisi']}/{r['kapasitas']}"
                print(
                    f"{r['id_kelas']:<4} {r['kode_mk']:<10} {r['nama_mk'][:22]:<24} "
                    f"{r['nama_dosen'][:20]:<22} {kuota:<8} {r['hari']:<9} "
                    f"{r['jam']:<13} {r['ruangan'][:11]:<12}"
                )
            print(f"Total: {len(rows)} kelas")
            return rows
        except pymysql.MySQLError as error:
            print(f"[!] Gagal mengambil data kelas: {error}")
            return []
        finally:
            conn.close()

    def tambah_kelas(self) -> None:
        if not self.lihat_mata_kuliah():
            print("[!] Tambahkan data mata kuliah terlebih dahulu sebelum membuat kelas.")
            return
        if not self.lihat_dosen():
            print("[!] Tambahkan data dosen terlebih dahulu sebelum membuat kelas.")
            return

        print("\n=== TAMBAH KELAS PERKULIAHAN ===")
        kode_mk = self._input_teks("Kode MK    : ", "Kode MK", upper=True)
        if not kode_mk:
            return
        nidn = self._input_teks("NIDN Dosen : ", "NIDN Dosen")
        if not nidn:
            return
        kapasitas = self._input_int("Kapasitas  : ", "Kapasitas", min_val=1)
        if kapasitas is None:
            return
        hari = self._input_hari("Hari (Senin-Minggu): ")
        if not hari:
            return
        jam = self._input_jam("Jam (cth 08:00-10:00): ")
        if not jam:
            return
        ruangan = self._input_teks("Ruangan    : ", "Ruangan")
        if not ruangan:
            return

        conn = self._get_conn()
        if not conn:
            return
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT kode_mk FROM mata_kuliah WHERE kode_mk = %s",
                    (kode_mk,),
                )
                if not cursor.fetchone():
                    print(f"[!] Kode MK '{kode_mk}' tidak ditemukan.")
                    return

                cursor.execute(
                    "SELECT nidn FROM dosen WHERE nidn = %s",
                    (nidn,),
                )
                if not cursor.fetchone():
                    print(f"[!] NIDN '{nidn}' tidak ditemukan.")
                    return

                tipe_bentrok, pesan_bentrok = self._cek_bentrok_jadwal(
                    cursor, hari, jam, ruangan, nidn
                )
                if tipe_bentrok:
                    print(f"[!] Bentrok jadwal ({tipe_bentrok}): {pesan_bentrok}")
                    return

                cursor.execute(
                    """
                    INSERT INTO kelas (kode_mk, nidn_dosen, kapasitas, hari, jam, ruangan)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (kode_mk, nidn, kapasitas, hari, jam, ruangan),
                )
            conn.commit()
            print("[✓] Kelas perkuliahan berhasil ditambahkan.")
        except pymysql.MySQLError as error:
            conn.rollback()
            print(f"[!] Gagal menambahkan kelas: {error}")
        finally:
            conn.close()

    def ubah_kelas(self) -> None:
        if not self.lihat_kelas():
            return
        id_kelas = self._input_int(
            "\nMasukkan ID Kelas yang akan diubah (0 untuk batal): ",
            "ID Kelas",
            min_val=0,
        )
        if not id_kelas:
            return

        conn = self._get_conn()
        if not conn:
            return
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT k.*,
                           (SELECT COUNT(*) FROM krs WHERE id_kelas = k.id_kelas) AS terisi
                    FROM kelas k
                    WHERE k.id_kelas = %s
                    """,
                    (id_kelas,),
                )
                kls = cursor.fetchone()
                if not kls:
                    print("[!] Kelas tidak ditemukan.")
                    return

                print("Kosongkan input jika tidak ingin mengubah data.")
                kode_mk = self._input_teks(
                    f"Kode MK [{kls['kode_mk']}]: ",
                    "Kode MK",
                    default=kls["kode_mk"],
                    upper=True,
                )
                nidn = self._input_teks(
                    f"NIDN Dosen [{kls['nidn_dosen']}]: ",
                    "NIDN Dosen",
                    default=kls["nidn_dosen"],
                )
                min_kapasitas = max(1, int(kls["terisi"]))
                kapasitas = self._input_int(
                    f"Kapasitas [{kls['kapasitas']}] (terisi {kls['terisi']}): ",
                    "Kapasitas",
                    min_val=min_kapasitas,
                    default=kls["kapasitas"],
                )
                if kapasitas is None:
                    return

                cursor.execute(
                    "SELECT kode_mk FROM mata_kuliah WHERE kode_mk = %s",
                    (kode_mk,),
                )
                if not cursor.fetchone():
                    print(f"[!] Kode MK '{kode_mk}' tidak ditemukan.")
                    return

                cursor.execute("SELECT nidn FROM dosen WHERE nidn = %s", (nidn,))
                if not cursor.fetchone():
                    print(f"[!] NIDN '{nidn}' tidak ditemukan.")
                    return

                if nidn != kls["nidn_dosen"]:
                    tipe_bentrok, pesan_bentrok = self._cek_bentrok_jadwal(
                        cursor,
                        kls["hari"],
                        kls["jam"],
                        kls["ruangan"],
                        nidn,
                        exclude_id_kelas=id_kelas,
                    )
                    if tipe_bentrok == "dosen":
                        print(f"[!] Bentrok jadwal dosen: {pesan_bentrok}")
                        return

                cursor.execute(
                    """
                    UPDATE kelas
                    SET kode_mk = %s, nidn_dosen = %s, kapasitas = %s
                    WHERE id_kelas = %s
                    """,
                    (kode_mk, nidn, kapasitas, id_kelas),
                )
            conn.commit()
            print("[✓] Data kelas berhasil diperbarui.")
        except pymysql.MySQLError as error:
            conn.rollback()
            print(f"[!] Gagal mengubah kelas: {error}")
        finally:
            conn.close()

    def hapus_kelas(self) -> None:
        if not self.lihat_kelas():
            return
        id_kelas = self._input_int(
            "\nMasukkan ID Kelas yang akan dihapus (0 untuk batal): ",
            "ID Kelas",
            min_val=0,
        )
        if not id_kelas:
            return

        conn = self._get_conn()
        if not conn:
            return
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT k.id_kelas, k.kode_mk, mk.nama_mk,
                           (SELECT COUNT(*) FROM krs WHERE id_kelas = k.id_kelas) AS terisi
                    FROM kelas k
                    JOIN mata_kuliah mk ON k.kode_mk = mk.kode_mk
                    WHERE k.id_kelas = %s
                    """,
                    (id_kelas,),
                )
                kls = cursor.fetchone()
                if not kls:
                    print("[!] Kelas tidak ditemukan.")
                    return

                if kls["terisi"] > 0:
                    print(
                        f"[!] Peringatan: Ada {kls['terisi']} mahasiswa terdaftar di kelas ini. "
                        "Menghapus kelas juga akan menghapus KRS dan nilai mereka."
                    )
                if not self._konfirmasi(
                    f"Yakin ingin menghapus kelas #{id_kelas} "
                    f"({kls['kode_mk']} - {kls['nama_mk']})? (y/n): "
                ):
                    print("Penghapusan dibatalkan.")
                    return

                cursor.execute("DELETE FROM kelas WHERE id_kelas = %s", (id_kelas,))
            conn.commit()
            print("[✓] Kelas berhasil dihapus.")
        except pymysql.MySQLError as error:
            conn.rollback()
            print(f"[!] Gagal menghapus kelas: {error}")
        finally:
            conn.close()

    def menu_kelola_kelas(self) -> None:
        while True:
            print("\n--- KELOLA KELAS PERKULIAHAN ---")
            print("1. Lihat Kelas")
            print("2. Tambah Kelas")
            print("3. Ubah Kelas (MK/Dosen/Kapasitas)")
            print("4. Hapus Kelas")
            print("0. Kembali")
            pilih = input("Pilih menu: ").strip()
            if pilih == "1":
                self.lihat_kelas()
            elif pilih == "2":
                self.tambah_kelas()
            elif pilih == "3":
                self.ubah_kelas()
            elif pilih == "4":
                self.hapus_kelas()
            elif pilih == "0":
                break
            else:
                print("[!] Pilihan tidak valid.")

    # ==========================================
    # 5. KELOLA JADWAL PERKULIAHAN
    # ==========================================
    def lihat_jadwal_perkuliahan(self) -> list[dict[str, Any]]:
        conn = self._get_conn()
        if not conn:
            return []
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    f"""
                    SELECT k.id_kelas, k.hari, k.jam, k.ruangan,
                           k.kode_mk, mk.nama_mk, u.nama AS nama_dosen
                    FROM kelas k
                    JOIN mata_kuliah mk ON k.kode_mk = mk.kode_mk
                    JOIN dosen d ON k.nidn_dosen = d.nidn
                    JOIN users u ON d.user_id = u.id
                    ORDER BY {URUTAN_HARI_SQL}, k.jam ASC, k.ruangan ASC
                    """
                )
                rows = cursor.fetchall()
            print("\n=== JADWAL PERKULIAHAN ===")
            if not rows:
                print("Belum ada jadwal perkuliahan.")
                return []
            print(
                f"{'ID':<4} {'Hari':<9} {'Jam':<13} {'Ruangan':<12} "
                f"{'Kode':<10} {'Mata Kuliah':<24} {'Dosen':<22}"
            )
            print("-" * 100)
            for r in rows:
                print(
                    f"{r['id_kelas']:<4} {r['hari']:<9} {r['jam']:<13} "
                    f"{r['ruangan'][:11]:<12} {r['kode_mk']:<10} "
                    f"{r['nama_mk'][:22]:<24} {r['nama_dosen'][:20]:<22}"
                )
            return rows
        except pymysql.MySQLError as error:
            print(f"[!] Gagal mengambil jadwal perkuliahan: {error}")
            return []
        finally:
            conn.close()

    def atur_jadwal_perkuliahan(self) -> None:
        if not self.lihat_kelas():
            return
        id_kelas = self._input_int(
            "\nMasukkan ID Kelas yang ingin diatur jadwalnya (0 untuk batal): ",
            "ID Kelas",
            min_val=0,
        )
        if not id_kelas:
            return

        conn = self._get_conn()
        if not conn:
            return
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT * FROM kelas WHERE id_kelas = %s",
                    (id_kelas,),
                )
                kls = cursor.fetchone()
                if not kls:
                    print("[!] Kelas tidak ditemukan.")
                    return

                print("Kosongkan input jika tidak ingin mengubah.")
                hari = self._input_hari(
                    f"Hari [{kls['hari']}]: ",
                    default=kls["hari"],
                )
                if not hari:
                    return
                jam = self._input_jam(
                    f"Jam [{kls['jam']}]: ",
                    default=kls["jam"],
                )
                if not jam:
                    return
                ruangan = self._input_teks(
                    f"Ruangan [{kls['ruangan']}]: ",
                    "Ruangan",
                    default=kls["ruangan"],
                )

                tipe_bentrok, pesan_bentrok = self._cek_bentrok_jadwal(
                    cursor,
                    hari,
                    jam,
                    ruangan,
                    kls["nidn_dosen"],
                    exclude_id_kelas=id_kelas,
                )
                if tipe_bentrok:
                    print(f"[!] Bentrok jadwal ({tipe_bentrok}): {pesan_bentrok}")
                    return

                bentrok_mhs = self._cek_bentrok_mahasiswa(cursor, id_kelas, hari, jam)
                if bentrok_mhs:
                    print(
                        f"[!] Peringatan: {len(bentrok_mhs)} jadwal mahasiswa "
                        "akan bentrok dengan kelas lain:"
                    )
                    for b in bentrok_mhs[:5]:
                        print(
                            f"    - {b['nim']} {b['nama_mhs']} bentrok dengan "
                            f"kelas #{b['id_kelas_lain']} {b['kode_mk']} ({b['jam']}, {b['ruangan']})"
                        )
                    if not self._konfirmasi("Tetap simpan jadwal ini? (y/n): "):
                        print("Perubahan jadwal dibatalkan.")
                        return

                cursor.execute(
                    """
                    UPDATE kelas SET hari = %s, jam = %s, ruangan = %s
                    WHERE id_kelas = %s
                    """,
                    (hari, jam, ruangan, id_kelas),
                )
            conn.commit()
            print("[✓] Jadwal perkuliahan berhasil diperbarui.")
        except pymysql.MySQLError as error:
            conn.rollback()
            print(f"[!] Gagal mengatur jadwal: {error}")
        finally:
            conn.close()

    def menu_kelola_jadwal(self) -> None:
        while True:
            print("\n--- KELOLA JADWAL PERKULIAHAN ---")
            print("1. Lihat Jadwal Perkuliahan")
            print("2. Atur / Ubah Jadwal Kelas")
            print("0. Kembali")
            pilih = input("Pilih menu: ").strip()
            if pilih == "1":
                self.lihat_jadwal_perkuliahan()
            elif pilih == "2":
                self.atur_jadwal_perkuliahan()
            elif pilih == "0":
                break
            else:
                print("[!] Pilihan tidak valid.")

    # ==========================================
    # 6. LIHAT DATA KRS MAHASISWA
    # ==========================================
    def _tampilkan_hasil_krs(
        self,
        where_sql: str = "",
        params: tuple[Any, ...] = (),
        judul: str = "DATA KRS MAHASISWA",
    ) -> None:
        conn = self._get_conn()
        if not conn:
            return
        try:
            with conn.cursor() as cursor:
                query = f"""
                    SELECT krs.id_krs, m.nim, um.nama AS nama_mhs,
                           k.id_kelas, mk.kode_mk, mk.nama_mk, mk.sks,
                           ud.nama AS nama_dosen, k.hari, k.jam, k.ruangan
                    FROM krs
                    JOIN mahasiswa m ON krs.nim = m.nim
                    JOIN users um ON m.user_id = um.id
                    JOIN kelas k ON krs.id_kelas = k.id_kelas
                    JOIN mata_kuliah mk ON k.kode_mk = mk.kode_mk
                    JOIN dosen d ON k.nidn_dosen = d.nidn
                    JOIN users ud ON d.user_id = ud.id
                    {where_sql}
                    ORDER BY mk.kode_mk ASC, k.id_kelas ASC, m.nim ASC
                """
                cursor.execute(query, params)
                rows = cursor.fetchall()

            print(f"\n=== {judul} ===")
            if not rows:
                print("Data KRS tidak ditemukan.")
                return

            print(
                f"{'NIM':<12} {'Mahasiswa':<20} {'Kls':<4} {'Kode':<9} "
                f"{'Mata Kuliah':<22} {'SKS':<4} {'Jadwal':<21} {'Ruang':<10}"
            )
            print("-" * 108)
            for r in rows:
                jadwal = f"{r['hari']} {r['jam']}"
                print(
                    f"{r['nim']:<12} {r['nama_mhs'][:18]:<20} {r['id_kelas']:<4} "
                    f"{r['kode_mk']:<9} {r['nama_mk'][:20]:<22} {r['sks']:<4} "
                    f"{jadwal:<21} {r['ruangan'][:9]:<10}"
                )
            total_mhs = len({r["nim"] for r in rows})
            total_sks = sum(int(r["sks"]) for r in rows)
            print("-" * 108)
            print(
                f"Total entri: {len(rows)} | Mahasiswa unik: {total_mhs} | Total SKS: {total_sks}"
            )
        except pymysql.MySQLError as error:
            print(f"[!] Gagal mengambil data KRS: {error}")
        finally:
            conn.close()

    def lihat_krs_mahasiswa(self) -> None:
        """Menu untuk melihat KRS secara keseluruhan atau berdasarkan MK/Kelas/NIM."""
        while True:
            print("\n--- LIHAT DATA KRS MAHASISWA ---")
            print("1. Lihat Semua Data KRS")
            print("2. Lihat Mahasiswa per Mata Kuliah")
            print("3. Lihat Mahasiswa per Kelas")
            print("4. Lihat KRS per Mahasiswa (NIM)")
            print("0. Kembali")
            pilih = input("Pilih menu: ").strip()

            if pilih == "1":
                self._tampilkan_hasil_krs(judul="SEMUA DATA KRS MAHASISWA")
            elif pilih == "2":
                if not self.lihat_mata_kuliah():
                    continue
                kode_mk = self._input_teks(
                    "\nMasukkan Kode MK: ",
                    "Kode MK",
                    upper=True,
                )
                if kode_mk:
                    self._tampilkan_hasil_krs(
                        where_sql="WHERE mk.kode_mk = %s",
                        params=(kode_mk,),
                        judul=f"MAHASISWA PENGAMBIL MATA KULIAH {kode_mk}",
                    )
            elif pilih == "3":
                if not self.lihat_kelas():
                    continue
                id_kelas = self._input_int(
                    "\nMasukkan ID Kelas (0 untuk batal): ",
                    "ID Kelas",
                    min_val=0,
                )
                if id_kelas:
                    self._tampilkan_hasil_krs(
                        where_sql="WHERE k.id_kelas = %s",
                        params=(id_kelas,),
                        judul=f"MAHASISWA PADA KELAS #{id_kelas}",
                    )
            elif pilih == "4":
                nim = self._input_teks("\nMasukkan NIM Mahasiswa: ", "NIM")
                if nim:
                    self._tampilkan_hasil_krs(
                        where_sql="WHERE m.nim = %s",
                        params=(nim,),
                        judul=f"KRS MAHASISWA NIM {nim}",
                    )
            elif pilih == "0":
                break
            else:
                print("[!] Pilihan tidak valid.")

    # ==========================================
    # 7. LAPORAN AKADEMIK
    # ==========================================
    def laporan_akademik(self) -> None:
        conn = self._get_conn()
        if not conn:
            return
        try:
            with conn.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) AS total FROM mahasiswa")
                total_mhs = cursor.fetchone()["total"]

                cursor.execute("SELECT COUNT(*) AS total FROM dosen")
                total_dsn = cursor.fetchone()["total"]

                cursor.execute("SELECT COUNT(*) AS total FROM mata_kuliah")
                total_mk = cursor.fetchone()["total"]

                cursor.execute("SELECT COUNT(*) AS total FROM kelas")
                total_kls = cursor.fetchone()["total"]

                cursor.execute("SELECT COUNT(*) AS total FROM krs")
                total_krs = cursor.fetchone()["total"]

                cursor.execute("SELECT COUNT(*) AS total FROM nilai")
                total_nilai = cursor.fetchone()["total"]

                cursor.execute("SELECT COUNT(DISTINCT nim) AS total FROM krs")
                mhs_sudah_krs = cursor.fetchone()["total"]

                print("\n============================================================")
                print("                    LAPORAN AKADEMIK                        ")
                print("============================================================")
                print(f"Total Mahasiswa       : {total_mhs}")
                print(f"Total Dosen           : {total_dsn}")
                print(f"Total Mata Kuliah     : {total_mk}")
                print(f"Total Kelas           : {total_kls}")
                print(f"Total Entri KRS       : {total_krs}")
                print(f"Mahasiswa Isi KRS     : {mhs_sudah_krs}/{total_mhs}")
                print(f"KRS Sudah Dinilai     : {total_nilai}/{total_krs}")

                # 1. Rekap Mahasiswa per Prodi & Angkatan
                cursor.execute(
                    """
                    SELECT prodi, angkatan, COUNT(*) AS jumlah
                    FROM mahasiswa
                    GROUP BY prodi, angkatan
                    ORDER BY prodi ASC, angkatan ASC
                    """
                )
                rekap_mhs = cursor.fetchall()
                print("\n--- Rekap Mahasiswa per Prodi & Angkatan ---")
                if rekap_mhs:
                    for r in rekap_mhs:
                        print(f"- {r['prodi']} ({r['angkatan']}): {r['jumlah']} mahasiswa")
                else:
                    print("Belum ada data mahasiswa.")

                # 2. Rekap Kelas Perkuliahan
                cursor.execute(
                    f"""
                    SELECT k.id_kelas, k.kode_mk, mk.nama_mk,
                           u.nama AS nama_dosen, k.hari, k.jam, k.ruangan,
                           k.kapasitas,
                           (SELECT COUNT(*) FROM krs WHERE id_kelas = k.id_kelas) AS terisi
                    FROM kelas k
                    JOIN mata_kuliah mk ON k.kode_mk = mk.kode_mk
                    JOIN dosen d ON k.nidn_dosen = d.nidn
                    JOIN users u ON d.user_id = u.id
                    ORDER BY {URUTAN_HARI_SQL}, k.jam ASC, k.id_kelas ASC
                    """
                )
                rekap_kelas = cursor.fetchall()
                print("\n--- Rekap Kelas Perkuliahan ---")
                if rekap_kelas:
                    print(
                        f"{'ID':<4} {'Kode':<9} {'Mata Kuliah':<22} "
                        f"{'Dosen':<20} {'Kuota':<9} {'Sisa':<5} {'Jadwal'}"
                    )
                    print("-" * 92)
                    for r in rekap_kelas:
                        sisa = r["kapasitas"] - r["terisi"]
                        kuota = f"{r['terisi']}/{r['kapasitas']}"
                        jadwal = f"{r['hari']} {r['jam']} ({r['ruangan']})"
                        print(
                            f"{r['id_kelas']:<4} {r['kode_mk']:<9} {r['nama_mk'][:20]:<22} "
                            f"{r['nama_dosen'][:18]:<20} {kuota:<9} {sisa:<5} {jadwal}"
                        )
                else:
                    print("Belum ada data kelas.")

                # 3. Rekap KRS per Mata Kuliah
                cursor.execute(
                    """
                    SELECT mk.kode_mk, mk.nama_mk, mk.sks,
                           COUNT(DISTINCT k.id_kelas) AS jml_kelas,
                           COUNT(krs.id_krs) AS jml_mhs
                    FROM mata_kuliah mk
                    LEFT JOIN kelas k ON mk.kode_mk = k.kode_mk
                    LEFT JOIN krs ON k.id_kelas = krs.id_kelas
                    GROUP BY mk.kode_mk, mk.nama_mk, mk.sks
                    ORDER BY mk.kode_mk ASC
                    """
                )
                rekap_krs = cursor.fetchall()
                print("\n--- Rekap KRS per Mata Kuliah ---")
                if rekap_krs:
                    print(
                        f"{'Kode':<10} {'Mata Kuliah':<28} {'SKS':<5} "
                        f"{'Kelas':<7} {'Pengambil':<10}"
                    )
                    print("-" * 64)
                    for r in rekap_krs:
                        print(
                            f"{r['kode_mk']:<10} {r['nama_mk'][:26]:<28} {r['sks']:<5} "
                            f"{r['jml_kelas']:<7} {r['jml_mhs']} mhs"
                        )
                else:
                    print("Belum ada data mata kuliah / KRS.")

                # 4. Rekap Distribusi Nilai Huruf
                cursor.execute(
                    """
                    SELECT nilai_huruf, COUNT(*) AS jumlah,
                           ROUND(AVG(nilai_akhir), 2) AS rata_rata
                    FROM nilai
                    GROUP BY nilai_huruf
                    ORDER BY nilai_huruf ASC
                    """
                )
                rekap_nilai = cursor.fetchall()
                print("\n--- Rekap Distribusi Nilai ---")
                if rekap_nilai:
                    for r in rekap_nilai:
                        print(
                            f"- Nilai {r['nilai_huruf']}: {r['jumlah']} mahasiswa "
                            f"(Rata-rata: {r['rata_rata']})"
                        )
                else:
                    print("Belum ada data nilai yang diinput.")

                # 5. Rata-rata Nilai per Mata Kuliah
                cursor.execute(
                    """
                    SELECT mk.kode_mk, mk.nama_mk,
                           COUNT(n.id_nilai) AS dinilai,
                           ROUND(AVG(n.nilai_akhir), 2) AS rata_rata
                    FROM mata_kuliah mk
                    JOIN kelas k ON mk.kode_mk = k.kode_mk
                    JOIN krs ON k.id_kelas = krs.id_kelas
                    JOIN nilai n ON krs.id_krs = n.id_krs
                    GROUP BY mk.kode_mk, mk.nama_mk
                    ORDER BY mk.kode_mk ASC
                    """
                )
                rekap_nilai_mk = cursor.fetchall()
                if rekap_nilai_mk:
                    print("\n--- Rata-rata Nilai per Mata Kuliah ---")
                    for r in rekap_nilai_mk:
                        print(
                            f"- {r['kode_mk']} {r['nama_mk']}: "
                            f"rata-rata {r['rata_rata']} ({r['dinilai']} mahasiswa dinilai)"
                        )

                print("============================================================")
        except pymysql.MySQLError as error:
            print(f"[!] Gagal membuat laporan akademik: {error}")
        finally:
            conn.close()

    # ==========================================
    # MENU UTAMA ADMIN / BAAK
    # ==========================================
    def menu(self) -> None:
        """Menampilkan menu utama Admin / BAAK."""
        while True:
            print(f"\n=== MENU ADMIN / BAAK ({self.nama}) ===")
            print("1. Kelola Data Mahasiswa")
            print("2. Kelola Data Dosen")
            print("3. Kelola Mata Kuliah")
            print("4. Kelola Kelas Perkuliahan")
            print("5. Kelola Jadwal Perkuliahan")
            print("6. Lihat Data KRS Mahasiswa")
            print("7. Laporan Akademik")
            print("0. Logout / Keluar")

            try:
                pilih = input("Pilih menu: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nSesi admin diakhiri.")
                self.logout()
                break

            if pilih == "1":
                self.menu_kelola_mahasiswa()
            elif pilih == "2":
                self.menu_kelola_dosen()
            elif pilih == "3":
                self.menu_kelola_mk()
            elif pilih == "4":
                self.menu_kelola_kelas()
            elif pilih == "5":
                self.menu_kelola_jadwal()
            elif pilih == "6":
                self.lihat_krs_mahasiswa()
            elif pilih == "7":
                self.laporan_akademik()
            elif pilih == "0":
                self.logout()
                break
            else:
                print("[!] Pilihan tidak valid.")

    def tampilkan_menu(self) -> None:
        """Alias agar selaras dengan spesifikasi class diagram UAS."""
        self.menu()


def menu_admin(user: Optional[Mapping[str, Any]] = None) -> None:
    """Adapter agar tetap kompatibel dengan main.py versi saat ini."""
    if not isinstance(user, Mapping):
        print("[!] Akses ditolak. Silakan login sebagai admin.")
        return
    try:
        admin = Admin(user)
    except (TypeError, ValueError) as error:
        print(f"[!] Akses ditolak: {error}")
        return
    admin.menu()


if __name__ == "__main__":
    Admin(
        {
            "id": 0,
            "username": "admin",
            "nama": "Administrator BAAK",
            "role": "admin",
        }
    ).menu()
