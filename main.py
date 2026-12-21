from config.database import get_connection, init_db
from mahasiswa import menu_mahasiswa
from admin import menu_admin


def login():
    print("\n=== LOGIN MINI SIAKAD ===")
    username = input("Username: ").strip()
    password = input("Password: ").strip()

    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute(
            "SELECT * FROM users WHERE username = %s AND password = %s",
            (username, password)
        )
        user = cursor.fetchone()
    conn.close()

    if user:
        print(f"\nLogin berhasil! Selamat datang, {user['nama']} ({user['role']}).")
        return user
    else:
        print("\nUsername atau password salah.")
        return None


def main():
    init_db()
    while True:
        print("\n=== MINI SIAKAD TIF25F ===")
        print("1. Login")
        print("0. Keluar")
        pilihan = input("Pilih menu: ").strip()

        if pilihan == "1":
            user = login()
            if user:
                if user["role"] == "admin":
                    menu_admin(user)
                elif user["role"] == "mahasiswa":
                    menu_mahasiswa(user)
                else:
                    print(f"Menu untuk role '{user['role']}' belum tersedia.")
        elif pilihan == "0":
            print("Terima kasih telah menggunakan Mini SIAKAD.")
            break
        else:
            print("Pilihan tidak valid.")


if __name__ == "__main__":
    main()