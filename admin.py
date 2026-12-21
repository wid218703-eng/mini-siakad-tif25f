import pymysql

# Mendukung posisi database.py baik di root maupun di dalam folder config/
try:
    from config.database import get_connection
except ImportError:
    from database import get_connection


# ==========================================
# 1. KELOLA DATA MAHASISWA (CRUD)
# ==========================================
def lihat_mahasiswa():
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT m.nim, u.nama, u.username, m.prodi, m.angkatan
                FROM mahasiswa m
                JOIN users u ON m.user_id = u.id
                ORDER BY m.nim ASC
            """)
            rows = cursor.fetchall()
            print("\n=== DAFTAR MAHASISWA ===")
            if not rows:
                print("Belum ada data mahasiswa.")
                return
            print(f"{'NIM':<15} {'Nama':<25} {'Username':<15} {'Prodi':<22} {'Angkatan':<8}")
            print("-" * 90)
            for r in rows:
                print(f"{r['nim']:<15} {r['nama']:<25} {r['username']:<15} {r['prodi']:<22} {r['angkatan']:<8}")
    finally:
        conn.close()


def tambah_mahasiswa():
    print("\n=== TAMBAH MAHASISWA ===")
    nim = input("NIM      : ").strip()
    nama = input("Nama     : ").strip()
    username = input("Username : ").strip()
    password = input("Password : ").strip()
    prodi = input("Prodi    : ").strip()
    try:
        angkatan = int(input("Angkatan : ").strip())
    except ValueError:
        print("Angkatan harus berupa angka.")
        return

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO users (username, password, nama, role) VALUES (%s, %s, %s, 'mahasiswa')",
                (username, password, nama)
            )
            user_id = cursor.lastrowid
            cursor.execute(
                "INSERT INTO mahasiswa (nim, user_id, prodi, angkatan) VALUES (%s, %s, %s, %s)",
                (nim, user_id, prodi, angkatan)
            )
        conn.commit()
        print("Data mahasiswa berhasil ditambahkan.")
    except pymysql.MySQLError as e:
        conn.rollback()
        print(f"Gagal menambahkan mahasiswa: {e}")
    finally:
        conn.close()


def ubah_mahasiswa():
    lihat_mahasiswa()
    nim = input("\nMasukkan NIM mahasiswa yang akan diubah: ").strip()
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT m.nim, m.user_id, u.nama, m.prodi, m.angkatan
                FROM mahasiswa m
                JOIN users u ON m.user_id = u.id
                WHERE m.nim = %s
            """, (nim,))
            mhs = cursor.fetchone()
            if not mhs:
                print("Mahasiswa tidak ditemukan.")
                return

            print("Kosongkan input jika tidak ingin mengubah data.")
            nama = input(f"Nama [{mhs['nama']}]: ").strip() or mhs["nama"]
            prodi = input(f"Prodi [{mhs['prodi']}]: ").strip() or mhs["prodi"]
            angkatan_in = input(f"Angkatan [{mhs['angkatan']}]: ").strip()
            angkatan = int(angkatan_in) if angkatan_in else mhs["angkatan"]

            cursor.execute("UPDATE users SET nama = %s WHERE id = %s", (nama, mhs["user_id"]))
            cursor.execute(
                "UPDATE mahasiswa SET prodi = %s, angkatan = %s WHERE nim = %s",
                (prodi, angkatan, nim)
            )
        conn.commit()
        print("Data mahasiswa berhasil diperbarui.")
    except (pymysql.MySQLError, ValueError) as e:
        conn.rollback()
        print(f"Gagal mengubah mahasiswa: {e}")
    finally:
        conn.close()


def hapus_mahasiswa():
    lihat_mahasiswa()
    nim = input("\nMasukkan NIM mahasiswa yang akan dihapus: ").strip()
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT user_id FROM mahasiswa WHERE nim = %s", (nim,))
            mhs = cursor.fetchone()
            if not mhs:
                print("Mahasiswa tidak ditemukan.")
                return
            # Menghapus user akan otomatis menghapus data mahasiswa (ON DELETE CASCADE)
            cursor.execute("DELETE FROM users WHERE id = %s", (mhs["user_id"],))
        conn.commit()
        print("Data mahasiswa dan akun loginnya berhasil dihapus.")
    except pymysql.MySQLError as e:
        conn.rollback()
        print(f"Gagal menghapus mahasiswa: {e}")
    finally:
        conn.close()


