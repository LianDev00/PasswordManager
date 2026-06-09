"""
Núcleo criptográfico del gestor de contraseñas.

Diseño "zero-knowledge":
  - La contraseña maestra NUNCA se guarda en disco.
  - De ella se deriva una clave de 256 bits con Argon2id (lento a propósito,
    resistente a fuerza bruta por GPU/ASIC).
  - Esa clave cifra/descifra la bóveda con AES-256-GCM (cifrado autenticado:
    si alguien altera el archivo, el descifrado falla en vez de devolver basura).

No inventamos criptografía: usamos `argon2-cffi` y `cryptography`, ambas auditadas.
"""

import os

from argon2.low_level import Type, hash_secret_raw
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# --- Parámetros (se guardan en la bóveda para poder descifrar en el futuro) ---
KEY_LEN = 32      # 256 bits para AES-256
SALT_LEN = 16     # salt único por bóveda
NONCE_LEN = 12    # tamaño recomendado para AES-GCM

# Coste de Argon2id. Subir memory_cost/time_cost = más seguro pero más lento.
DEFAULT_TIME_COST = 3
DEFAULT_MEMORY_COST = 64 * 1024   # 64 MiB
DEFAULT_PARALLELISM = 4


def new_salt() -> bytes:
    """Genera un salt aleatorio para una bóveda nueva."""
    return os.urandom(SALT_LEN)


def derive_key(
    master_password: str,
    salt: bytes,
    *,
    time_cost: int = DEFAULT_TIME_COST,
    memory_cost: int = DEFAULT_MEMORY_COST,
    parallelism: int = DEFAULT_PARALLELISM,
) -> bytes:
    """Convierte la contraseña maestra en una clave AES de 32 bytes con Argon2id."""
    return hash_secret_raw(
        secret=master_password.encode("utf-8"),
        salt=salt,
        time_cost=time_cost,
        memory_cost=memory_cost,
        parallelism=parallelism,
        hash_len=KEY_LEN,
        type=Type.ID,  # Argon2id
    )


def encrypt(plaintext: bytes, key: bytes) -> tuple[bytes, bytes]:
    """Cifra con AES-256-GCM. Devuelve (nonce, ciphertext+tag)."""
    nonce = os.urandom(NONCE_LEN)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, None)
    return nonce, ciphertext


def decrypt(nonce: bytes, ciphertext: bytes, key: bytes) -> bytes:
    """Descifra y verifica la integridad. Lanza excepción si la clave es errónea
    o el archivo fue manipulado."""
    return AESGCM(key).decrypt(nonce, ciphertext, None)
