from __future__ import annotations

import os
import sys
import tkinter as tk
import webbrowser
from tkinter import messagebox, ttk

from urllib.parse import urlencode

APP_TITLE = "Bedrock Seed Explorer"
NAVY = "#111827"
PANEL = "#172235"
CHUNKBASE_SEED_MAP_URL = "https://www.chunkbase.com/apps/seed-map"
WEBSITE_URL = "https://emanuel270.github.io/"
WEBSITE_REPOSITORY_URL = "https://github.com/emanuel270/emanuel270.github.io"
YOUTUBE_CHANNEL_URL = "https://www.youtube.com/channel/UCc_d9-ur6QAB4CMk6RBo3ig"
MIN_SEED = -(1 << 63)
MAX_SEED = (1 << 63) - 1


def build_chunkbase_url(seed: int, x: int = 0, z: int = 0) -> str:
    """Build a link to Chunkbase's real Bedrock seed map."""
    state = urlencode({
        "seed": str(seed),
        "platform": "bedrock",
        "dimension": "Overworld",
        "x": str(x),
        "z": str(z),
    })
    return f"{CHUNKBASE_SEED_MAP_URL}#{state}"


def parse_map_inputs(seed_text: str, x_text: str, z_text: str) -> tuple[int, int, int]:
    try:
        seed, x, z = int(seed_text.strip()), int(x_text.strip()), int(z_text.strip())
    except ValueError as exc:
        raise ValueError("La seed y las coordenadas X/Z deben ser números enteros.") from exc
    if not MIN_SEED <= seed <= MAX_SEED:
        raise ValueError("La seed debe estar entre -2^63 y 2^63-1.")
    if not -(1 << 31) <= x < (1 << 31) or not -(1 << 31) <= z < (1 << 31):
        raise ValueError("Las coordenadas deben estar entre -2^31 y 2^31-1.")
    return seed, x, z


