# 🔐 Gestor de Contraseñas

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Plataforma-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)
![Cifrado](https://img.shields.io/badge/Cifrado-AES--256--GCM-green)
![KDF](https://img.shields.io/badge/KDF-Argon2id-blueviolet)
![Licencia](https://img.shields.io/badge/Licencia-MIT-yellow)

Gestor de contraseñas **personal, de escritorio y 100% local**. Tus datos nunca
salen de tu equipo y se guardan cifrados con criptografía estándar de la industria.

Construido en Python con una arquitectura *zero-knowledge*: la contraseña maestra
nunca se almacena, y sin ella la bóveda es indescifrable.

---

## Tabla de contenidos

- [Características](#características)
- [Modelo de seguridad](#modelo-de-seguridad)
- [Instalación y uso](#instalación-y-uso)
- [Ejecutable para Windows](#ejecutable-para-windows)
- [Estructura](#estructura)
- [Conceptos que demuestra este proyecto](#conceptos-que-demuestra-este-proyecto)
- [Licencia](#licencia)

---

## Características

- Cifrado **AES-256-GCM** (cifrado autenticado: detecta manipulaciones).
- Derivación de clave con **Argon2id**, el algoritmo ganador del Password Hashing Competition.
- Bóveda en un **único archivo local** (fácil de respaldar), fuera del repositorio.
- **Generador** de contraseñas fuertes (módulo `secrets`, criptográficamente seguro).
- Copia al portapapeles con **borrado automático** a los 20 s.
- ⏱ **Auto-bloqueo** tras 5 minutos de inactividad.
- Interfaz moderna con **CustomTkinter** (tema oscuro).

---

## Modelo de seguridad

```
  Contraseña maestra
         │
         ▼
   ┌───────────┐   salt (aleatorio, único por bóveda)
   │ Argon2id  │◄──────────────────────────────────────┐
   └───────────┘                                        │
         │ clave de 256 bits (solo en memoria)          │
         ▼                                               │
   ┌───────────┐   nonce (aleatorio por guardado)       │
   │ AES-256   │◄──────────────────────────────────┐    │
   │   GCM     │                                    │    │
   └───────────┘                                    │    │
         │                                          │    │
         ▼                                          │    │
   vault.dat  ──►  { version, kdf{salt,…}, nonce, ciphertext }
                                          ▲         ▲
                          (no son secretos; viajan en claro)
```

**Principios clave:**

1. La contraseña maestra **no se guarda en ningún lado**. Si la olvidas, no hay recuperación (por diseño).
2. `salt` y `nonce` no son secretos: solo garantizan que cada cifrado sea único.
3. AES-GCM **autentica** el contenido: si alguien edita el archivo, el descifrado falla en vez de devolver datos corruptos.
4. La clave solo existe en RAM mientras la bóveda está desbloqueada; al bloquear, se borra.

> **Aviso honesto para el portafolio:** este proyecto demuestra criptografía
> correcta a nivel de aplicación, pero un gestor "de producción" añadiría protección
> de memoria, bloqueo de volcados, auditoría y revisión profesional. Úsalo para tus
> contraseñas con criterio y haz copias de seguridad del archivo de bóveda.

---

## Instalación y uso

```bash
# 1. Clonar el repositorio
git clone https://github.com/<tu-usuario>/PasswordManager.git
cd PasswordManager

# 2. (Recomendado) crear un entorno virtual
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate       # macOS/Linux

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Ejecutar
python main.py
```

La primera vez te pedirá **crear** una contraseña maestra. Las siguientes, solo desbloquear.

En Windows también puedes lanzar la aplicación con doble clic en **`Iniciar.bat`**.

---

## Ejecutable para Windows

¿No quieres instalar Python? Puedes generar un ejecutable **standalone** y portable
con [PyInstaller](https://pyinstaller.org/):

```bash
pip install pyinstaller
pyinstaller "Gestor de Contraseñas.spec"
```

El binario quedará en `dist/Gestor de Contraseñas.exe` (~32 MB). Puedes copiarlo a
cualquier carpeta o crear un acceso directo en el escritorio.

> El ejecutable **no incluye** ninguna bóveda: tus contraseñas siguen guardándose
> de forma cifrada en tu carpeta de usuario.

---

## Estructura

```
PasswordManager/
├── core/
│   ├── crypto.py       # derivación de clave (Argon2id) + cifrado (AES-GCM)
│   ├── vault.py        # cargar/guardar/buscar entradas, escritura atómica
│   └── generator.py    # generador de contraseñas seguras
├── ui/
│   └── app.py          # interfaz CustomTkinter
├── main.py             # punto de entrada
├── Iniciar.bat         # lanzador para Windows (doble clic)
├── requirements.txt
└── README.md
```

La bóveda se guarda en `~/.password_manager/vault.dat` (en tu carpeta de usuario),
**fuera** del proyecto, para que puedas publicar el código sin exponer tus datos.

---

## Conceptos que demuestra este proyecto

- Criptografía aplicada (KDF, cifrado autenticado, salt/nonce).
- Diseño *zero-knowledge*.
- Separación de responsabilidades (núcleo vs. interfaz).
- Persistencia segura (escritura atómica para evitar corrupción).
- UX de seguridad (auto-bloqueo, borrado de portapapeles).

---

## Licencia

Distribuido bajo la licencia **MIT**. Consulta el archivo [`LICENSE`](LICENSE) para más detalles.

---

> ⚠️ **Descargo de responsabilidad:** software educativo y de portafolio, ofrecido
> "tal cual", sin garantías. El autor no se responsabiliza de pérdidas de datos.
> Haz copias de seguridad periódicas de tu archivo de bóveda.