def menu_kelola_mahasiswa():
    while True:
        print("\n--- KELOLA DATA MAHASISWA ---")
        print("1. Lihat Mahasiswa")
        print("2. Tambah Mahasiswa")
        print("3. Ubah Mahasiswa")
        print("4. Hapus Mahasiswa")
        print("0. Kembali")
        pilih = input("Pilih menu: ").strip()
        if pilih == "1":
            lihat_mahasiswa()
        elif pilih == "2":
            tambah_mahasiswa()
        elif pilih == "3":
            ubah_mahasiswa()
        elif pilih == "4":
            hapus_mahasiswa()
        elif pilih == "0":
            break
        else:
            print("Pilihan tidak valid.")


# ==========================================
# 2. KELOLA DATA DOSEN (CRUD)
# ==========================================
def lihat_dosen():
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT d.nidn, u.nama, u.username, d.prodi
                FROM dosen d
                JOIN users u ON d.user_id = u.id
                ORDER BY d.nidn ASC
            """)
            rows = cursor.fetchall()
            print("\n=== DAFTAR DOSEN ===")
            if not rows:
                print("Belum ada data dosen.")
                return
            print(f"{'NIDN':<15} {'Nama':<28} {'Username':<15} {'Prodi':<25}")
            print("-" * 85)
            for r in rows:
                print(f"{r['nidn']:<15} {r['nama']:<28} {r['username']:<15} {r['prodi']:<25}")
    finally:
        conn.close()


def tambah_dosen():
    print("\n=== TAMBAH DOSEN ===")
    nidn = input("NIDN     : ").strip()
    nama = input("Nama     : ").strip()
    username = input("Username : ").strip()
    password = input("Password : ").strip()
    prodi = input("Prodi    : ").strip()

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO users (username, password, nama, role) VALUES (%s, %s, %s, 'dosen')",
                (username, password, nama)
            )
            user_id = cursor.lastrowid
            cursor.execute(
                "INSERT INTO dosen (nidn, user_id, prodi) VALUES (%s, %s, %s)",
                (nidn, user_id, prodi)
            )
        conn.commit()
        print("Data dosen berhasil ditambahkan.")
    except pymysql.MySQLError as e:
        conn.rollback()
        print(f"Gagal menambahkan dosen: {e}")
    finally:
        conn.close()


def ubah_dosen():
    lihat_dosen()
    nidn = input("\nMasukkan NIDN dosen yang akan diubah: ").strip()
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT d.nidn, d.user_id, u.nama, d.prodi
                FROM dosen d
                JOIN users u ON d.user_id = u.id
                WHERE d.nidn = %s
            """, (nidn,))
            dsn = cursor.fetchone()
            if not dsn:
                print("Dosen tidak ditemukan.")
                return

            print("Kosongkan input jika tidak ingin mengubah data.")
            nama = input(f"Nama [{dsn['nama']}]: ").strip() or dsn["nama"]
            prodi = input(f"Prodi [{dsn['prodi']}]: ").strip() or dsn["prodi"]

            cursor.execute("UPDATE users SET nama = %s WHERE id = %s", (nama, dsn["user_id"]))
            cursor.execute("UPDATE dosen SET prodi = %s WHERE nidn = %s", (prodi, nidn))
        conn.commit()
        print("Data dosen berhasil diperbarui.")
    except pymysql.MySQLError as e:
        conn.rollback()
        print(f"Gagal mengubah dosen: {e}")
    finally:
        conn.close()


def hapus_dosen():
    lihat_dosen()
    nidn = input("\nMasukkan NIDN dosen yang akan dihapus: ").strip()
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT user_id FROM dosen WHERE nidn = %s", (nidn,))
            dsn = cursor.fetchone()
            if not dsn:
                print("Dosen tidak ditemukan.")
                return
            cursor.execute("DELETE FROM users WHERE id = %s", (dsn["user_id"],))
        conn.commit()
        print("Data dosen dan akun loginnya berhasil dihapus.")
    except pymysql.MySQLError as e:
        conn.rollback()
        print(f"Gagal menghapus dosen: {e}")
    finally:
        conn.close()


