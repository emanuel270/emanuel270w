from __future__ import annotations

import csv
import json
import math
import os
import queue
import secrets
import sys
import threading
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk
from typing import Callable, Iterator, TextIO, TypedDict
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

APP_TITLE = "Bedrock Seed Explorer"
NAVY = "#111827"
PANEL = "#172235"
CHUNKBASE_SEED_MAP_URL = "https://www.chunkbase.com/apps/seed-map"
SEEDFINDER_API_URL = "https://api.mineseedfinder.com/scan/bedrock"
WEBSITE_URL = "https://emanuel270.github.io/"
WEBSITE_REPOSITORY_URL = "https://github.com/emanuel270/emanuel270.github.io"
YOUTUBE_CHANNEL_URL = "https://www.youtube.com/channel/UCc_d9-ur6QAB4CMk6RBo3ig"
MIN_SEED = -(1 << 63)
MAX_SEED = (1 << 63) - 1
MAX_RADIUS_BLOCKS = 4096
AUTO_SEARCH_RADIUS_BLOCKS = 300
AUTO_SEARCH_INTERVAL_SECONDS = 1.2


class SeedFinderError(Exception):
    """A user-displayable error returned while querying SeedFinder."""


class VillageResult(TypedDict):
    name: str
    x: int
    z: int
    distance: int | float


class VillageExportRow(TypedDict):
    seed: int
    reference_x: int
    reference_z: int
    radius_blocks: int
    structure: str
    x: int
    z: int
    distance_blocks: str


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


def build_seedfinder_url(seed: int, x: int, z: int, radius_blocks: int) -> str:
    """Build a Bedrock village scan request; SeedFinder measures radius in chunks."""
    radius_chunks = math.ceil(radius_blocks / 16)
    params = urlencode({
        "seed": str(seed),
        "x": str(x),
        "z": str(z),
        "radius": str(radius_chunks),
        "max": "100",
        "types": "5",
    })
    return f"{SEEDFINDER_API_URL}?{params}"


def parse_seedfinder_results(payload: object) -> list[VillageResult]:
    if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
        raise SeedFinderError("El API devolvió una respuesta con un formato inesperado.")

    results: list[VillageResult] = []
    for item in payload["results"]:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("name"), str)
            or not isinstance(item.get("x"), int)
            or isinstance(item.get("x"), bool)
            or not isinstance(item.get("z"), int)
            or isinstance(item.get("z"), bool)
            or not isinstance(item.get("distance"), (int, float))
            or isinstance(item.get("distance"), bool)
        ):
            raise SeedFinderError("El API devolvió una ubicación de aldea inválida.")
        results.append({
            "name": item["name"],
            "x": item["x"],
            "z": item["z"],
            "distance": item["distance"],
        })
    return results


def fetch_bedrock_villages(
    seed: int,
    x: int,
    z: int,
    radius_blocks: int,
) -> list[VillageResult]:
    request = Request(
        build_seedfinder_url(seed, x, z, radius_blocks),
        headers={"User-Agent": "BedrockSeedExplorer/1.1"},
    )
    try:
        with urlopen(request, timeout=20) as response:
            data = response.read(1_000_001)
    except HTTPError as exc:
        raise SeedFinderError(f"SeedFinder respondió con el error HTTP {exc.code}.") from exc
    except OSError as exc:
        reason = getattr(exc, "reason", str(exc))
        raise SeedFinderError(f"No se pudo conectar con SeedFinder: {reason}") from exc

    if len(data) > 1_000_000:
        raise SeedFinderError("La respuesta de SeedFinder supera el tamaño permitido.")
    try:
        payload = json.loads(data)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SeedFinderError("SeedFinder devolvió JSON inválido.") from exc
    return parse_seedfinder_results(payload)


def filter_villages_by_radius(
    villages: list[VillageResult],
    x: int,
    z: int,
    radius_blocks: int,
) -> list[VillageResult]:
    radius_squared = radius_blocks * radius_blocks
    nearby = [
        village for village in villages
        if (village["x"] - x) ** 2 + (village["z"] - z) ** 2 <= radius_squared
    ]
    return sorted(
        nearby,
        key=lambda village: (village["x"] - x) ** 2 + (village["z"] - z) ** 2,
    )


