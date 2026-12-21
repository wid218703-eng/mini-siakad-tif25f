from config.database import get_connection

# Konversi nilai huruf ke bobot IPK
BOBOT_NILAI = {
    "A": 4.0,
    "B": 3.0,
    "C": 2.0,
    "D": 1.0,
    "E": 0.0
}

BATAS_MAKS_SKS = 24


def get_profil_mahasiswa(user_id):
    """Mengambil data profil mahasiswa berdasarkan user_id yang sedang login."""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT m.nim, u.nama, u.username, m.prodi, m.angkatan
                FROM mahasiswa m
                JOIN users u ON m.user_id = u.id
                WHERE m.user_id = %s
            """, (user_id,))
            return cursor.fetchone()
    finally:
        conn.close()


def tampilkan_profil(user_id):
    """1. Menampilkan profil mahasiswa."""
    profil = get_profil_mahasiswa(user_id)
    if not profil:
        print("\n[!] Data profil mahasiswa tidak ditemukan.")
        return

    print("\n=== PROFIL MAHASISWA ===")
    print(f"NIM      : {profil['nim']}")
    print(f"Nama     : {profil['nama']}")
    print(f"Username : {profil['username']}")
    print(f"Prodi    : {profil['prodi']}")
    print(f"Angkatan : {profil['angkatan']}")


def lihat_kelas_tersedia():
    """2. Melihat mata kuliah dan kelas yang tersedia beserta sisa kuota."""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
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
                    COUNT(krs.id_krs) AS terisi
                FROM kelas k
                JOIN mata_kuliah mk ON k.kode_mk = mk.kode_mk
                JOIN dosen d ON k.nidn_dosen = d.nidn
                JOIN users u ON d.user_id = u.id
                LEFT JOIN krs ON k.id_kelas = krs.id_kelas
                GROUP BY k.id_kelas
                ORDER BY mk.kode_mk, k.id_kelas
            """)
            daftar_kelas = cursor.fetchall()

        print("\n=== DAFTAR MATA KULIAH & KELAS TERSEDIA ===")
        if not daftar_kelas:
            print("Belum ada kelas yang dibuka.")
            return []

        for k in daftar_kelas:
            sisa = k["kapasitas"] - k["terisi"]
            print(
                f"ID Kelas: {k['id_kelas']} | {k['kode_mk']} - {k['nama_mk']} ({k['sks']} SKS)\n"
                f"   Dosen  : {k['nama_dosen']}\n"
                f"   Jadwal : {k['hari']}, {k['jam']} | Ruang: {k['ruangan']}\n"
                f"   Kuota  : {k['terisi']}/{k['kapasitas']} (Sisa: {sisa})"
            )
            print("-" * 55)
        return daftar_kelas
    finally:
        conn.close()


def hitung_total_sks(nim):
    """5. Menghitung total SKS yang sudah diambil mahasiswa."""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT COALESCE(SUM(mk.sks), 0) AS total_sks
                FROM krs
                JOIN kelas k ON krs.id_kelas = k.id_kelas
                JOIN mata_kuliah mk ON k.kode_mk = mk.kode_mk
                WHERE krs.nim = %s
            """, (nim,))
            result = cursor.fetchone()
            return int(result["total_sks"])
    finally:
        conn.close()


def isi_krs(nim):
    """3. Membuat fitur pengisian KRS dengan validasi kuota, duplikat, dan batas SKS."""
    daftar_kelas = lihat_kelas_tersedia()
    if not daftar_kelas:
        return

    sks_sekarang = hitung_total_sks(nim)
    print(f"Total SKS saat ini: {sks_sekarang}/{BATAS_MAKS_SKS} SKS")

    try:
        id_kelas = int(input("Masukkan ID Kelas yang ingin diambil (0 untuk batal): "))
        if id_kelas == 0:
            return
    except ValueError:
        print("[!] ID Kelas harus berupa angka.")
        return

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT k.id_kelas, k.kapasitas, mk.nama_mk, mk.sks,
                       (SELECT COUNT(*) FROM krs WHERE id_kelas = k.id_kelas) AS terisi
                FROM kelas k
                JOIN mata_kuliah mk ON k.kode_mk = mk.kode_mk
                WHERE k.id_kelas = %s
            """, (id_kelas,))
            kelas = cursor.fetchone()

            if not kelas:
                print("[!] ID Kelas tidak ditemukan.")
                return

            cursor.execute(
                "SELECT id_krs FROM krs WHERE nim = %s AND id_kelas = %s",
                (nim, id_kelas)
            )
            if cursor.fetchone():
                print("[!] Kamu sudah mengambil kelas ini.")
                return

            if kelas["terisi"] >= kelas["kapasitas"]:
                print("[!] Kuota kelas sudah penuh.")
                return

            if sks_sekarang + kelas["sks"] > BATAS_MAKS_SKS:
                print(
                    f"[!] Gagal! Mengambil '{kelas['nama_mk']}' ({kelas['sks']} SKS) "
                    f"akan melebihi batas maksimal {BATAS_MAKS_SKS} SKS."
                )
                return

            cursor.execute(
                "INSERT INTO krs (nim, id_kelas) VALUES (%s, %s)",
                (nim, id_kelas)
            )
            conn.commit()
            print(f"[✓] Berhasil mengambil kelas {kelas['nama_mk']} ({kelas['sks']} SKS)!")
    finally:
        conn.close()


