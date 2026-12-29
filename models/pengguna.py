
from typing import Any, Mapping

class Pengguna:
    """Class induk untuk Admin, Dosen, dan Mahasiswa."""

    def __init__(self, data_pengguna: Mapping[str, Any]) -> None:
        if not isinstance(data_pengguna, Mapping):
            raise TypeError("Data pengguna harus berupa dictionary.")

        kolom_wajib = ("id", "username", "nama", "role")

        for kolom in kolom_wajib:
            if kolom not in data_pengguna:
                raise ValueError(
                    f"Data pengguna tidak memiliki kolom {kolom}."
                )

        self._user_id = data_pengguna["id"]
        self._username = str(data_pengguna["username"])
        self._nama = str(data_pengguna["nama"])
        self._role = str(data_pengguna["role"])

    @property
    def user_id(self):
        return self._user_id

    @property
    def username(self):
        return self._username

    @property
    def nama(self):
        return self._nama

    @property
    def role(self):
        return self._role

    def logout(self):
        print(f"Logout berhasil. Sampai jumpa, {self.nama}.")