def iter_random_seed_scans(
    stop_event: threading.Event,
    scan: Callable[[int, int, int, int], list[VillageResult]] | None = None,
) -> Iterator[tuple[int, int, list[VillageResult]]]:
    scan_seed = scan or fetch_bedrock_villages
    attempts = 0
    while not stop_event.is_set():
        seed = secrets.randbelow(MAX_SEED - MIN_SEED + 1) + MIN_SEED
        villages = scan_seed(seed, 0, 0, AUTO_SEARCH_RADIUS_BLOCKS)
        nearby = filter_villages_by_radius(
            villages, 0, 0, AUTO_SEARCH_RADIUS_BLOCKS,
        )
        attempts += 1
        yield seed, attempts, nearby
        if stop_event.wait(AUTO_SEARCH_INTERVAL_SECONDS):
            break


def build_village_export_rows(
    seed: int,
    center_x: int,
    center_z: int,
    radius_blocks: int,
    villages: list[VillageResult],
) -> list[VillageExportRow]:
    rows: list[VillageExportRow] = []
    for village in villages:
        distance = math.hypot(village["x"] - center_x, village["z"] - center_z)
        rows.append({
            "seed": seed,
            "reference_x": center_x,
            "reference_z": center_z,
            "radius_blocks": radius_blocks,
            "structure": village["name"],
            "x": village["x"],
            "z": village["z"],
            "distance_blocks": f"{distance:.1f}",
        })
    return rows


def write_villages_csv(output: TextIO, rows: list[VillageExportRow]) -> None:
    columns = (
        "seed", "reference_x", "reference_z", "radius_blocks",
        "structure", "x", "z", "distance_blocks",
    )
    writer = csv.DictWriter(output, fieldnames=columns)
    writer.writeheader()
    writer.writerows(rows)