def menu_kelola_dosen():
    while True:
        print("\n--- KELOLA DATA DOSEN ---")
        print("1. Lihat Dosen")
        print("2. Tambah Dosen")
        print("3. Ubah Dosen")
        print("4. Hapus Dosen")
        print("0. Kembali")
        pilih = input("Pilih menu: ").strip()
        if pilih == "1":
            lihat_dosen()
        elif pilih == "2":
            tambah_dosen()
        elif pilih == "3":
            ubah_dosen()
        elif pilih == "4":
            hapus_dosen()
        elif pilih == "0":
            break
        else:
            print("Pilihan tidak valid.")


# ==========================================
# 3. KELOLA MATA KULIAH (CRUD)
# ==========================================
def lihat_mata_kuliah():
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT kode_mk, nama_mk, sks FROM mata_kuliah ORDER BY kode_mk ASC")
            rows = cursor.fetchall()
            print("\n=== DAFTAR MATA KULIAH ===")
            if not rows:
                print("Belum ada data mata kuliah.")
                return
            print(f"{'Kode MK':<15} {'Nama Mata Kuliah':<35} {'SKS':<5}")
            print("-" * 60)
            for r in rows:
                print(f"{r['kode_mk']:<15} {r['nama_mk']:<35} {r['sks']:<5}")
    finally:
        conn.close()


def tambah_mata_kuliah():
    print("\n=== TAMBAH MATA KULIAH ===")
    kode_mk = input("Kode MK : ").strip()
    nama_mk = input("Nama MK : ").strip()
    try:
        sks = int(input("SKS     : ").strip())
    except ValueError:
        print("SKS harus berupa angka.")
        return

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO mata_kuliah (kode_mk, nama_mk, sks) VALUES (%s, %s, %s)",
                (kode_mk, nama_mk, sks)
            )
        conn.commit()
        print("Mata kuliah berhasil ditambahkan.")
    except pymysql.MySQLError as e:
        conn.rollback()
        print(f"Gagal menambahkan mata kuliah: {e}")
    finally:
        conn.close()


def ubah_mata_kuliah():
    lihat_mata_kuliah()
    kode_mk = input("\nMasukkan Kode MK yang akan diubah: ").strip()
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM mata_kuliah WHERE kode_mk = %s", (kode_mk,))
            mk = cursor.fetchone()
            if not mk:
                print("Mata kuliah tidak ditemukan.")
                return

            print("Kosongkan input jika tidak ingin mengubah data.")
            nama_mk = input(f"Nama MK [{mk['nama_mk']}]: ").strip() or mk["nama_mk"]
            sks_in = input(f"SKS [{mk['sks']}]: ").strip()
            sks = int(sks_in) if sks_in else mk["sks"]

            cursor.execute(
                "UPDATE mata_kuliah SET nama_mk = %s, sks = %s WHERE kode_mk = %s",
                (nama_mk, sks, kode_mk)
            )
        conn.commit()
        print("Mata kuliah berhasil diperbarui.")
    except (pymysql.MySQLError, ValueError) as e:
        conn.rollback()
        print(f"Gagal mengubah mata kuliah: {e}")
    finally:
        conn.close()


def hapus_mata_kuliah():
    lihat_mata_kuliah()
    kode_mk = input("\nMasukkan Kode MK yang akan dihapus: ").strip()
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM mata_kuliah WHERE kode_mk = %s", (kode_mk,))
            if cursor.rowcount == 0:
                print("Mata kuliah tidak ditemukan.")
                return
        conn.commit()
        print("Mata kuliah berhasil dihapus.")
    except pymysql.MySQLError as e:
        conn.rollback()
        print(f"Gagal menghapus mata kuliah: {e}")
    finally:
        conn.close()


