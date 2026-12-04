from __future__ import annotations

import csv
import ctypes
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
from urllib.parse import urlencode

APP_TITLE = "Bedrock Seed Explorer"
NAVY = "#111827"
PANEL = "#172235"
CHUNKBASE_SEED_MAP_URL = "https://www.chunkbase.com/apps/seed-map"
CUBIOMES_VERSION = "1.21.60"
WEBSITE_URL = "https://emanuel270.github.io/"
WEBSITE_REPOSITORY_URL = "https://github.com/emanuel270/emanuel270.github.io"
YOUTUBE_CHANNEL_URL = "https://www.youtube.com/channel/UCc_d9-ur6QAB4CMk6RBo3ig"
MIN_SEED = -(1 << 63)
MAX_SEED = (1 << 63) - 1
UINT64_MASK = (1 << 64) - 1
MAX_RADIUS_BLOCKS = 4096
AUTO_SEARCH_RADIUS_BLOCKS = 300
AUTO_SEARCH_BATCH_SIZE = 256


class CubiomesEngineError(Exception):
    """A user-displayable error returned by the local cubiomes engine."""


class VillageResult(TypedDict):
    name: str
    x: int
    z: int
    distance: int | float


class SeedVillageMatch(TypedDict):
    seed: int
    village_x: int
    village_z: int
    reference_x: int
    reference_z: int


class VillageExportRow(TypedDict):
    seed: int
    reference_x: int
    reference_z: int
    radius_blocks: int
    structure: str
    x: int
    z: int
    distance_blocks: str


class _NativeVillageMatch(ctypes.Structure):
    _fields_ = [
        ("seed", ctypes.c_int64),
        ("village_x", ctypes.c_int32),
        ("village_z", ctypes.c_int32),
        ("reference_x", ctypes.c_int32),
        ("reference_z", ctypes.c_int32),
    ]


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


class CubiomesEngine:
    def __init__(self) -> None:
        library_name = (
            "seedfinder_native.dll" if sys.platform == "win32"
            else "libseedfinder_native.dylib" if sys.platform == "darwin"
            else "libseedfinder_native.so"
        )
        bundle_root = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        candidates = [
            os.path.join(bundle_root, library_name),
            os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "build", "native", "bin", library_name),
        ]
        library_path = next((path for path in candidates if os.path.isfile(path)), None)
        if library_path is None:
            raise CubiomesEngineError(
                "No se encontró el motor nativo cubiomes-bedrock. "
                "Compílalo con CMake (consulta README.md) y vuelve a iniciar la búsqueda."
            )
        try:
            self._library = ctypes.CDLL(library_path)
        except OSError as exc:
            raise CubiomesEngineError(
                f"No se pudo cargar el motor nativo {library_name}: {exc}"
            ) from exc

        self._scan = self._library.seedfinder_scan_villages
        self._scan.argtypes = [
            ctypes.c_uint64,
            ctypes.c_uint32,
            ctypes.c_int32,
            ctypes.c_int32,
            ctypes.c_int32,
            ctypes.c_int32,
            ctypes.c_uint32,
            ctypes.POINTER(_NativeVillageMatch),
            ctypes.c_uint32,
            ctypes.POINTER(ctypes.c_uint32),
        ]
        self._scan.restype = ctypes.c_int32

    def scan_seed(
        self,
        seed: int,
        center_x: int,
        center_z: int,
        radius_blocks: int,
    ) -> list[VillageResult]:
        matches = self.scan_batch(
            seed & UINT64_MASK, 1, center_x, center_z, radius_blocks, False, 1,
        )
        return [
            {
                "name": "village",
                "x": item["village_x"],
                "z": item["village_z"],
                "distance": math.hypot(
                    item["village_x"] - center_x, item["village_z"] - center_z,
                ),
            }
            for item in matches
        ]

    def scan_batch(
        self,
        first_seed: int,
        seed_count: int,
        center_x: int = 0,
        center_z: int = 0,
        radius_blocks: int = AUTO_SEARCH_RADIUS_BLOCKS,
        use_spawn: bool = True,
        thread_count: int | None = None,
    ) -> list[SeedVillageMatch]:
        if not 1 <= seed_count <= AUTO_SEARCH_BATCH_SIZE:
            raise ValueError(f"El lote debe contener de 1 a {AUTO_SEARCH_BATCH_SIZE} seeds.")
        output = (_NativeVillageMatch * seed_count)()
        checked = ctypes.c_uint32()
        result_count = self._scan(
            ctypes.c_uint64(first_seed & UINT64_MASK),
            ctypes.c_uint32(seed_count),
            ctypes.c_int32(center_x),
            ctypes.c_int32(center_z),
            ctypes.c_int32(radius_blocks),
            ctypes.c_int32(use_spawn),
            ctypes.c_uint32(thread_count or (os.cpu_count() or 1)),
            output,
            ctypes.c_uint32(seed_count),
            ctypes.byref(checked),
        )
        if result_count < 0:
            errors = {
                -1: "El motor recibió parámetros no válidos.",
                -2: "El búfer de resultados del motor es demasiado pequeño.",
                -3: f"El motor no tiene datos de aldeas para Bedrock {CUBIOMES_VERSION}.",
                -4: "No se pudieron iniciar los trabajadores del motor.",
                -5: "El motor terminó por un error interno.",
            }
            raise CubiomesEngineError(errors.get(result_count, f"Error nativo {result_count}."))
        if checked.value != seed_count:
            raise CubiomesEngineError(
                f"El motor procesó {checked.value} de {seed_count} seeds solicitadas."
            )
        return [
            {
                "seed": output[index].seed,
                "village_x": output[index].village_x,
                "village_z": output[index].village_z,
                "reference_x": output[index].reference_x,
                "reference_z": output[index].reference_z,
            }
            for index in range(result_count)
        ]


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