def lihat_krs_diambil(nim):
    """4 & 5. Menampilkan KRS yang sudah diambil beserta total SKS."""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT krs.id_krs, mk.kode_mk, mk.nama_mk, mk.sks, u.nama AS nama_dosen
                FROM krs
                JOIN kelas k ON krs.id_kelas = k.id_kelas
                JOIN mata_kuliah mk ON k.kode_mk = mk.kode_mk
                JOIN dosen d ON k.nidn_dosen = d.nidn
                JOIN users u ON d.user_id = u.id
                WHERE krs.nim = %s
                ORDER BY mk.kode_mk
            """, (nim,))
            data_krs = cursor.fetchall()

        print("\n=== KRS YANG SUDAH DIAMBIL ===")
        if not data_krs:
            print("Belum ada mata kuliah yang diambil.")
            return

        for i, row in enumerate(data_krs, start=1):
            print(f"{i}. {row['kode_mk']} - {row['nama_mk']} ({row['sks']} SKS) | Dosen: {row['nama_dosen']}")

        total_sks = hitung_total_sks(nim)
        print("-" * 55)
        print(f"Total SKS Diambil: {total_sks} SKS")
    finally:
        conn.close()


def lihat_jadwal(nim):
    """6. Melihat jadwal perkuliahan mahasiswa."""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT k.hari, k.jam, k.ruangan, mk.kode_mk, mk.nama_mk, u.nama AS nama_dosen
                FROM krs
                JOIN kelas k ON krs.id_kelas = k.id_kelas
                JOIN mata_kuliah mk ON k.kode_mk = mk.kode_mk
                JOIN dosen d ON k.nidn_dosen = d.nidn
                JOIN users u ON d.user_id = u.id
                WHERE krs.nim = %s
                ORDER BY FIELD(k.hari, 'Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu', 'Minggu'), k.jam
            """, (nim,))
            jadwal = cursor.fetchall()

        print("\n=== JADWAL PERKULIAHAN ===")
        if not jadwal:
            print("Belum ada jadwal. Silakan isi KRS terlebih dahulu.")
            return

        for j in jadwal:
            print(
                f"{j['hari']}, {j['jam']} | Ruang: {j['ruangan']}\n"
                f"   {j['kode_mk']} - {j['nama_mk']} (Dosen: {j['nama_dosen']})"
            )
            print("-" * 55)
    finally:
        conn.close()