class SeedExplorer(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1000x760")
        self.minsize(820, 650)
        self.configure(bg=NAVY)
        self.logo: tk.PhotoImage | None = None
        self._scan_queue: queue.Queue[tuple[str, object]] = queue.Queue()
        self._auto_queue: queue.Queue[tuple[str, object]] = queue.Queue()
        self._auto_stop_event = threading.Event()
        self._auto_running = False
        self._auto_error: str | None = None
        self._export_rows: list[VillageExportRow] = []
        self._set_app_icon()
        self._build_ui()
        self.after(100, self._poll_scan_queue)
        self.after(100, self._poll_auto_queue)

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
        ttk.Label(title_block, text="Escanea aldeas Bedrock con SeedFinder",
                  foreground="#94a3b8").pack(anchor="w", pady=(3, 0))
        ttk.Label(header, text="SEEDFINDER · BEDROCK", foreground="#a7f3d0",
                  background="#12352f", padding=(12, 8),
                  font=("Segoe UI Semibold", 9)).pack(side="right", pady=12)

        card = ttk.LabelFrame(self, text="  BUSCAR ALDEAS CERCANAS  ", padding=(20, 18))
        card.pack(fill="x", padx=24, pady=(8, 14))
        ttk.Label(
            card,
            text="SeedFinder consulta la ubicación de aldeas para la seed introducida. "
                 "También puedes buscar seeds aleatorias sin escribir una seed.",
            wraplength=800, foreground="#cbd5e1",
        ).grid(row=0, column=0, columnspan=8, sticky="w", pady=(0, 16))

        self.seed_var = tk.StringVar()
        self.x_var = tk.StringVar(value="0")
        self.z_var = tk.StringVar(value="0")
        self.radius_var = tk.StringVar(value="300")
        for column, label, variable, width in (
            (0, "Seed de Minecraft", self.seed_var, 29),
            (2, "X de referencia", self.x_var, 12),
            (4, "Z de referencia", self.z_var, 12),
            (6, "Radio (bloques)", self.radius_var, 14),
        ):
            ttk.Label(card, text=label).grid(row=1, column=column, sticky="w", padx=(0, 8))
            entry = ttk.Entry(card, textvariable=variable, width=width)
            entry.grid(row=2, column=column, sticky="ew", padx=(0, 16))
            if column == 0:
                self.seed_entry = entry
        card.columnconfigure(0, weight=1)
        for column in (2, 4, 6):
            card.columnconfigure(column, weight=0)

        buttons = ttk.Frame(card)
        buttons.grid(row=3, column=0, columnspan=8, sticky="w", pady=(20, 0))
        self.scan_button = ttk.Button(buttons, text="⌕  Buscar aldeas",
                                      style="Primary.TButton", command=self.scan_villages)
        self.scan_button.pack(side="left")
        ttk.Button(buttons, text="↗  Abrir mapa", style="Secondary.TButton",
                   command=self.open_map).pack(side="left")
        ttk.Button(buttons, text="▣  Copiar seed", style="Secondary.TButton",
                   command=self.copy_seed).pack(side="left", padx=(10, 0))
        ttk.Button(buttons, text="⌘  Copiar /tp", style="Secondary.TButton",
                   command=self.copy_teleport).pack(side="left", padx=(10, 0))
        ttk.Button(buttons, text="⇩  Exportar CSV", style="Secondary.TButton",
                   command=self.export_csv).pack(side="left", padx=(10, 0))

        results = ttk.LabelFrame(self, text="  RESULTADOS DE SEEDFINDER  ", padding=(16, 12))
        auto_card = ttk.LabelFrame(self, text="  BÚSQUEDA AUTOMÁTICA SIN INTRODUCIR SEED  ",
                                   padding=(16, 12))
        auto_card.pack(fill="x", padx=24, pady=(0, 12))
        ttk.Label(
            auto_card,
            text="Genera seeds aleatorias y busca aldeas a 300 bloques del spawn. "
                 "Usa la API externa a un máximo aproximado de 50 consultas/minuto; "
                 "no detecta herrerías. Detén la búsqueda cuando quieras.",
            wraplength=850, foreground="#cbd5e1",
        ).pack(anchor="w", pady=(0, 8))
        auto_buttons = ttk.Frame(auto_card)
        auto_buttons.pack(anchor="w")
        self.auto_start_button = ttk.Button(
            auto_buttons, text="▶  Buscar seeds automáticamente",
            style="Primary.TButton", command=self.start_auto_search,
        )
        self.auto_start_button.pack(side="left")
        self.auto_stop_button = ttk.Button(
            auto_buttons, text="■  Detener",
            style="Secondary.TButton", command=self.stop_auto_search, state="disabled",
        )
        self.auto_stop_button.pack(side="left", padx=(10, 0))

        results.pack(fill="both", expand=True, padx=24, pady=(0, 12))
        self.results_tree = ttk.Treeview(
            results, columns=("seed", "x", "z", "distance"), show="headings", height=8,
        )
        self.results_tree.heading("seed", text="Seed")
        self.results_tree.heading("x", text="X")
        self.results_tree.heading("z", text="Z")
        self.results_tree.heading("distance", text="Distancia")
        self.results_tree.column("seed", width=280, anchor="w")
        self.results_tree.column("x", width=120, anchor="center")
        self.results_tree.column("z", width=120, anchor="center")
        self.results_tree.column("distance", width=150, anchor="center")
        scrollbar = ttk.Scrollbar(results, orient="vertical", command=self.results_tree.yview)
        self.results_tree.configure(yscrollcommand=scrollbar.set)
        self.results_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.results_tree.bind("<Double-1>", lambda _event: self.open_map())
        self.scan_status = tk.StringVar(
            value="Busca con una seed conocida o inicia la búsqueda automática sin introducir una."
        )
        ttk.Label(self, textvariable=self.scan_status, foreground="#94a3b8",
                  wraplength=900).pack(fill="x", padx=26, pady=(0, 8))

        footer = ttk.Frame(self, padding=(18, 0, 18, 12))
        footer.pack(fill="x")
        for label, url in (
            ("Mi web", WEBSITE_URL),
            ("Repositorio de la web", WEBSITE_REPOSITORY_URL),
            ("YouTube: fxbys", YOUTUBE_CHANNEL_URL),
        ):
            ttk.Button(footer, text=f"↗ {label}", style="Link.TButton",
                       command=lambda target=url: webbrowser.open_new_tab(target)).pack(side="left")
        ttk.Label(footer, text="SeedFinder API · consulta externa",
                  foreground="#64748b").pack(side="right")
        self.seed_entry.focus_set()

    def _get_scan_inputs(self) -> tuple[int, int, int, int] | None:
        values = self._get_inputs()
        if values is None:
            return None
        try:
            radius = int(self.radius_var.get().strip())
        except ValueError:
            messagebox.showerror("Revisa el radio", "El radio debe ser un número entero.", parent=self)
            return None
        if not 1 <= radius <= MAX_RADIUS_BLOCKS:
            messagebox.showerror(
                "Revisa el radio",
                f"El radio debe estar entre 1 y {MAX_RADIUS_BLOCKS} bloques.",
                parent=self,
            )
            return None
        return (*values, radius)

    def scan_villages(self) -> None:
        values = self._get_scan_inputs()
        if values is None:
            return
        seed, x, z, radius = values
        self.scan_button.configure(state="disabled")
        self.auto_start_button.configure(state="disabled")
        self._export_rows = []
        self.results_tree.delete(*self.results_tree.get_children())
        self.scan_status.set("Consultando SeedFinder… La seed y las coordenadas se envían a su API.")

        def worker() -> None:
            try:
                villages = fetch_bedrock_villages(seed, x, z, radius)
                nearby = filter_villages_by_radius(villages, x, z, radius)
            except SeedFinderError as exc:
                self._scan_queue.put(("error", str(exc)))
            else:
                self._scan_queue.put(("success", (nearby, seed, x, z, radius)))

        threading.Thread(target=worker, daemon=True).start()

    def _poll_scan_queue(self) -> None:
        try:
            outcome, payload = self._scan_queue.get_nowait()
        except queue.Empty:
            self.after(100, self._poll_scan_queue)
            return

        self.scan_button.configure(state="normal")
        if not self._auto_running:
            self.auto_start_button.configure(state="normal")
        if outcome == "error":
            self.scan_status.set(f"Error al consultar SeedFinder: {payload}")
            messagebox.showerror("Error de SeedFinder", str(payload), parent=self)
        else:
            villages, seed, x, z, radius = payload
            self._export_rows = build_village_export_rows(seed, x, z, radius, villages)
            self.results_tree.delete(*self.results_tree.get_children())
            for village in villages:
                distance = math.sqrt((village["x"] - x) ** 2 + (village["z"] - z) ** 2)
                self.results_tree.insert(
                    "", "end",
                    values=(seed, village["x"], village["z"], f"{distance:.1f} bloques"),
                )
            if villages:
                self.scan_status.set(
                    f"{len(villages)} aldea(s) dentro de {radius} bloques de X={x}, Z={z}. "
                    "La estructura interna no se verifica."
                )
            else:
                self.scan_status.set(
                    f"SeedFinder no encontró aldeas dentro de {radius} bloques de X={x}, Z={z}."
                )
        self.after(100, self._poll_scan_queue)

    def start_auto_search(self) -> None:
        if self._auto_running:
            return
        self._auto_running = True
        self._auto_error = None
        self._auto_stop_event.clear()
        self._export_rows = []
        self.results_tree.delete(*self.results_tree.get_children())
        self.scan_button.configure(state="disabled")
        self.auto_start_button.configure(state="disabled")
        self.auto_stop_button.configure(state="normal")
        self.scan_status.set("Generando seeds y consultando SeedFinder…")

        def worker() -> None:
            attempts = 0
            matches = 0
            try:
                for seed, attempts, villages in iter_random_seed_scans(self._auto_stop_event):
                    if villages:
                        matches += 1
                    self._auto_queue.put(
                        ("progress", (seed, attempts, matches, villages)),
                    )
            except SeedFinderError as exc:
                self._auto_queue.put(("error", str(exc)))
            finally:
                self._auto_queue.put(("finished", (attempts, matches)))

        threading.Thread(target=worker, daemon=True).start()

    def stop_auto_search(self) -> None:
        if self._auto_running:
            self.auto_stop_button.configure(state="disabled")
            self.scan_status.set("Deteniendo al terminar la consulta actual…")
            self._auto_stop_event.set()

    def _poll_auto_queue(self) -> None:
        while True:
            try:
                outcome, payload = self._auto_queue.get_nowait()
            except queue.Empty:
                break

            if outcome == "error":
                self._auto_error = str(payload)
                self._auto_stop_event.set()
                messagebox.showerror("Error de SeedFinder", self._auto_error, parent=self)
            elif outcome == "progress":
                seed, attempts, matches, villages = payload
                if villages:
                    self._export_rows.extend(
                        build_village_export_rows(
                            seed, 0, 0, AUTO_SEARCH_RADIUS_BLOCKS, villages,
                        ),
                    )
                    for village in villages:
                        distance = math.hypot(village["x"], village["z"])
                        self.results_tree.insert(
                            "", "end",
                            values=(seed, village["x"], village["z"], f"{distance:.1f} bloques"),
                        )
                self.scan_status.set(
                    f"Intentos: {attempts} · seeds con aldeas cercanas: {matches} · "
                    "máximo aproximado 50 consultas/minuto. Se busca alrededor de X=0, Z=0."
                )
            elif outcome == "finished":
                attempts, matches = payload
                self._auto_running = False
                self.auto_start_button.configure(state="normal")
                self.auto_stop_button.configure(state="disabled")
                self.scan_button.configure(state="normal")
                if self._auto_error:
                    self.scan_status.set(
                        f"Búsqueda detenida por error tras {attempts} intentos: {self._auto_error}"
                    )
                else:
                    self.scan_status.set(
                        f"Búsqueda detenida tras {attempts} intentos; "
                        f"{matches} seeds con aldeas dentro de {AUTO_SEARCH_RADIUS_BLOCKS} bloques."
                    )
        self.after(100, self._poll_auto_queue)

    def export_csv(self) -> None:
        if not self._export_rows:
            messagebox.showwarning(
                "Sin resultados",
                "Primero realiza una búsqueda de aldeas para exportar sus resultados.",
                parent=self,
            )
            return
        path = filedialog.asksaveasfilename(
            parent=self,
            title="Exportar resultados de aldeas",
            initialfile="bedrock-seed-results.csv",
            defaultextension=".csv",
            filetypes=(("Archivo CSV", "*.csv"),),
        )
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as output:
                write_villages_csv(output, self._export_rows)
        except OSError as exc:
            messagebox.showerror(
                "No se pudo exportar",
                f"No se pudo guardar el archivo CSV:\n{exc}",
                parent=self,
            )
            return
        messagebox.showinfo("Exportación completa", f"Resultados guardados en:\n{path}", parent=self)

    def _selected_result(self) -> tuple[int, int, int] | None:
        selection = self.results_tree.selection()
        if not selection:
            return None
        values = self.results_tree.item(selection[0], "values")
        return int(values[0]), int(values[1]), int(values[2])

    def _get_inputs(self) -> tuple[int, int, int] | None:
        try:
            return parse_map_inputs(self.seed_var.get(), self.x_var.get(), self.z_var.get())
        except ValueError as exc:
            messagebox.showerror("Revisa los datos", str(exc), parent=self)
            return None

    def open_map(self) -> None:
        selected = self._selected_result()
        if selected is not None:
            seed, x, z = selected
        else:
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
        selected = self._selected_result()
        if selected is not None:
            seed = selected[0]
        else:
            values = self._get_inputs()
            if values is None:
                return
            seed = values[0]
        self.clipboard_clear()
        self.clipboard_append(str(seed))
        self.update()
        messagebox.showinfo("Seed copiada", "La seed está en el portapapeles.", parent=self)

    def copy_teleport(self) -> None:
        selected = self._selected_result()
        if selected is not None:
            _seed, x, z = selected
        else:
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
