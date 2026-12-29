
"""Fitur Mahasiswa Mini SIAKAD dalam bentuk Object-Oriented Programming."""

from typing import Any, Optional

import pymysql

from config.database import get_connection
from models.pengguna import Pengguna


BOBOT_NILAI = {
    "A": 4.0,
    "B": 3.0,
    "C": 2.0,
    "D": 1.0,
    "E": 0.0,
}

BATAS_MAKS_SKS = 24


class Mahasiswa(Pengguna):
    """Mahasiswa mewarisi identitas dan perilaku dasar dari Pengguna."""

    def __init__(self, data_pengguna: dict[str, Any]) -> None:
        super().__init__(data_pengguna)

        if self.role != "mahasiswa":
            raise ValueError("Akun yang diberikan bukan akun mahasiswa.")

        self._nim: Optional[str] = None

    @property
    def nim(self) -> Optional[str]:
        """NIM disediakan sebagai properti baca-saja."""
        return self._nim

    def get_profil_mahasiswa(self) -> Optional[dict[str, Any]]:
        """Mengambil profil mahasiswa berdasarkan ID pengguna."""
        conn = get_connection()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        m.nim,
                        u.nama,
                        u.username,
                        m.prodi,
                        m.angkatan
                    FROM mahasiswa m
                    JOIN users u ON m.user_id = u.id
                    WHERE m.user_id = %s
                    LIMIT 1
                    """,
                    (self.user_id,),
                )

                profil = cursor.fetchone()

                if profil:
                    self._nim = str(profil["nim"])

                return profil

        finally:
            conn.close()

    def tampilkan_profil(self) -> None:
        """Menampilkan profil mahasiswa."""
        profil = self.get_profil_mahasiswa()

        if not profil:
            print("\n[!] Data profil mahasiswa tidak ditemukan.")
            return

        print("\n=== PROFIL MAHASISWA ===")
        print(f"NIM      : {profil['nim']}")
        print(f"Nama     : {profil['nama']}")
        print(f"Username : {profil['username']}")
        print(f"Prodi    : {profil['prodi']}")
        print(f"Angkatan : {profil['angkatan']}")

    def lihat_kelas_tersedia(self) -> list[dict[str, Any]]:
        """Menampilkan mata kuliah dan kelas beserta sisa kuota."""
        conn = get_connection()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        k.id_kelas,
                        mk.kode_mk,
                        mk.nama_mk,
                        mk.sks,
                        u.nama AS nama_dosen,
                        k.hari,
                        k.jam,
                        k.ruangan,
                        k.kapasitas,
                        COALESCE(kuota.terisi, 0) AS terisi
                    FROM kelas k
                    JOIN mata_kuliah mk
                        ON k.kode_mk = mk.kode_mk
                    JOIN dosen d
                        ON k.nidn_dosen = d.nidn
                    JOIN users u
                        ON d.user_id = u.id
                    LEFT JOIN (
                        SELECT id_kelas, COUNT(*) AS terisi
                        FROM krs
                        GROUP BY id_kelas
                    ) kuota
                        ON k.id_kelas = kuota.id_kelas
                    ORDER BY mk.kode_mk, k.id_kelas
                    """
                )

                daftar_kelas = cursor.fetchall()

            print("\n=== DAFTAR MATA KULIAH & KELAS TERSEDIA ===")

            if not daftar_kelas:
                print("Belum ada kelas yang dibuka.")
                return []

            for kelas in daftar_kelas:
                sisa = kelas["kapasitas"] - kelas["terisi"]

                print(
                    f"ID Kelas: {kelas['id_kelas']} | "
                    f"{kelas['kode_mk']} - {kelas['nama_mk']} "
                    f"({kelas['sks']} SKS)\n"
                    f"   Dosen  : {kelas['nama_dosen']}\n"
                    f"   Jadwal : {kelas['hari']}, {kelas['jam']} | "
                    f"Ruang: {kelas['ruangan']}\n"
                    f"   Kuota  : {kelas['terisi']}/{kelas['kapasitas']} "
                    f"(Sisa: {sisa})"
                )

                print("-" * 55)

            return daftar_kelas

        finally:
            conn.close()

    def hitung_total_sks(self) -> int:
        """Menghitung total SKS yang sudah diambil mahasiswa."""
        if not self._nim:
            self.get_profil_mahasiswa()

        if not self._nim:
            return 0

        conn = get_connection()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT COALESCE(SUM(mk.sks), 0) AS total_sks
                    FROM krs
                    JOIN kelas k
                        ON krs.id_kelas = k.id_kelas
                    JOIN mata_kuliah mk
                        ON k.kode_mk = mk.kode_mk
                    WHERE krs.nim = %s
                    """,
                    (self._nim,),
                )

                hasil = cursor.fetchone()

                return int(hasil["total_sks"])

        finally:
            conn.close()

    def isi_krs(self) -> None:
        """Mengisi KRS dengan validasi kelas, duplikasi, kuota, dan batas SKS."""
        if not self._nim:
            self.get_profil_mahasiswa()

        if not self._nim:
            print("[!] Profil mahasiswa tidak ditemukan.")
            return

        daftar_kelas = self.lihat_kelas_tersedia()

        if not daftar_kelas:
            return

        sks_sekarang = self.hitung_total_sks()

        print(
            f"Total SKS saat ini: "
            f"{sks_sekarang}/{BATAS_MAKS_SKS} SKS"
        )

        try:
            id_kelas = int(
                input(
                    "Masukkan ID Kelas yang ingin diambil "
                    "(0 untuk batal): "
                ).strip()
            )

        except ValueError:
            print("[!] ID Kelas harus berupa angka.")
            return

        if id_kelas == 0:
            print("Pengisian KRS dibatalkan.")
            return

        conn = get_connection()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        k.id_kelas,
                        k.kapasitas,
                        mk.nama_mk,
                        mk.sks,
                        (
                            SELECT COUNT(*)
                            FROM krs
                            WHERE id_kelas = k.id_kelas
                        ) AS terisi
                    FROM kelas k
                    JOIN mata_kuliah mk
                        ON k.kode_mk = mk.kode_mk
                    WHERE k.id_kelas = %s
                    """,
                    (id_kelas,),
                )

                kelas = cursor.fetchone()

                if not kelas:
                    print("[!] ID Kelas tidak ditemukan.")
                    return

                cursor.execute(
                    """
                    SELECT id_krs
                    FROM krs
                    WHERE nim = %s AND id_kelas = %s
                    """,
                    (self._nim, id_kelas),
                )

                if cursor.fetchone():
                    print("[!] Kamu sudah mengambil kelas ini.")
                    return

                if kelas["terisi"] >= kelas["kapasitas"]:
                    print("[!] Kuota kelas sudah penuh.")
                    return

                if sks_sekarang + kelas["sks"] > BATAS_MAKS_SKS:
                    print(
                        f"[!] Gagal! Mengambil '{kelas['nama_mk']}' "
                        f"({kelas['sks']} SKS) akan melebihi "
                        f"batas maksimal {BATAS_MAKS_SKS} SKS."
                    )
                    return

                cursor.execute(
                    """
                    INSERT INTO krs (nim, id_kelas)
                    VALUES (%s, %s)
                    """,
                    (self._nim, id_kelas),
                )

            conn.commit()

            print(
                f"[✓] Berhasil mengambil kelas "
                f"{kelas['nama_mk']} ({kelas['sks']} SKS)!"
            )

        except pymysql.MySQLError as error:
            conn.rollback()
            print(f"[!] Gagal menyimpan KRS: {error}")

        finally:
            conn.close()

    def lihat_krs_diambil(self) -> None:
        """Menampilkan daftar KRS beserta total SKS."""
        if not self._nim:
            self.get_profil_mahasiswa()

        if not self._nim:
            print("[!] Profil mahasiswa tidak ditemukan.")
            return

        conn = get_connection()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        krs.id_krs,
                        mk.kode_mk,
                        mk.nama_mk,
                        mk.sks,
                        u.nama AS nama_dosen
                    FROM krs
                    JOIN kelas k
                        ON krs.id_kelas = k.id_kelas
                    JOIN mata_kuliah mk
                        ON k.kode_mk = mk.kode_mk
                    JOIN dosen d
                        ON k.nidn_dosen = d.nidn
                    JOIN users u
                        ON d.user_id = u.id
                    WHERE krs.nim = %s
                    ORDER BY mk.kode_mk
                    """,
                    (self._nim,),
                )

                data_krs = cursor.fetchall()

            print("\n=== KRS YANG SUDAH DIAMBIL ===")

            if not data_krs:
                print("Belum ada mata kuliah yang diambil.")
                return

            for nomor, baris in enumerate(data_krs, start=1):
                print(
                    f"{nomor}. {baris['kode_mk']} - "
                    f"{baris['nama_mk']} ({baris['sks']} SKS) | "
                    f"Dosen: {baris['nama_dosen']}"
                )

            print("-" * 55)
            print(
                f"Total SKS Diambil: "
                f"{self.hitung_total_sks()} SKS"
            )

        finally:
            conn.close()

    def lihat_jadwal(self) -> None:
        """Menampilkan jadwal kuliah mahasiswa."""
        if not self._nim:
            self.get_profil_mahasiswa()

        if not self._nim:
            print("[!] Profil mahasiswa tidak ditemukan.")
            return

        conn = get_connection()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        k.hari,
                        k.jam,
                        k.ruangan,
                        mk.kode_mk,
                        mk.nama_mk,
                        u.nama AS nama_dosen
                    FROM krs
                    JOIN kelas k
                        ON krs.id_kelas = k.id_kelas
                    JOIN mata_kuliah mk
                        ON k.kode_mk = mk.kode_mk
                    JOIN dosen d
                        ON k.nidn_dosen = d.nidn
                    JOIN users u
                        ON d.user_id = u.id
                    WHERE krs.nim = %s
                    ORDER BY FIELD(
                        k.hari,
                        'Senin', 'Selasa', 'Rabu', 'Kamis',
                        'Jumat', 'Sabtu', 'Minggu'
                    ), k.jam
                    """,
                    (self._nim,),
                )

                jadwal = cursor.fetchall()

            print("\n=== JADWAL PERKULIAHAN ===")

            if not jadwal:
                print(
                    "Belum ada jadwal. "
                    "Silakan isi KRS terlebih dahulu."
                )
                return

            for baris in jadwal:
                print(
                    f"{baris['hari']}, {baris['jam']} | "
                    f"Ruang: {baris['ruangan']}\n"
                    f"   {baris['kode_mk']} - "
                    f"{baris['nama_mk']} "
                    f"(Dosen: {baris['nama_dosen']})"
                )

                print("-" * 55)

        finally:
            conn.close()

    def lihat_nilai(self) -> None:
        """Menampilkan komponen nilai mahasiswa."""
        if not self._nim:
            self.get_profil_mahasiswa()

        if not self._nim:
            print("[!] Profil mahasiswa tidak ditemukan.")
            return

        conn = get_connection()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        mk.kode_mk,
                        mk.nama_mk,
                        mk.sks,
                        n.kehadiran,
                        n.tugas,
                        n.uts,
                        n.uas,
                        n.nilai_akhir,
                        n.nilai_huruf
                    FROM krs
                    JOIN kelas k
                        ON krs.id_kelas = k.id_kelas
                    JOIN mata_kuliah mk
                        ON k.kode_mk = mk.kode_mk
                    LEFT JOIN nilai n
                        ON krs.id_krs = n.id_krs
                    WHERE krs.nim = %s
                    ORDER BY mk.kode_mk
                    """,
                    (self._nim,),
                )

                daftar_nilai = cursor.fetchall()

            print("\n=== DAFTAR NILAI MAHASISWA ===")

            if not daftar_nilai:
                print("Belum ada data KRS / nilai.")
                return

            for baris in daftar_nilai:
                if baris["nilai_huruf"] is None:
                    print(
                        f"{baris['kode_mk']} - "
                        f"{baris['nama_mk']} ({baris['sks']} SKS) "
                        "-> Nilai belum diinput dosen."
                    )

                else:
                    print(
                        f"{baris['kode_mk']} - "
                        f"{baris['nama_mk']} ({baris['sks']} SKS)\n"
                        f"   Hadir: {baris['kehadiran']} | "
                        f"Tugas: {baris['tugas']} | "
                        f"UTS: {baris['uts']} | "
                        f"UAS: {baris['uas']}\n"
                        f"   Nilai Akhir: "
                        f"{baris['nilai_akhir']:.2f} | "
                        f"Huruf: {baris['nilai_huruf']}"
                    )

                print("-" * 55)

        finally:
            conn.close()

    def tampilkan_transkrip_dan_ipk(self) -> None:
        """Menampilkan transkrip dan menghitung IPK."""
        if not self._nim:
            self.get_profil_mahasiswa()

        if not self._nim:
            print("[!] Profil mahasiswa tidak ditemukan.")
            return

        conn = get_connection()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        mk.kode_mk,
                        mk.nama_mk,
                        mk.sks,
                        n.nilai_huruf
                    FROM krs
                    JOIN kelas k
                        ON krs.id_kelas = k.id_kelas
                    JOIN mata_kuliah mk
                        ON k.kode_mk = mk.kode_mk
                    JOIN nilai n
                        ON krs.id_krs = n.id_krs
                    WHERE krs.nim = %s
                    ORDER BY mk.kode_mk
                    """,
                    (self._nim,),
                )

                transkrip = cursor.fetchall()

            print("\n=== TRANSKRIP NILAI & IPK ===")

            if not transkrip:
                print(
                    "Belum ada nilai yang masuk "
                    "untuk dihitung ke transkrip."
                )
                return

            total_sks = 0
            total_bobot = 0.0

            print(
                f"{'Kode':<10} {'Mata Kuliah':<30} "
                f"{'SKS':<5} {'Huruf':<6} {'Mutu':<6}"
            )
            print("-" * 60)

            for baris in transkrip:
                huruf = str(baris["nilai_huruf"]).upper()
                bobot = BOBOT_NILAI.get(huruf, 0.0)
                mutu = baris["sks"] * bobot

                total_sks += baris["sks"]
                total_bobot += mutu

                print(
                    f"{baris['kode_mk']:<10} "
                    f"{baris['nama_mk']:<30} "
                    f"{baris['sks']:<5} "
                    f"{huruf:<6} "
                    f"{mutu:<6.1f}"
                )

            ipk = total_bobot / total_sks if total_sks else 0.0

            print("-" * 60)
            print(f"Total SKS Dinilai : {total_sks}")
            print(f"Total Mutu        : {total_bobot:.2f}")
            print(f"IPK               : {ipk:.2f}")

        finally:
            conn.close()

    def menu(self) -> None:
        """Menampilkan menu utama mahasiswa."""
        profil = self.get_profil_mahasiswa()

        if not profil:
            print("[!] Akun ini belum terdaftar di tabel mahasiswa.")
            return

        while True:
            print(
                f"\n=== MENU MAHASISWA "
                f"({self.nama} - {self._nim}) ==="
            )
            print("1. Profil Mahasiswa")
            print("2. Lihat Mata Kuliah & Kelas Tersedia")
            print("3. Isi KRS")
            print("4. Lihat KRS Diambil & Total SKS")
            print("5. Lihat Jadwal Perkuliahan")
            print("6. Lihat Nilai")
            print("7. Transkrip Nilai & IPK")
            print("0. Logout")

            pilihan = input("Pilih menu: ").strip()

            if pilihan == "1":
                self.tampilkan_profil()

            elif pilihan == "2":
                self.lihat_kelas_tersedia()

            elif pilihan == "3":
                self.isi_krs()

            elif pilihan == "4":
                self.lihat_krs_diambil()

            elif pilihan == "5":
                self.lihat_jadwal()

            elif pilihan == "6":
                self.lihat_nilai()

            elif pilihan == "7":
                self.tampilkan_transkrip_dan_ipk()

            elif pilihan == "0":
                self.logout()
                break

            else:
                print("[!] Pilihan tidak valid.")


def menu_mahasiswa(user: dict[str, Any]) -> None:
    """Adapter agar tetap kompatibel dengan main.py versi saat ini."""
    mahasiswa = Mahasiswa(user)
    mahasiswa.menu()
