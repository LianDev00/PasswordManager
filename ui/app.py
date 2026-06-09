"""
Interfaz gráfica del gestor de contraseñas (CustomTkinter).

Pantallas:
  - Bloqueo: crear bóveda nueva o desbloquear la existente.
  - Principal: lista de entradas + panel de detalle, con búsqueda.

Seguridad de la UI:
  - Auto-bloqueo tras inactividad (la clave se borra de memoria).
  - El portapapeles se limpia automáticamente unos segundos después de copiar.
"""

import os
import time

import customtkinter as ctk

from core.generator import generate, strength_label
from core.vault import InvalidMasterPassword, Vault

# Dónde vive la bóveda: en la carpeta del usuario, NO dentro del proyecto
# (así puedes subir el código a tu portafolio sin exponer tus contraseñas).
VAULT_DIR = os.path.join(os.path.expanduser("~"), ".password_manager")
VAULT_PATH = os.path.join(VAULT_DIR, "vault.dat")

AUTO_LOCK_SECONDS = 5 * 60     # bloquear tras 5 min de inactividad
CLIPBOARD_CLEAR_SECONDS = 20   # limpiar portapapeles tras copiar

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class PasswordManagerApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Gestor de Contraseñas")
        self.geometry("900x560")
        self.minsize(760, 480)

        os.makedirs(VAULT_DIR, exist_ok=True)
        self.vault = Vault(VAULT_PATH)
        self.selected_id: str | None = None
        self._last_activity = time.time()
        self._clip_token = 0  # identifica la última copia para el borrado seguro

        # Rastrea actividad del usuario para el auto-bloqueo.
        for ev in ("<Key>", "<Button>", "<Motion>"):
            self.bind_all(ev, self._mark_activity)
        self._poll_auto_lock()

        self._show_lock_screen()

    # ===================================================== utilidades generales
    def _mark_activity(self, _event=None):
        self._last_activity = time.time()

    def _poll_auto_lock(self):
        if self.vault.is_open and time.time() - self._last_activity > AUTO_LOCK_SECONDS:
            self._do_lock()
        self.after(2000, self._poll_auto_lock)

    def _clear_window(self):
        for widget in self.winfo_children():
            widget.destroy()

    def copy_to_clipboard(self, value: str):
        """Copia y programa el borrado automático del portapapeles."""
        self.clipboard_clear()
        self.clipboard_append(value)
        self._clip_token += 1
        token = self._clip_token
        self.after(CLIPBOARD_CLEAR_SECONDS * 1000, lambda: self._clear_clipboard(token, value))

    def _clear_clipboard(self, token: int, original: str):
        # Solo borra si no se ha copiado otra cosa entretanto.
        if token != self._clip_token:
            return
        try:
            if self.clipboard_get() == original:
                self.clipboard_clear()
        except Exception:
            pass

    # ============================================================ pantalla bloqueo
    def _show_lock_screen(self):
        self._clear_window()
        self.vault.lock()
        self.selected_id = None

        is_new = not Vault.exists(VAULT_PATH)

        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(frame, text="🔐", font=ctk.CTkFont(size=48)).pack(pady=(0, 4))
        ctk.CTkLabel(
            frame,
            text="Crear bóveda" if is_new else "Desbloquear bóveda",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(pady=(0, 2))

        subtitle = (
            "Elige una contraseña maestra fuerte.\nNo se puede recuperar si la olvidas."
            if is_new
            else "Introduce tu contraseña maestra."
        )
        ctk.CTkLabel(frame, text=subtitle, text_color="gray70", justify="center").pack(pady=(0, 16))

        pw = ctk.CTkEntry(frame, placeholder_text="Contraseña maestra", show="•", width=320)
        pw.pack(pady=6)
        pw.focus()

        pw2 = None
        if is_new:
            pw2 = ctk.CTkEntry(frame, placeholder_text="Repetir contraseña", show="•", width=320)
            pw2.pack(pady=6)

        error = ctk.CTkLabel(frame, text="", text_color="#ff6b6b")
        error.pack(pady=(6, 0))

        def submit(_event=None):
            master = pw.get()
            if not master:
                error.configure(text="Escribe una contraseña.")
                return
            if is_new:
                if len(master) < 8:
                    error.configure(text="Usa al menos 8 caracteres.")
                    return
                if master != pw2.get():
                    error.configure(text="Las contraseñas no coinciden.")
                    return
                self.vault.create(master)
                self._show_main_screen()
            else:
                error.configure(text="Descifrando…")
                self.update_idletasks()
                try:
                    self.vault.unlock(master)
                except InvalidMasterPassword:
                    error.configure(text="Contraseña incorrecta.")
                    pw.delete(0, "end")
                    return
                self._show_main_screen()

        btn = ctk.CTkButton(
            frame, text="Crear" if is_new else "Desbloquear", width=320, command=submit
        )
        btn.pack(pady=14)
        self.bind("<Return>", submit)

    # ============================================================ pantalla principal
    def _show_main_screen(self):
        self._clear_window()
        self.unbind("<Return>")
        self._mark_activity()

        # Barra superior --------------------------------------------------------
        top = ctk.CTkFrame(self, height=56)
        top.pack(fill="x", padx=12, pady=(12, 6))

        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._refresh_list())
        search = ctk.CTkEntry(
            top, placeholder_text="🔎 Buscar…", textvariable=self.search_var, width=240
        )
        search.pack(side="left", padx=10, pady=10)

        ctk.CTkButton(top, text="＋ Nueva", width=90, command=self._new_entry).pack(
            side="left", padx=4, pady=10
        )
        ctk.CTkButton(
            top, text="🎲 Generar", width=100, command=self._open_generator,
            fg_color="gray30", hover_color="gray25",
        ).pack(side="left", padx=4, pady=10)
        ctk.CTkButton(
            top, text="🔒 Bloquear", width=100, command=self._do_lock,
            fg_color="gray30", hover_color="gray25",
        ).pack(side="right", padx=10, pady=10)

        # Cuerpo: lista (izq) + detalle (der) ----------------------------------
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        self.list_frame = ctk.CTkScrollableFrame(body, width=280, label_text="Entradas")
        self.list_frame.pack(side="left", fill="y", padx=(0, 8))

        self.detail_frame = ctk.CTkFrame(body)
        self.detail_frame.pack(side="left", fill="both", expand=True)

        self._refresh_list()
        self._show_detail(None)

    def _refresh_list(self):
        for w in self.list_frame.winfo_children():
            w.destroy()

        query = self.search_var.get() if hasattr(self, "search_var") else ""
        results = self.vault.search(query)

        if not results:
            ctk.CTkLabel(
                self.list_frame, text="Sin entradas.", text_color="gray60"
            ).pack(pady=20)
            return

        for entry in results:
            selected = entry["id"] == self.selected_id
            btn = ctk.CTkButton(
                self.list_frame,
                text=f"  {entry['title']}\n  {entry['username']}",
                anchor="w",
                height=46,
                fg_color="#1f6aa5" if selected else "transparent",
                hover_color="gray25",
                command=lambda e=entry: self._show_detail(e["id"]),
            )
            btn.pack(fill="x", pady=2)

    def _show_detail(self, entry_id):
        self.selected_id = entry_id
        for w in self.detail_frame.winfo_children():
            w.destroy()

        if entry_id is None:
            ctk.CTkLabel(
                self.detail_frame,
                text="Selecciona una entrada\no crea una nueva.",
                text_color="gray60",
                font=ctk.CTkFont(size=15),
            ).place(relx=0.5, rely=0.5, anchor="center")
            return

        entry = self.vault.get_entry(entry_id)
        if entry is None:
            return

        pad = {"padx": 20, "anchor": "w"}
        ctk.CTkLabel(
            self.detail_frame, text=entry["title"],
            font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(pady=(20, 12), **pad)

        self._detail_field("Usuario", entry["username"])
        self._detail_field("Contraseña", entry["password"], secret=True)
        self._detail_field("URL", entry["url"])
        if entry["notes"]:
            self._detail_field("Notas", entry["notes"], multiline=True)

        actions = ctk.CTkFrame(self.detail_frame, fg_color="transparent")
        actions.pack(side="bottom", fill="x", padx=20, pady=16)
        ctk.CTkButton(actions, text="Editar", command=lambda: self._edit_entry(entry_id)).pack(
            side="left", padx=(0, 8)
        )
        ctk.CTkButton(
            actions, text="Eliminar", fg_color="#a33", hover_color="#822",
            command=lambda: self._delete_entry(entry_id),
        ).pack(side="left")

    def _detail_field(self, label, value, *, secret=False, multiline=False):
        if not value:
            return
        row = ctk.CTkFrame(self.detail_frame, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=4)

        ctk.CTkLabel(row, text=label, width=90, anchor="w", text_color="gray60").pack(side="left")

        shown = ctk.StringVar(value="••••••••••" if secret else value)
        val_lbl = ctk.CTkLabel(row, textvariable=shown, anchor="w", justify="left")
        val_lbl.pack(side="left", fill="x", expand=True)

        if secret:
            visible = {"on": False}

            def toggle():
                visible["on"] = not visible["on"]
                shown.set(value if visible["on"] else "••••••••••")
                eye.configure(text="🙈" if visible["on"] else "👁")

            eye = ctk.CTkButton(row, text="👁", width=34, command=toggle,
                                fg_color="gray30", hover_color="gray25")
            eye.pack(side="right", padx=4)

        ctk.CTkButton(
            row, text="Copiar", width=64, fg_color="gray30", hover_color="gray25",
            command=lambda: self.copy_to_clipboard(value),
        ).pack(side="right", padx=4)

    # ===================================================== acciones sobre entradas
    def _new_entry(self):
        EntryDialog(self, on_save=self._save_new)

    def _save_new(self, data):
        entry = self.vault.add_entry(**data)
        self._refresh_list()
        self._show_detail(entry["id"])

    def _edit_entry(self, entry_id):
        entry = self.vault.get_entry(entry_id)
        EntryDialog(self, entry=entry, on_save=lambda data: self._save_edit(entry_id, data))

    def _save_edit(self, entry_id, data):
        self.vault.update_entry(entry_id, **data)
        self._refresh_list()
        self._show_detail(entry_id)

    def _delete_entry(self, entry_id):
        dlg = ConfirmDialog(
            self, "¿Eliminar esta entrada?", "Esta acción no se puede deshacer.",
            on_yes=lambda: self._do_delete(entry_id),
        )
        dlg.focus()

    def _do_delete(self, entry_id):
        self.vault.delete_entry(entry_id)
        self.selected_id = None
        self._refresh_list()
        self._show_detail(None)

    def _open_generator(self):
        GeneratorDialog(self)

    def _do_lock(self):
        self._show_lock_screen()


# ============================================================ diálogos auxiliares
class EntryDialog(ctk.CTkToplevel):
    """Diálogo para crear o editar una entrada."""

    def __init__(self, master, *, entry=None, on_save):
        super().__init__(master)
        self.on_save = on_save
        self.title("Editar entrada" if entry else "Nueva entrada")
        self.geometry("420x520")
        self.transient(master)
        self.grab_set()

        entry = entry or {}
        self.fields = {}
        specs = [
            ("title", "Título *"),
            ("username", "Usuario / correo"),
            ("password", "Contraseña"),
            ("url", "URL"),
        ]
        for key, label in specs:
            ctk.CTkLabel(self, text=label, anchor="w").pack(fill="x", padx=24, pady=(10, 0))
            e = ctk.CTkEntry(self, width=360)
            e.insert(0, entry.get(key, ""))
            e.pack(padx=24)
            self.fields[key] = e

        # Botón para generar contraseña directamente en el campo.
        ctk.CTkButton(
            self, text="🎲 Generar contraseña", fg_color="gray30", hover_color="gray25",
            command=self._fill_generated,
        ).pack(pady=8)

        ctk.CTkLabel(self, text="Notas", anchor="w").pack(fill="x", padx=24, pady=(4, 0))
        self.notes = ctk.CTkTextbox(self, width=360, height=80)
        self.notes.insert("1.0", entry.get("notes", ""))
        self.notes.pack(padx=24)

        self.error = ctk.CTkLabel(self, text="", text_color="#ff6b6b")
        self.error.pack(pady=(6, 0))

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(pady=12)
        ctk.CTkButton(bar, text="Cancelar", fg_color="gray30", hover_color="gray25",
                      command=self.destroy).pack(side="left", padx=6)
        ctk.CTkButton(bar, text="Guardar", command=self._save).pack(side="left", padx=6)

        self.fields["title"].focus()

    def _fill_generated(self):
        pw = generate(16)
        self.fields["password"].delete(0, "end")
        self.fields["password"].insert(0, pw)

    def _save(self):
        data = {k: e.get().strip() for k, e in self.fields.items()}
        data["notes"] = self.notes.get("1.0", "end").strip()
        if not data["title"]:
            self.error.configure(text="El título es obligatorio.")
            return
        self.on_save(data)
        self.destroy()


class GeneratorDialog(ctk.CTkToplevel):
    """Generador de contraseñas independiente."""

    def __init__(self, master):
        super().__init__(master)
        self.app = master
        self.title("Generador de contraseñas")
        self.geometry("420x400")
        self.transient(master)
        self.grab_set()

        self.result = ctk.StringVar(value="")
        out = ctk.CTkEntry(self, textvariable=self.result, width=360,
                           font=ctk.CTkFont(size=15))
        out.pack(padx=24, pady=(24, 4))

        self.strength = ctk.CTkLabel(self, text="", text_color="gray70")
        self.strength.pack()

        # Longitud
        self.length = ctk.IntVar(value=16)
        len_row = ctk.CTkFrame(self, fg_color="transparent")
        len_row.pack(fill="x", padx=24, pady=(12, 0))
        self.len_label = ctk.CTkLabel(len_row, text="Longitud: 16", width=110, anchor="w")
        self.len_label.pack(side="left")
        ctk.CTkSlider(
            len_row, from_=8, to=40, number_of_steps=32, variable=self.length,
            command=self._on_change,
        ).pack(side="left", fill="x", expand=True)

        # Opciones
        self.opts = {
            "use_upper": ctk.BooleanVar(value=True),
            "use_lower": ctk.BooleanVar(value=True),
            "use_digits": ctk.BooleanVar(value=True),
            "use_symbols": ctk.BooleanVar(value=True),
            "avoid_ambiguous": ctk.BooleanVar(value=True),
        }
        labels = {
            "use_upper": "Mayúsculas (A-Z)",
            "use_lower": "Minúsculas (a-z)",
            "use_digits": "Números (0-9)",
            "use_symbols": "Símbolos (!@#…)",
            "avoid_ambiguous": "Evitar caracteres ambiguos",
        }
        for key, var in self.opts.items():
            ctk.CTkCheckBox(self, text=labels[key], variable=var,
                            command=self._on_change).pack(anchor="w", padx=24, pady=2)

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(pady=14)
        ctk.CTkButton(bar, text="🔄 Generar", command=self._generate).pack(side="left", padx=6)
        ctk.CTkButton(bar, text="Copiar", fg_color="gray30", hover_color="gray25",
                      command=self._copy).pack(side="left", padx=6)

        self._generate()

    def _on_change(self, _=None):
        self.len_label.configure(text=f"Longitud: {self.length.get()}")
        self._generate()

    def _generate(self):
        try:
            pw = generate(self.length.get(), **{k: v.get() for k, v in self.opts.items()})
        except ValueError as exc:
            self.result.set("")
            self.strength.configure(text=str(exc))
            return
        self.result.set(pw)
        self.strength.configure(text=f"Fortaleza: {strength_label(pw)}")

    def _copy(self):
        if self.result.get():
            self.app.copy_to_clipboard(self.result.get())


class ConfirmDialog(ctk.CTkToplevel):
    def __init__(self, master, title, message, *, on_yes):
        super().__init__(master)
        self.title(title)
        self.geometry("360x160")
        self.transient(master)
        self.grab_set()

        ctk.CTkLabel(self, text=title, font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(24, 6))
        ctk.CTkLabel(self, text=message, text_color="gray70", wraplength=300).pack(pady=(0, 12))

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(pady=8)
        ctk.CTkButton(bar, text="Cancelar", fg_color="gray30", hover_color="gray25",
                      command=self.destroy).pack(side="left", padx=6)

        def yes():
            on_yes()
            self.destroy()

        ctk.CTkButton(bar, text="Eliminar", fg_color="#a33", hover_color="#822",
                      command=yes).pack(side="left", padx=6)


def run():
    PasswordManagerApp().mainloop()