class SeedExplorer(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("900x650")
        self.minsize(720, 580)
        self.configure(bg=NAVY)
        self.logo: tk.PhotoImage | None = None
        self._set_app_icon()
        self._build_ui()

    @staticmethod
    def _asset_path(relative_path: str) -> str:
        bundle_root = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        return os.path.join(bundle_root, relative_path)

    def _set_app_icon(self) -> None:
        try:
            logo_path = self._asset_path("assets/logo.png")
            if os.path.isfile(logo_path):
                self.logo = tk.PhotoImage(file=logo_path)
                self.iconphoto(True, self.logo)
            icon_path = self._asset_path("assets/app.ico")
            if sys.platform == "win32" and os.path.isfile(icon_path):
                self.iconbitmap(icon_path)
        except tk.TclError:
            self.logo = None

    def _build_ui(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background=NAVY)
        style.configure("TLabel", background=NAVY, foreground="#e5e7eb",
                        font=("Segoe UI", 10))
        style.configure("TLabelframe", background=PANEL, foreground="#e5e7eb",
                        bordercolor="#2b3a51")
        style.configure("TLabelframe.Label", background=PANEL, foreground="#93c5fd",
                        font=("Segoe UI Semibold", 10))
        style.configure("TEntry", fieldbackground="#0b1220", foreground="#f8fafc",
                        insertcolor="#f8fafc", bordercolor="#334155", padding=(9, 8))
        style.configure("TButton", font=("Segoe UI Semibold", 10), padding=(12, 9),
                        borderwidth=0, focuscolor="")
        style.configure("Primary.TButton", background="#059669", foreground="#ffffff")
        style.map("Primary.TButton", background=[("active", "#10b981"), ("pressed", "#047857")])
        style.configure("Secondary.TButton", background="#26354a", foreground="#e2e8f0")
        style.map("Secondary.TButton", background=[("active", "#34465f"), ("pressed", "#1e293b")])
        style.configure("Link.TButton", background=NAVY, foreground="#7dd3fc",
                        font=("Segoe UI", 9), padding=(8, 6))
        style.map("Link.TButton", background=[("active", "#1e293b")],
                  foreground=[("active", "#bae6fd")])

        header = ttk.Frame(self, padding=(24, 22, 24, 16))
        header.pack(fill="x")
        if self.logo:
            logo_view = self.logo.subsample(max(1, self.logo.width() // 72))
            self.logo = logo_view
            ttk.Label(header, image=self.logo, background=NAVY).pack(side="left", padx=(0, 16))
        title_block = ttk.Frame(header)
        title_block.pack(side="left", fill="y")
        ttk.Label(title_block, text="BEDROCK SEED EXPLORER",
                  font=("Segoe UI", 19, "bold"), foreground="#f8fafc").pack(anchor="w", pady=(5, 0))
        ttk.Label(title_block, text="Explora el mapa real de tu seed Bedrock",
                  foreground="#94a3b8").pack(anchor="w", pady=(3, 0))
        ttk.Label(header, text="MAPA REAL · CHUNKBASE", foreground="#a7f3d0",
                  background="#12352f", padding=(12, 8),
                  font=("Segoe UI Semibold", 9)).pack(side="right", pady=12)

        card = ttk.LabelFrame(self, text="  ABRIR MAPA DE BEDROCK  ", padding=(20, 18))
        card.pack(fill="x", padx=24, pady=(8, 14))
        ttk.Label(
            card,
            text="Escribe una seed y, opcionalmente, una posición inicial. "
                 "El mapa se abre en Chunkbase con Bedrock seleccionado.",
            wraplength=800, foreground="#cbd5e1",
        ).grid(row=0, column=0, columnspan=6, sticky="w", pady=(0, 16))

        self.seed_var = tk.StringVar()
        self.x_var = tk.StringVar(value="0")
        self.z_var = tk.StringVar(value="0")
        for column, label, variable, width in (
            (0, "Seed de Minecraft", self.seed_var, 29),
            (2, "X inicial", self.x_var, 12),
            (4, "Z inicial", self.z_var, 12),
        ):
            ttk.Label(card, text=label).grid(row=1, column=column, sticky="w", padx=(0, 8))
            entry = ttk.Entry(card, textvariable=variable, width=width)
            entry.grid(row=2, column=column, sticky="ew", padx=(0, 16))
            if column == 0:
                self.seed_entry = entry
        card.columnconfigure(0, weight=1)
        card.columnconfigure(2, weight=0)
        card.columnconfigure(4, weight=0)

        buttons = ttk.Frame(card)
        buttons.grid(row=3, column=0, columnspan=6, sticky="w", pady=(20, 0))
        ttk.Button(buttons, text="↗  Abrir mapa real", style="Primary.TButton",
                   command=self.open_map).pack(side="left")
        ttk.Button(buttons, text="▣  Copiar seed", style="Secondary.TButton",
                   command=self.copy_seed).pack(side="left", padx=(10, 0))
        ttk.Button(buttons, text="⌘  Copiar /tp", style="Secondary.TButton",
                   command=self.copy_teleport).pack(side="left", padx=(10, 0))

        info = ttk.LabelFrame(self, text="  QUÉ HACE ESTA APLICACIÓN  ", padding=(20, 16))
        info.pack(fill="both", expand=True, padx=24, pady=(0, 14))
        facts = (
            ("01", "Mapa generado por Chunkbase",
             "El mapa y las ubicaciones los proporciona Chunkbase; esta app no inventa aldeas ni biomas."),
            ("02", "Confirma la versión del juego",
             "Comprueba la versión Bedrock que muestra Chunkbase y compárala con la de tu mundo."),
            ("03", "Herrerías",
             "El mapa puede señalar aldeas, pero no confirma si una aldea contiene una herrería. "
             "Verifícalo explorándola en Minecraft."),
        )
        for index, (number, title, detail) in enumerate(facts):
            row = index * 2
            ttk.Label(info, text=number, foreground="#34d399",
                      font=("Segoe UI Semibold", 12)).grid(row=row, column=0, sticky="nw", padx=(0, 14))
            ttk.Label(info, text=title, foreground="#f8fafc",
                      font=("Segoe UI Semibold", 10)).grid(row=row, column=1, sticky="w")
            ttk.Label(info, text=detail, foreground="#94a3b8",
                      wraplength=740).grid(row=row + 1, column=1, sticky="w", pady=(2, 12))
        info.columnconfigure(1, weight=1)

        footer = ttk.Frame(self, padding=(18, 0, 18, 12))
        footer.pack(fill="x")
        for label, url in (
            ("Mi web", WEBSITE_URL),
            ("Repositorio de la web", WEBSITE_REPOSITORY_URL),
            ("YouTube: fxbys", YOUTUBE_CHANNEL_URL),
        ):
            ttk.Button(footer, text=f"↗ {label}", style="Link.TButton",
                       command=lambda target=url: webbrowser.open_new_tab(target)).pack(side="left")
        ttk.Label(footer, text="La verificación de estructuras ocurre en el servicio externo.",
                  foreground="#64748b").pack(side="right")
        self.seed_entry.focus_set()

    def _get_inputs(self) -> tuple[int, int, int] | None:
        try:
            return parse_map_inputs(self.seed_var.get(), self.x_var.get(), self.z_var.get())
        except ValueError as exc:
            messagebox.showerror("Revisa los datos", str(exc), parent=self)
            return None

    def open_map(self) -> None:
        values = self._get_inputs()
        if values is None:
            return
        seed, x, z = values
        url = build_chunkbase_url(seed, x, z)
        if not webbrowser.open_new_tab(url):
            messagebox.showerror(
                "No se pudo abrir el mapa",
                "No hay un navegador predeterminado disponible. Copia el enlace e inténtalo manualmente:\n\n"
                f"{url}",
                parent=self,
            )

    def copy_seed(self) -> None:
        values = self._get_inputs()
        if values is None:
            return
        self.clipboard_clear()
        self.clipboard_append(str(values[0]))
        self.update()
        messagebox.showinfo("Seed copiada", "La seed está en el portapapeles.", parent=self)

    def copy_teleport(self) -> None:
        values = self._get_inputs()
        if values is None:
            return
        _seed, x, z = values
        command = f"/tp @s {x} 100 {z}"
        self.clipboard_clear()
        self.clipboard_append(command)
        self.update()
        messagebox.showinfo(
            "Comando copiado",
            f"{command}\n\nPégalo en el chat de Minecraft. Activa los trucos en el mundo.",
            parent=self,
        )


if __name__ == "__main__":
    SeedExplorer().mainloop()
