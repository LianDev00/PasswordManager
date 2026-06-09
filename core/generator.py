"""
Generador de contraseñas fuertes.

Usa `secrets`, el módulo de Python diseñado para criptografía (a diferencia de
`random`, que es predecible y NO debe usarse para contraseñas).
"""

import secrets
import string

# Caracteres ambiguos que se confunden visualmente (O/0, l/1/I, etc.)
AMBIGUOUS = "O0oIl1|`'\";:.,"


def generate(
    length: int = 16,
    *,
    use_upper: bool = True,
    use_lower: bool = True,
    use_digits: bool = True,
    use_symbols: bool = True,
    avoid_ambiguous: bool = True,
) -> str:
    """Genera una contraseña aleatoria que incluye al menos un carácter de cada
    grupo seleccionado."""
    groups = []
    if use_lower:
        groups.append(string.ascii_lowercase)
    if use_upper:
        groups.append(string.ascii_uppercase)
    if use_digits:
        groups.append(string.digits)
    if use_symbols:
        groups.append("!@#$%^&*()-_=+[]{}<>?/")

    if not groups:
        raise ValueError("Selecciona al menos un tipo de carácter.")

    if avoid_ambiguous:
        groups = [
            cleaned
            for g in groups
            if (cleaned := "".join(c for c in g if c not in AMBIGUOUS))
        ]

    pool = "".join(groups)
    if length < len(groups):
        length = len(groups)  # garantiza espacio para un carácter de cada grupo

    # Un carácter obligatorio de cada grupo + el resto del pool completo.
    chars = [secrets.choice(g) for g in groups]
    chars += [secrets.choice(pool) for _ in range(length - len(groups))]

    # Barajado criptográficamente seguro (Fisher–Yates con secrets).
    for i in range(len(chars) - 1, 0, -1):
        j = secrets.randbelow(i + 1)
        chars[i], chars[j] = chars[j], chars[i]

    return "".join(chars)


def strength_label(password: str) -> str:
    """Estimación simple de fortaleza para mostrar en la UI."""
    score = 0
    if len(password) >= 12:
        score += 1
    if len(password) >= 16:
        score += 1
    if any(c.islower() for c in password) and any(c.isupper() for c in password):
        score += 1
    if any(c.isdigit() for c in password):
        score += 1
    if any(not c.isalnum() for c in password):
        score += 1

    return {0: "Muy débil", 1: "Débil", 2: "Aceptable", 3: "Buena", 4: "Fuerte"}.get(
        min(score, 5), "Muy fuerte"
    )