def lihat_nilai(nim):
    """7. Melihat detail nilai (kehadiran, tugas, UTS, UAS, nilai akhir, huruf)."""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT 
                    mk.kode_mk, mk.nama_mk, mk.sks,
                    n.kehadiran, n.tugas, n.uts, n.uas, n.nilai_akhir, n.nilai_huruf
                FROM krs
                JOIN kelas k ON krs.id_kelas = k.id_kelas
                JOIN mata_kuliah mk ON k.kode_mk = mk.kode_mk
                LEFT JOIN nilai n ON krs.id_krs = n.id_krs
                WHERE krs.nim = %s
                ORDER BY mk.kode_mk
            """, (nim,))
            daftar_nilai = cursor.fetchall()

        print("\n=== DAFTAR NILAI MAHASISWA ===")
        if not daftar_nilai:
            print("Belum ada data KRS / nilai.")
            return

        for n in daftar_nilai:
            if n["nilai_huruf"] is None:
                print(f"{n['kode_mk']} - {n['nama_mk']} ({n['sks']} SKS) -> Nilai belum diinput dosen.")
            else:
                print(
                    f"{n['kode_mk']} - {n['nama_mk']} ({n['sks']} SKS)\n"
                    f"   Hadir: {n['kehadiran']} | Tugas: {n['tugas']} | UTS: {n['uts']} | UAS: {n['uas']}\n"
                    f"   Nilai Akhir: {n['nilai_akhir']:.2f} | Huruf: {n['nilai_huruf']}"
                )
            print("-" * 55)
    finally:
        conn.close()


def tampilkan_transkrip_dan_ipk(nim):
    """8. Membuat transkrip nilai dan menghitung IPK."""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT mk.kode_mk, mk.nama_mk, mk.sks, n.nilai_huruf
                FROM krs
                JOIN kelas k ON krs.id_kelas = k.id_kelas
                JOIN mata_kuliah mk ON k.kode_mk = mk.kode_mk
                JOIN nilai n ON krs.id_krs = n.id_krs
                WHERE krs.nim = %s
                ORDER BY mk.kode_mk
            """, (nim,))
            transkrip = cursor.fetchall()

        print("\n=== TRANSKRIP NILAI & IPK ===")
        if not transkrip:
            print("Belum ada nilai yang masuk untuk dihitung ke transkrip.")
            return

        total_sks = 0
        total_bobot = 0.0

        print(f"{'Kode':<10} {'Mata Kuliah':<30} {'SKS':<5} {'Huruf':<6} {'Mutu':<6}")
        print("-" * 60)

        for t in transkrip:
            huruf = t["nilai_huruf"].upper()
            bobot = BOBOT_NILAI.get(huruf, 0.0)
            mutu = t["sks"] * bobot

            total_sks += t["sks"]
            total_bobot += mutu

            print(f"{t['kode_mk']:<10} {t['nama_mk']:<30} {t['sks']:<5} {huruf:<6} {mutu:<6.1f}")

        ipk = total_bobot / total_sks if total_sks > 0 else 0.0
        print("-" * 60)
        print(f"Total SKS Dinilai : {total_sks}")
        print(f"Total Mutu        : {total_bobot:.2f}")
        print(f"IPK               : {ipk:.2f}")
    finally:
        conn.close()


def menu_mahasiswa(user):
    """Menu utama untuk role mahasiswa. Parameter 'user' adalah dict hasil login."""
    profil = get_profil_mahasiswa(user["id"])
    if not profil:
        print("[!] Akun ini belum terdaftar di tabel mahasiswa.")
        return

    nim = profil["nim"]

    while True:
        print(f"\n=== MENU MAHASISWA ({profil['nama']} - {nim}) ===")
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
            tampilkan_profil(user["id"])
        elif pilihan == "2":
            lihat_kelas_tersedia()
        elif pilihan == "3":
            isi_krs(nim)
        elif pilihan == "4":
            lihat_krs_diambil(nim)
        elif pilihan == "5":
            lihat_jadwal(nim)
        elif pilihan == "6":
            lihat_nilai(nim)
        elif pilihan == "7":
            tampilkan_transkrip_dan_ipk(nim)
        elif pilihan == "0":
            print("Logout berhasil.")
            break
        else:
            print("[!] Pilihan tidak valid.")


if __name__ == "__main__":
    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT * FROM users WHERE username = 'mhs1'")
        dummy_user = cursor.fetchone()
    conn.close()

    if dummy_user:
        menu_mahasiswa(dummy_user)
    else:
        print("User 'mhs1' tidak ditemukan. Jalankan database.py terlebih dahulu.")