def iter_native_seed_scans(
    stop_event: threading.Event,
    scan_batch: Callable[[int, int], list[SeedVillageMatch]],
    first_seed: int,
    batch_size: int = AUTO_SEARCH_BATCH_SIZE,
) -> Iterator[tuple[int, list[SeedVillageMatch]]]:
    cursor = first_seed & UINT64_MASK
    attempts = 0
    while not stop_event.is_set():
        matches = scan_batch(cursor, batch_size)
        attempts += batch_size
        yield attempts, matches
        cursor = (cursor + batch_size) & UINT64_MASK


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
        ttk.Label(title_block, text="Escanea aldeas Bedrock con un motor nativo local",
                  foreground="#94a3b8").pack(anchor="w", pady=(3, 0))
        ttk.Label(header, text=f"CUBIOMES · BEDROCK {CUBIOMES_VERSION}",
                  foreground="#a7f3d0",
                  background="#12352f", padding=(12, 8),
                  font=("Segoe UI Semibold", 9)).pack(side="right", pady=12)

        card = ttk.LabelFrame(self, text="  BUSCAR ALDEAS CERCANAS  ", padding=(20, 18))
        card.pack(fill="x", padx=24, pady=(8, 14))
        ttk.Label(
            card,
            text="El motor local calcula aldeas viables para la seed introducida. "
                 "También puedes escanear seeds automáticamente cerca del spawn.",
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

        results = ttk.LabelFrame(self, text="  RESULTADOS DE CUBIOMES-BEDROCK  ",
                                 padding=(16, 12))
        auto_card = ttk.LabelFrame(self, text="  BÚSQUEDA AUTOMÁTICA SIN INTRODUCIR SEED  ",
                                   padding=(16, 12))
        auto_card.pack(fill="x", padx=24, pady=(0, 12))
        ttk.Label(
            auto_card,
            text="Escanea lotes de seeds localmente y busca aldeas viables en un radio de "
                 "300 bloques del spawn calculado. Usa varios núcleos de CPU, no requiere "
                 "internet y se detiene al terminar el lote actual. No confirma herrerías.",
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
        ttk.Label(footer, text=f"Motor local · Bedrock {CUBIOMES_VERSION}",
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
        self.scan_status.set("Calculando aldeas localmente con cubiomes-bedrock…")

        def worker() -> None:
            try:
                villages = CubiomesEngine().scan_seed(seed, x, z, radius)
                nearby = filter_villages_by_radius(villages, x, z, radius)
            except CubiomesEngineError as exc:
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
            self.scan_status.set(f"Error del motor local: {payload}")
            messagebox.showerror("Error del motor local", str(payload), parent=self)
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
                    "La herrería no se verifica."
                )
            else:
                self.scan_status.set(
                    f"No se encontraron aldeas dentro de {radius} bloques de X={x}, Z={z}."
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
        self.scan_status.set("Preparando el motor local…")

        def worker() -> None:
            attempts = 0
            matches = 0
            try:
                engine = CubiomesEngine()
                scan_batch = lambda first_seed, count: engine.scan_batch(
                    first_seed, count, radius_blocks=AUTO_SEARCH_RADIUS_BLOCKS,
                    use_spawn=True,
                )
                for attempts, found in iter_native_seed_scans(
                    self._auto_stop_event,
                    scan_batch,
                    secrets.randbits(64),
                ):
                    matches += len(found)
                    self._auto_queue.put(
                        ("progress", (attempts, matches, found)),
                    )
            except CubiomesEngineError as exc:
                self._auto_queue.put(("error", str(exc)))
            finally:
                self._auto_queue.put(("finished", (attempts, matches)))

        threading.Thread(target=worker, daemon=True).start()

    def stop_auto_search(self) -> None:
        if self._auto_running:
            self.auto_stop_button.configure(state="disabled")
            self.scan_status.set("Deteniendo al terminar el lote actual…")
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
                messagebox.showerror("Error del motor local", self._auto_error, parent=self)
            elif outcome == "progress":
                attempts, matches, found = payload
                if found:
                    for match in found:
                        village = {
                            "name": "village",
                            "x": match["village_x"],
                            "z": match["village_z"],
                            "distance": math.hypot(
                                match["village_x"] - match["reference_x"],
                                match["village_z"] - match["reference_z"],
                            ),
                        }
                        self._export_rows.extend(build_village_export_rows(
                            match["seed"],
                            match["reference_x"],
                            match["reference_z"],
                            AUTO_SEARCH_RADIUS_BLOCKS,
                            [village],
                        ))
                    for match in found:
                        distance = math.hypot(
                            match["village_x"] - match["reference_x"],
                            match["village_z"] - match["reference_z"],
                        )
                        self.results_tree.insert(
                            "", "end",
                            values=(
                                match["seed"], match["village_x"], match["village_z"],
                                f"{distance:.1f} bloques",
                            ),
                        )
                self.scan_status.set(
                    f"Intentos: {attempts} · seeds con aldeas cercanas: {matches} · "
                    "búsqueda local multihilo alrededor del spawn."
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
