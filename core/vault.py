"""
La bóveda: carga, guarda y gestiona las entradas cifradas.

Formato del archivo en disco (JSON legible, pero el contenido sensible va cifrado):

    {
      "version": 1,
      "kdf": { "algo": "argon2id", "salt": "<b64>",
               "time_cost": 3, "memory_cost": 65536, "parallelism": 4 },
      "nonce": "<b64>",
      "ciphertext": "<b64>"     <- aquí viven las entradas, cifradas con AES-256-GCM
    }

`salt` y `nonce` no son secretos (por eso van en claro). El secreto es la clave,
que solo existe en memoria mientras la bóveda está desbloqueada.
"""

import base64
import json
import os
import time
import uuid

from . import crypto

VERSION = 1


class VaultError(Exception):
    pass


class InvalidMasterPassword(VaultError):
    """La contraseña maestra es incorrecta o el archivo fue manipulado."""


def _b64e(b: bytes) -> str:
    return base64.b64encode(b).decode("ascii")


def _b64d(s: str) -> bytes:
    return base64.b64decode(s.encode("ascii"))


class Vault:
    def __init__(self, path: str):
        self.path = path
        self._key: bytes | None = None
        self._kdf: dict | None = None
        self.entries: list[dict] = []

    # ------------------------------------------------------------------ estado
    @property
    def is_open(self) -> bool:
        return self._key is not None

    @staticmethod
    def exists(path: str) -> bool:
        return os.path.exists(path)

    def lock(self) -> None:
        """Olvida la clave y las entradas en claro de la memoria."""
        self._key = None
        self.entries = []

    # ------------------------------------------------------------- crear/abrir
    def create(self, master_password: str) -> None:
        """Crea una bóveda nueva con esta contraseña maestra."""
        salt = crypto.new_salt()
        self._kdf = {
            "algo": "argon2id",
            "salt": _b64e(salt),
            "time_cost": crypto.DEFAULT_TIME_COST,
            "memory_cost": crypto.DEFAULT_MEMORY_COST,
            "parallelism": crypto.DEFAULT_PARALLELISM,
        }
        self._key = crypto.derive_key(
            master_password,
            salt,
            time_cost=self._kdf["time_cost"],
            memory_cost=self._kdf["memory_cost"],
            parallelism=self._kdf["parallelism"],
        )
        self.entries = []
        self.save()

    def unlock(self, master_password: str) -> None:
        """Abre una bóveda existente. Lanza InvalidMasterPassword si falla."""
        with open(self.path, "r", encoding="utf-8") as f:
            data = json.load(f)

        kdf = data["kdf"]
        salt = _b64d(kdf["salt"])
        key = crypto.derive_key(
            master_password,
            salt,
            time_cost=kdf["time_cost"],
            memory_cost=kdf["memory_cost"],
            parallelism=kdf["parallelism"],
        )

        try:
            plaintext = crypto.decrypt(_b64d(data["nonce"]), _b64d(data["ciphertext"]), key)
        except Exception as exc:  # InvalidTag u otros -> clave errónea / archivo alterado
            raise InvalidMasterPassword(
                "Contraseña maestra incorrecta o archivo dañado."
            ) from exc

        payload = json.loads(plaintext.decode("utf-8"))
        self.entries = payload.get("entries", [])
        self._kdf = kdf
        self._key = key

    # --------------------------------------------------------------- persistir
    def save(self) -> None:
        """Cifra todo y escribe el archivo de forma atómica."""
        if self._key is None or self._kdf is None:
            raise VaultError("La bóveda está bloqueada; no se puede guardar.")

        plaintext = json.dumps({"entries": self.entries}, ensure_ascii=False).encode("utf-8")
        nonce, ciphertext = crypto.encrypt(plaintext, self._key)

        data = {
            "version": VERSION,
            "kdf": self._kdf,
            "nonce": _b64e(nonce),
            "ciphertext": _b64e(ciphertext),
        }

        # Escritura atómica: primero a un temporal, luego reemplazo. Así un corte
        # de luz a mitad de guardado no corrompe la bóveda existente.
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.path)

    def change_master_password(self, new_password: str) -> None:
        """Re-deriva la clave con un salt nuevo y vuelve a cifrar todo."""
        if not self.is_open:
            raise VaultError("Desbloquea la bóveda antes de cambiar la contraseña.")
        salt = crypto.new_salt()
        self._kdf["salt"] = _b64e(salt)
        self._key = crypto.derive_key(
            new_password,
            salt,
            time_cost=self._kdf["time_cost"],
            memory_cost=self._kdf["memory_cost"],
            parallelism=self._kdf["parallelism"],
        )
        self.save()

    # ----------------------------------------------------------------- entradas
    def add_entry(self, title, username="", password="", url="", notes="") -> dict:
        now = time.time()
        entry = {
            "id": uuid.uuid4().hex,
            "title": title,
            "username": username,
            "password": password,
            "url": url,
            "notes": notes,
            "created": now,
            "modified": now,
        }
        self.entries.append(entry)
        self.save()
        return entry

    def update_entry(self, entry_id, **fields) -> None:
        entry = self.get_entry(entry_id)
        if entry is None:
            raise VaultError("Entrada no encontrada.")
        for key in ("title", "username", "password", "url", "notes"):
            if key in fields:
                entry[key] = fields[key]
        entry["modified"] = time.time()
        self.save()

    def delete_entry(self, entry_id) -> None:
        self.entries = [e for e in self.entries if e["id"] != entry_id]
        self.save()

    def get_entry(self, entry_id) -> dict | None:
        return next((e for e in self.entries if e["id"] == entry_id), None)

    def search(self, query: str) -> list[dict]:
        q = query.strip().lower()
        items = sorted(self.entries, key=lambda e: e["title"].lower())
        if not q:
            return items
        return [
            e for e in items
            if q in e["title"].lower()
            or q in e["username"].lower()
            or q in e["url"].lower()
        ]