def menu_kelola_mk():
    while True:
        print("\n--- KELOLA MATA KULIAH ---")
        print("1. Lihat Mata Kuliah")
        print("2. Tambah Mata Kuliah")
        print("3. Ubah Mata Kuliah")
        print("4. Hapus Mata Kuliah")
        print("0. Kembali")
        pilih = input("Pilih menu: ").strip()
        if pilih == "1":
            lihat_mata_kuliah()
        elif pilih == "2":
            tambah_mata_kuliah()
        elif pilih == "3":
            ubah_mata_kuliah()
        elif pilih == "4":
            hapus_mata_kuliah()
        elif pilih == "0":
            break
        else:
            print("Pilihan tidak valid.")


# ==========================================
# 4. KELOLA KELAS PERKULIAHAN
# ==========================================
def lihat_kelas():
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT k.id_kelas, k.kode_mk, mk.nama_mk, mk.sks,
                       u.nama AS nama_dosen, k.kapasitas, k.hari, k.jam, k.ruangan,
                       (SELECT COUNT(*) FROM krs WHERE id_kelas = k.id_kelas) AS terisi
                FROM kelas k
                JOIN mata_kuliah mk ON k.kode_mk = mk.kode_mk
                JOIN dosen d ON k.nidn_dosen = d.nidn
                JOIN users u ON d.user_id = u.id
                ORDER BY k.id_kelas ASC
            """)
            rows = cursor.fetchall()
            print("\n=== DAFTAR KELAS PERKULIAHAN ===")
            if not rows:
                print("Belum ada data kelas.")
                return
            print(f"{'ID':<4} {'Kode':<10} {'Mata Kuliah':<24} {'Dosen':<22} {'Kuota':<8} {'Hari':<10} {'Jam':<13} {'Ruangan':<12}")
            print("-" * 110)
            for r in rows:
                kuota = f"{r['terisi']}/{r['kapasitas']}"
                print(
                    f"{r['id_kelas']:<4} {r['kode_mk']:<10} {r['nama_mk'][:22]:<24} "
                    f"{r['nama_dosen'][:20]:<22} {kuota:<8} {r['hari']:<10} {r['jam']:<13} {r['ruangan']:<12}"
                )
    finally:
        conn.close()


def tambah_kelas():
    lihat_mata_kuliah()
    lihat_dosen()
    print("\n=== TAMBAH KELAS PERKULIAHAN ===")
    kode_mk = input("Kode MK    : ").strip()
    nidn = input("NIDN Dosen : ").strip()
    try:
        kapasitas = int(input("Kapasitas  : ").strip())
    except ValueError:
        print("Kapasitas harus berupa angka.")
        return
    hari = input("Hari       : ").strip()
    jam = input("Jam (cth 08:00-10:00): ").strip()
    ruangan = input("Ruangan    : ").strip()

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                INSERT INTO kelas (kode_mk, nidn_dosen, kapasitas, hari, jam, ruangan)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (kode_mk, nidn, kapasitas, hari, jam, ruangan))
        conn.commit()
        print("Kelas perkuliahan berhasil ditambahkan.")
    except pymysql.MySQLError as e:
        conn.rollback()
        print(f"Gagal menambahkan kelas (pastikan Kode MK dan NIDN valid): {e}")
    finally:
        conn.close()


def ubah_kelas():
    lihat_kelas()
    try:
        id_kelas = int(input("\nMasukkan ID Kelas yang akan diubah: ").strip())
    except ValueError:
        print("ID Kelas harus berupa angka.")
        return

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM kelas WHERE id_kelas = %s", (id_kelas,))
            kls = cursor.fetchone()
            if not kls:
                print("Kelas tidak ditemukan.")
                return

            print("Kosongkan input jika tidak ingin mengubah data.")
            kode_mk = input(f"Kode MK [{kls['kode_mk']}]: ").strip() or kls["kode_mk"]
            nidn = input(f"NIDN Dosen [{kls['nidn_dosen']}]: ").strip() or kls["nidn_dosen"]
            kap_in = input(f"Kapasitas [{kls['kapasitas']}]: ").strip()
            kapasitas = int(kap_in) if kap_in else kls["kapasitas"]

            cursor.execute("""
                UPDATE kelas
                SET kode_mk = %s, nidn_dosen = %s, kapasitas = %s
                WHERE id_kelas = %s
            """, (kode_mk, nidn, kapasitas, id_kelas))
        conn.commit()
        print("Data kelas berhasil diperbarui.")
    except (pymysql.MySQLError, ValueError) as e:
        conn.rollback()
        print(f"Gagal mengubah kelas: {e}")
    finally:
        conn.close()


def hapus_kelas():
    lihat_kelas()
    try:
        id_kelas = int(input("\nMasukkan ID Kelas yang akan dihapus: ").strip())
    except ValueError:
        print("ID Kelas harus berupa angka.")
        return

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM kelas WHERE id_kelas = %s", (id_kelas,))
            if cursor.rowcount == 0:
                print("Kelas tidak ditemukan.")
                return
        conn.commit()
        print("Kelas berhasil dihapus.")
    except pymysql.MySQLError as e:
        conn.rollback()
        print(f"Gagal menghapus kelas: {e}")
    finally:
        conn.close()


def menu_kelola_kelas():
    while True:
        print("\n--- KELOLA KELAS PERKULIAHAN ---")
        print("1. Lihat Kelas")
        print("2. Tambah Kelas")
        print("3. Ubah Kelas (MK/Dosen/Kapasitas)")
        print("4. Hapus Kelas")
        print("0. Kembali")
        pilih = input("Pilih menu: ").strip()
        if pilih == "1":
            lihat_kelas()
        elif pilih == "2":
            tambah_kelas()
        elif pilih == "3":
            ubah_kelas()
        elif pilih == "4":
            hapus_kelas()
        elif pilih == "0":
            break
        else:
            print("Pilihan tidak valid.")


# ==========================================
# 5. ATUR JADWAL PERKULIAHAN
# ==========================================
def atur_jadwal_perkuliahan():
    lihat_kelas()
    try:
        id_kelas = int(input("\nMasukkan ID Kelas yang ingin diatur jadwalnya (0 untuk batal): ").strip())
    except ValueError:
        print("ID Kelas harus berupa angka.")
        return
    if id_kelas == 0:
        return

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM kelas WHERE id_kelas = %s", (id_kelas,))
            kls = cursor.fetchone()
            if not kls:
                print("Kelas tidak ditemukan.")
                return

            print("Kosongkan input jika tidak ingin mengubah.")
            hari = input(f"Hari [{kls['hari']}]: ").strip() or kls["hari"]
            jam = input(f"Jam [{kls['jam']}]: ").strip() or kls["jam"]
            ruangan = input(f"Ruangan [{kls['ruangan']}]: ").strip() or kls["ruangan"]

            # Cek bentrok ruangan pada hari dan jam yang sama
            cursor.execute("""
                SELECT id_kelas FROM kelas
                WHERE hari = %s AND jam = %s AND ruangan = %s AND id_kelas != %s
            """, (hari, jam, ruangan, id_kelas))
            if cursor.fetchone():
                print(f"Peringatan: Ruangan {ruangan} sudah terpakai pada {hari} jam {jam}!")
                return

            cursor.execute("""
                UPDATE kelas SET hari = %s, jam = %s, ruangan = %s
                WHERE id_kelas = %s
            """, (hari, jam, ruangan, id_kelas))
        conn.commit()
        print("Jadwal perkuliahan berhasil diperbarui.")
    except pymysql.MySQLError as e:
        conn.rollback()
        print(f"Gagal mengatur jadwal: {e}")
    finally:
        conn.close()


# ==========================================
# 6. MELIHAT DATA KRS MAHASISWA
# ==========================================
def lihat_krs_mahasiswa():
    print("\n=== DATA KRS MAHASISWA ===")
    nim_filter = input("Masukkan NIM (kosongkan untuk melihat semua KRS): ").strip()

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            query = """
                SELECT krs.id_krs, m.nim, um.nama AS nama_mhs,
                       mk.kode_mk, mk.nama_mk, mk.sks,
                       ud.nama AS nama_dosen, k.hari, k.jam, k.ruangan
                FROM krs
                JOIN mahasiswa m ON krs.nim = m.nim
                JOIN users um ON m.user_id = um.id
                JOIN kelas k ON krs.id_kelas = k.id_kelas
                JOIN mata_kuliah mk ON k.kode_mk = mk.kode_mk
                JOIN dosen d ON k.nidn_dosen = d.nidn
                JOIN users ud ON d.user_id = ud.id
            """
            params = ()
            if nim_filter:
                query += " WHERE m.nim = %s"
                params = (nim_filter,)
            query += " ORDER BY m.nim ASC, mk.kode_mk ASC"

            cursor.execute(query, params)
            rows = cursor.fetchall()
            if not rows:
                print("Data KRS tidak ditemukan.")
                return

            print(f"{'NIM':<12} {'Mahasiswa':<20} {'Kode':<9} {'Mata Kuliah':<24} {'SKS':<4} {'Jadwal':<22} {'Ruang':<10}")
            print("-" * 108)
            for r in rows:
                jadwal = f"{r['hari']} {r['jam']}"
                print(
                    f"{r['nim']:<12} {r['nama_mhs'][:18]:<20} {r['kode_mk']:<9} "
                    f"{r['nama_mk'][:22]:<24} {r['sks']:<4} {jadwal:<22} {r['ruangan']:<10}"
                )
    finally:
        conn.close()


# ==========================================
# 7. MEMBUAT LAPORAN AKADEMIK
# ==========================================
def laporan_akademik():
    conn = get_connection()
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

            print("\n========================================")
            print("           LAPORAN AKADEMIK             ")
            print("========================================")
            print(f"Total Mahasiswa   : {total_mhs}")
            print(f"Total Dosen       : {total_dsn}")
            print(f"Total Mata Kuliah : {total_mk}")
            print(f"Total Kelas       : {total_kls}")
            print(f"Total Entri KRS   : {total_krs}")

            # Rekap Mahasiswa per Prodi & Angkatan
            cursor.execute("""
                SELECT prodi, angkatan, COUNT(*) AS jumlah
                FROM mahasiswa
                GROUP BY prodi, angkatan
                ORDER BY prodi, angkatan
            """)
            rekap_mhs = cursor.fetchall()
            print("\n--- Rekap Mahasiswa per Prodi & Angkatan ---")
            if rekap_mhs:
                for r in rekap_mhs:
                    print(f"- {r['prodi']} ({r['angkatan']}): {r['jumlah']} mahasiswa")
            else:
                print("Belum ada data mahasiswa.")

            # Rekap Distribusi Nilai Huruf
            cursor.execute("""
                SELECT nilai_huruf, COUNT(*) AS jumlah, ROUND(AVG(nilai_akhir), 2) AS rata_rata
                FROM nilai
                GROUP BY nilai_huruf
                ORDER BY nilai_huruf ASC
            """)
            rekap_nilai = cursor.fetchall()
            print("\n--- Rekap Distribusi Nilai ---")
            if rekap_nilai:
                for r in rekap_nilai:
                    print(f"- Nilai {r['nilai_huruf']}: {r['jumlah']} mahasiswa (Rata-rata: {r['rata_rata']})")
            else:
                print("Belum ada data nilai yang diinput.")
            print("========================================")
    finally:
        conn.close()


# ==========================================
# MENU UTAMA ADMIN / BAAK
# ==========================================
def menu_admin(user=None):
    nama_admin = user["nama"] if user else "Administrator BAAK"
    while True:
        print(f"\n=== MENU ADMIN / BAAK ({nama_admin}) ===")
        print("1. Kelola Data Mahasiswa (CRUD)")
        print("2. Kelola Data Dosen (CRUD)")
        print("3. Kelola Mata Kuliah (CRUD)")
        print("4. Kelola Kelas Perkuliahan")
        print("5. Atur Jadwal Perkuliahan")
        print("6. Lihat Data KRS Mahasiswa")
        print("7. Laporan Akademik")
        print("0. Logout / Keluar")

        pilih = input("Pilih menu: ").strip()
        if pilih == "1":
            menu_kelola_mahasiswa()
        elif pilih == "2":
            menu_kelola_dosen()
        elif pilih == "3":
            menu_kelola_mk()
        elif pilih == "4":
            menu_kelola_kelas()
        elif pilih == "5":
            atur_jadwal_perkuliahan()
        elif pilih == "6":
            lihat_krs_mahasiswa()
        elif pilih == "7":
            laporan_akademik()
        elif pilih == "0":
            print("Logout berhasil.")
            break
        else:
            print("Pilihan tidak valid.")


if __name__ == "__main__":
    menu_admin()