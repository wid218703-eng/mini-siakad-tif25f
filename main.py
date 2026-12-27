from config.database import get_connection, init_db
from mahasiswa import menu_mahasiswa
from admin import menu_admin


import math
import time

MAX_ATTEMPTS = 3
BASE_LOCK_SECONDS = 30
MAX_LOCK_SECONDS = 600  # opsional: batas atas 10 menit (set None jika tanpa batas)

# {username: {"attempts": 0, "lock_count": 0, "locked_until": 0.0}}
login_state = {}


def hitung_durasi_lock(lock_count: int) -> int:
    durasi = BASE_LOCK_SECONDS * (2 ** (lock_count - 1))
    if MAX_LOCK_SECONDS is not None:
        return min(durasi, MAX_LOCK_SECONDS)
    return durasi


def get_user_from_db(username: str, password: str):
    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute(
            "SELECT * FROM users WHERE username = %s AND password = %s",
            (username, password)
        )
        user = cursor.fetchone()
    conn.close()
    return user


def verify_password(username: str, password: str, verify_fn):
    now = time.monotonic()
    state = login_state.setdefault(
        username, {"attempts": 0, "lock_count": 0, "locked_until": 0.0}
    )

    # 1. Masih dalam masa tunggu
    if now < state["locked_until"]:
        sisa = math.ceil(state["locked_until"] - now)
        return None, f"Terlalu banyak percobaan gagal. Coba lagi dalam {sisa} detik."

    # 2. Cek ke database
    user = verify_fn(username, password)
    if user:
        state["attempts"] = 0
        state["lock_count"] = 0
        state["locked_until"] = 0.0
        return user, f"Login berhasil! Selamat datang, {user['nama']} ({user['role']})."

    # 3. Salah password
    state["attempts"] += 1
    if state["attempts"] >= MAX_ATTEMPTS:
        state["lock_count"] += 1
        durasi = hitung_durasi_lock(state["lock_count"])
        state["locked_until"] = now + durasi
        state["attempts"] = 0
        return None, (
            f"Salah {MAX_ATTEMPTS} kali. Akun dikunci selama {durasi} detik "
            f"(pelanggaran ke-{state['lock_count']})."
        )

    sisa_kesempatan = MAX_ATTEMPTS - state["attempts"]
    return None, f"Username atau password salah. Sisa percobaan: {sisa_kesempatan} kali."