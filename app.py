from __future__ import annotations

import csv
import math
import multiprocessing
import os
import queue
import sys
import threading
import time
import tkinter as tk
from urllib.parse import urlencode
import webbrowser
from concurrent.futures import ProcessPoolExecutor
from tkinter import filedialog, messagebox, ttk
from typing import Any

from worldgen import MAX_SEED, MIN_SEED, search_batch, terrain_biome, terrain_height


APP_TITLE = "Bedrock Seed Explorer — estimador"
NAVY = "#111827"
PANEL = "#172235"
ACCENT = "#34d399"
ACCENT_HOVER = "#6ee7b7"
WEBSITE_URL = "https://emanuel270.github.io/"
WEBSITE_REPOSITORY_URL = "https://github.com/emanuel270/emanuel270.github.io"
YOUTUBE_CHANNEL_URL = "https://www.youtube.com/channel/UCc_d9-ur6QAB4CMk6RBo3ig"
CHUNKBASE_SEED_MAP_URL = "https://www.chunkbase.com/apps/seed-map"
CHUNK_SIZE = 4_000
MAX_RESULTS = 2_000
MAP_RADIUS = 320
GRID_STEP = 20


def build_chunkbase_url(seed: int, x: int, z: int) -> str:
    """Create a Chunkbase Seed Map link for a Bedrock seed and map position."""
    state = urlencode({
        "seed": str(seed),
        "platform": "bedrock",
        "dimension": "Overworld",
        "x": str(x),
        "z": str(z),
    })
    return f"{CHUNKBASE_SEED_MAP_URL}#{state}"


def launch_chunkbase_webview(url: str) -> None:
    """Run Chunkbase in its own WebView2 window, isolated from Tk's event loop."""
    try:
        import webview

        webview.create_window(
            "Chunkbase Seed Map · Bedrock",
            url=url,
            width=1280,
            height=850,
            min_size=(960, 640),
        )
        webview.start(gui="edgechromium")
    except Exception as exc:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "No se pudo iniciar WebView2",
            "Instala o actualiza Microsoft Edge WebView2 Runtime y vuelve a intentarlo.\n\n"
            f"Detalle: {exc}",
            parent=root,
        )
        root.destroy()


class SeedExplorer(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1280x790")
        self.minsize(1000, 650)
        self.configure(bg=NAVY)
        self.brand_photo: tk.PhotoImage | None = None
        try:
            logo_path = self._asset_path("assets/logo.png")
            if os.path.isfile(logo_path):
                self.brand_photo = tk.PhotoImage(file=logo_path).subsample(4, 4)
            icon_path = self._asset_path("assets/app.ico")
            if os.path.isfile(icon_path):
                self.iconbitmap(icon_path)
        except tk.TclError:
            pass

        self.events: queue.Queue[tuple[str, Any]] = queue.Queue()
        self.stop_event = threading.Event()
        self.pause_event = threading.Event()
        self.pause_event.set()
        self.search_thread: threading.Thread | None = None
        self.results: list[dict[str, Any]] = []
        self.scanned = 0
        self.target = 0
        self.search_started_at = 0.0
        self.view_result: dict[str, Any] | None = None
        self.camera_angle = 0.55
        self.zoom = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.drag_origin: tuple[int, int] | None = None
        self.webview_processes: list[multiprocessing.Process] = []

        self._build_ui()
        self.after(100, self._poll_events)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background=NAVY)
        style.configure("TLabel", background=NAVY, foreground="#e5e7eb", font=("Segoe UI", 9))
        style.configure("TLabelframe", background=PANEL, foreground="#e5e7eb", bordercolor="#2b3a51")
        style.configure("TLabelframe.Label", background=PANEL, foreground="#93c5fd",
                        font=("Segoe UI Semibold", 10))
        style.configure("TEntry", fieldbackground="#0b1220", foreground="#f8fafc",
                        insertcolor="#f8fafc", bordercolor="#334155", padding=(7, 6))
        style.configure("TButton", font=("Segoe UI Semibold", 9), padding=(12, 8),
                        borderwidth=0, focuscolor="")
        style.map("TButton", background=[("disabled", "#273449")],
                  foreground=[("disabled", "#718096")])
        style.configure("Primary.TButton", background="#059669", foreground="#ffffff")
        style.map("Primary.TButton", background=[("active", "#10b981"), ("pressed", "#047857")])
        style.configure("Secondary.TButton", background="#26354a", foreground="#e2e8f0")
        style.map("Secondary.TButton", background=[("active", "#34465f"), ("pressed", "#1e293b")])
        style.configure("Danger.TButton", background="#7f1d2d", foreground="#fecdd3")
        style.map("Danger.TButton", background=[("active", "#9f1239"), ("pressed", "#641629")])
        style.configure("Viewer.TButton", background="#155e75", foreground="#ecfeff")
        style.map("Viewer.TButton", background=[("active", "#0e7490"), ("pressed", "#164e63"),
                                                ("disabled", "#273449")],
                  foreground=[("disabled", "#718096")])
        style.configure("Link.TButton", background=NAVY, foreground="#7dd3fc",
                        font=("Segoe UI", 9), padding=(8, 6))
        style.map("Link.TButton", background=[("active", "#1e293b")],
                  foreground=[("active", "#bae6fd")])
        style.configure("Treeview", background="#0f1929", fieldbackground="#0f1929",
                        foreground="#dbeafe", rowheight=29, borderwidth=0,
                        font=("Segoe UI", 9))
        style.configure("Treeview.Heading", background="#233149", foreground="#bfdbfe",
                        font=("Segoe UI Semibold", 9), padding=(8, 8), relief="flat")
        style.map("Treeview", background=[("selected", "#075c4b")],
                  foreground=[("selected", "#ffffff")])
        style.configure("Horizontal.TProgressbar", troughcolor="#263449", background=ACCENT,
                        bordercolor="#263449", lightcolor=ACCENT, darkcolor=ACCENT)

        header = ttk.Frame(self, padding=(18, 15, 18, 12))
        header.pack(fill="x")
        brand = tk.Canvas(header, width=64, height=64, bg=NAVY, highlightthickness=0)
        brand.pack(side="left", padx=(0, 12))
        if self.brand_photo:
            brand.create_image(32, 32, image=self.brand_photo)
        else:
            self._draw_brand_mark(brand)
        title_block = ttk.Frame(header)
        title_block.pack(side="left")
        ttk.Label(title_block, text="BEDROCK SEED EXPLORER",
                  font=("Segoe UI", 17, "bold"), foreground="#f8fafc").pack(anchor="w")
        ttk.Label(title_block, text="Encuentra mundos · explora el terreno",
                  foreground="#94a3b8").pack(anchor="w", pady=(1, 0))
        ttk.Label(header, text="BETA  ·  1.21+", foreground="#a7f3d0",
                  background="#12352f", padding=(11, 6),
                  font=("Segoe UI Semibold", 9)).pack(side="right", padx=(8, 2))
        ttk.Label(header, text="ESTIMACIONES", foreground="#fcd34d",
                  background="#3b2e14", padding=(10, 6),
                  font=("Segoe UI Semibold", 9)).pack(side="right")

        controls = ttk.LabelFrame(self, text="  PARÁMETROS DE BÚSQUEDA  ", padding=(12, 12))
        controls.pack(fill="x", padx=14, pady=(0, 10))
        self.start_var = tk.StringVar(value="0")
        self.count_var = tk.StringVar(value="1000000")
        self.radius_var = tk.StringVar(value="300")
        fields = (("Seed inicial", self.start_var, 150), ("Cantidad", self.count_var, 130),
                  ("Radio (bloques)", self.radius_var, 100))
        for label, variable, width in fields:
            ttk.Label(controls, text=label).pack(side="left", padx=(0, 5))
            ttk.Entry(controls, textvariable=variable, width=width // 10).pack(side="left", padx=(0, 14))
        self.start_button = ttk.Button(controls, text="▶  Buscar seeds", style="Primary.TButton",
                                       command=self.start_search)
        self.start_button.pack(side="left", padx=4)
        self.pause_button = ttk.Button(controls, text="Ⅱ  Pausar", style="Secondary.TButton",
                                       command=self.toggle_pause, state="disabled")
        self.pause_button.pack(side="left", padx=3)
        self.stop_button = ttk.Button(controls, text="■  Detener", style="Danger.TButton",
                                      command=self.stop_search, state="disabled")
        self.stop_button.pack(side="left", padx=3)
        ttk.Button(controls, text="↓  Exportar CSV", style="Secondary.TButton",
                   command=self.export_csv).pack(side="left", padx=(10, 3))
        self.progress = ttk.Progressbar(controls, mode="determinate", length=180)
        self.progress.pack(side="right", padx=(8, 2))
        self.status_var = tk.StringVar(value="Listo")
        ttk.Label(controls, textvariable=self.status_var, width=34).pack(side="right", padx=8)

        body = ttk.Frame(self, padding=(14, 0, 14, 10))
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=5)
        body.rowconfigure(0, weight=1)

        left = ttk.Frame(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left.rowconfigure(0, weight=1)
        left.columnconfigure(0, weight=1)
        columns = ("seed", "score", "village", "distance", "biome")
        self.tree = ttk.Treeview(left, columns=columns, show="headings", selectmode="browse")
        for key, title, width in (
            ("seed", "Seed", 120), ("score", "Puntos*", 65), ("village", "Aldea* (X,Z)", 115),
            ("distance", "Dist.*", 55), ("biome", "Bioma*", 130),
        ):
            self.tree.heading(key, text=title)
            self.tree.column(key, width=width, anchor="w")
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(left, orient="vertical", command=self.tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.bind("<<TreeviewSelect>>", self._select_result)
        ttk.Label(left, text="* Datos simulados · no representan generación Bedrock real.",
                  foreground="#fbbf24", wraplength=350).grid(row=1, column=0, sticky="w", pady=7)

        right = ttk.Frame(body)
        right.grid(row=0, column=1, sticky="nsew")
        right.rowconfigure(0, weight=1)
        right.columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(right, bg="#0b1220", highlightthickness=1,
                                highlightbackground="#334155", cursor="crosshair")
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.canvas.bind("<Configure>", lambda _event: self.draw_map())
        self.canvas.bind("<ButtonPress-1>", self._mouse_down)
        self.canvas.bind("<B1-Motion>", self._mouse_drag)
        self.canvas.bind("<ButtonPress-3>", self._mouse_down)
        self.canvas.bind("<B3-Motion>", self._mouse_pan)
        self.canvas.bind("<MouseWheel>", self._mouse_wheel)
        self.canvas.bind("<Button-4>", lambda _event: self._zoom(1.12))
        self.canvas.bind("<Button-5>", lambda _event: self._zoom(1 / 1.12))
        actions = ttk.Frame(right, padding=(0, 8, 0, 0))
        actions.grid(row=1, column=0, sticky="ew")
        self.copy_button = ttk.Button(actions, text="▣  Copiar seed", style="Secondary.TButton",
                                       command=self.copy_seed, state="disabled")
        self.copy_button.pack(side="left")
        self.minecraft_button = ttk.Button(actions, text="◆  Probar en Minecraft",
                                           style="Primary.TButton", command=self.show_teleport,
                                           state="disabled")
        self.minecraft_button.pack(side="left", padx=(8, 0))
        self.chunkbase_button = ttk.Button(actions, text="↗  Chunkbase WebView2",
                                           style="Viewer.TButton", command=self.open_chunkbase,
                                           state="disabled")
        self.chunkbase_button.pack(side="left", padx=(8, 0))
        ttk.Label(actions, text="Arrastrar: rotar · botón derecho: mover · rueda: zoom",
                  foreground="#9ca3af").pack(side="right")

        links = ttk.Frame(self, padding=(14, 0, 14, 6))
        links.pack(fill="x")
        for label, url in (
            ("Abrir mi app web", WEBSITE_URL),
            ("Repositorio de la web", WEBSITE_REPOSITORY_URL),
            ("YouTube: fxbys (Fxbys Vezla)", YOUTUBE_CHANNEL_URL),
        ):
            ttk.Button(links, text=f"↗  {label}", style="Link.TButton",
                       command=lambda target=url: webbrowser.open(target)).pack(
                side="left", padx=(0, 8)
            )

        footer = ttk.Label(self, text=(
            "AVISO: No replica la generación de Bedrock. Las aldeas, herrerías, biomas, spawn y relieve "
            "son datos sintéticos para exploración visual; comprueba el mundo en el juego."
        ), foreground="#fca5a5", wraplength=1200)
        footer.pack(fill="x", padx=16, pady=(0, 10))

    @staticmethod
    def _asset_path(relative_path: str) -> str:
        bundle_root = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        return os.path.join(bundle_root, relative_path)

    @staticmethod
    def _draw_brand_mark(canvas: tk.Canvas) -> None:
        canvas.create_oval(2, 2, 46, 46, fill="#12352f", outline="#1c5d4c", width=1)
        canvas.create_polygon(24, 8, 39, 16, 24, 24, 9, 16,
                              fill="#a7f3d0", outline="#d1fae5", width=1)
        canvas.create_polygon(9, 16, 24, 24, 24, 41, 9, 33,
                              fill="#20b981", outline="#6ee7b7", width=1)
        canvas.create_polygon(24, 24, 39, 16, 39, 33, 24, 41,
                              fill="#087f5b", outline="#34d399", width=1)
        canvas.create_oval(28, 27, 33, 32, fill="#fcd34d", outline="")

    def start_search(self) -> None:
        if self.search_thread and self.search_thread.is_alive():
            return
        try:
            start = int(self.start_var.get().strip())
            count = int(self.count_var.get().strip())
            radius = int(self.radius_var.get().strip())
            if not MIN_SEED <= start <= MAX_SEED:
                raise ValueError("La seed debe estar entre -2^63 y 2^63-1.")
            if count <= 0 or start + count - 1 > MAX_SEED:
                raise ValueError("La cantidad debe ser positiva y el rango no puede superar 2^63-1.")
            if not 1 <= radius <= 10_000:
                raise ValueError("El radio debe estar entre 1 y 10000.")
        except ValueError as exc:
            messagebox.showerror("Parámetros inválidos", str(exc))
            return

        self.results.clear()
        self.scanned = 0
        self.target = count
        self.search_started_at = time.perf_counter()
        self.tree.delete(*self.tree.get_children())
        self.view_result = None
        self.copy_button.configure(state="disabled")
        self.minecraft_button.configure(state="disabled")
        self.chunkbase_button.configure(state="disabled")
        self.canvas.delete("all")
        self.progress.configure(maximum=count, value=0)
        self.stop_event.clear()
        self.pause_event.set()
        self.start_button.configure(state="disabled")
        self.pause_button.configure(state="normal", text="Pausar")
        self.stop_button.configure(state="normal")
        self.status_var.set("Iniciando procesos...")
        self.search_thread = threading.Thread(
            target=self._search_worker, args=(start, count, radius), daemon=True
        )
        self.search_thread.start()

    def _search_worker(self, start: int, count: int, radius: int) -> None:
        workers = max(1, os.cpu_count() or 1)
        try:
            with ProcessPoolExecutor(max_workers=workers) as pool:
                pending = []
                submitted = start
                remaining = count
                while remaining and not self.stop_event.is_set():
                    self.pause_event.wait()
                    if self.stop_event.is_set():
                        break
                    batch_size = min(CHUNK_SIZE, remaining)
                    pending.append(pool.submit(search_batch, submitted, batch_size, radius))
                    submitted += batch_size
                    remaining -= batch_size
                    if len(pending) >= workers * 2 or not remaining:
                        future = pending.pop(0)
                        checked, matches = future.result()
                        self.events.put(("batch", (checked, matches)))
                for future in pending:
                    if self.stop_event.is_set():
                        future.cancel()
                    else:
                        checked, matches = future.result()
                        self.events.put(("batch", (checked, matches)))
            self.events.put(("finished", "detenida" if self.stop_event.is_set() else "completada"))
        except Exception as exc:
            self.events.put(("error", str(exc)))

    def toggle_pause(self) -> None:
        if self.pause_event.is_set():
            self.pause_event.clear()
            self.pause_button.configure(text="▶  Reanudar")
            self.status_var.set("Pausado")
        else:
            self.pause_event.set()
            self.pause_button.configure(text="Ⅱ  Pausar")
            self.status_var.set("Reanudando...")

    def stop_search(self) -> None:
        self.stop_event.set()
        self.pause_event.set()
        self.status_var.set("Deteniendo...")
        self.stop_button.configure(state="disabled")

    def _poll_events(self) -> None:
        try:
            while True:
                kind, data = self.events.get_nowait()
                if kind == "batch":
                    checked, matches = data
                    self.scanned += checked
                    self.results.extend(matches)
                    self.results.sort(key=lambda result: result["score"], reverse=True)
                    del self.results[MAX_RESULTS:]
                    self.tree.delete(*self.tree.get_children())
                    for result in self.results:
                        self.tree.insert("", "end", values=(
                            result["seed"], result["score"],
                            f'{result["village_x"]}, {result["village_z"]}',
                            result["distance"], result["biome"],
                        ))
                    self.progress.configure(value=min(self.scanned, self.target))
                    elapsed = max(time.perf_counter() - self.search_started_at, 0.001)
                    rate = self.scanned / elapsed
                    self.status_var.set(
                        f"{self.scanned:,}/{self.target:,} · {rate:,.0f} seeds/s · "
                        f"{len(self.results)} mejores estimaciones"
                    )
                elif kind == "finished":
                    self._search_finished(str(data))
                elif kind == "error":
                    self._search_finished("error")
                    messagebox.showerror("Error de búsqueda", str(data))
        except queue.Empty:
            pass
        self.after(100, self._poll_events)

    def _search_finished(self, state: str) -> None:
        self.start_button.configure(state="normal")
        self.pause_button.configure(state="disabled", text="Ⅱ  Pausar")
        self.stop_button.configure(state="disabled")
        if state != "error":
            self.status_var.set(
                f"Búsqueda {state}: {self.scanned:,}/{self.target:,} · {len(self.results)} coincidencias simuladas"
            )

    def _select_result(self, _event: tk.Event) -> None:
        selection = self.tree.selection()
        if not selection:
            return
        values = self.tree.item(selection[0], "values")
        try:
            self.view_result = next(item for item in self.results if item["seed"] == int(values[0]))
        except (StopIteration, ValueError):
            return
        self.copy_button.configure(state="normal")
        self.minecraft_button.configure(state="normal")
        self.chunkbase_button.configure(state="normal")
        self.draw_map()

    def draw_map(self) -> None:
        self.canvas.delete("all")
        if not self.view_result:
            self.canvas.create_text(
                self.canvas.winfo_width() / 2, self.canvas.winfo_height() / 2,
                text="Selecciona una seed para ver el terreno estimado",
                fill="#cbd5e1", font=("Segoe UI", 12),
            )
            return

        result = self.view_result
        width, height = max(1, self.canvas.winfo_width()), max(1, self.canvas.winfo_height())
        center_x, center_y = width / 2 + self.pan_x, height / 2 + self.pan_y + 20
        tile = 8.5 * self.zoom
        ca, sa = math.cos(self.camera_angle), math.sin(self.camera_angle)
        polygons = []
        for z in range(-MAP_RADIUS, MAP_RADIUS + 1, GRID_STEP):
            for x in range(-MAP_RADIUS, MAP_RADIUS + 1, GRID_STEP):
                corners = [(x, z), (x + GRID_STEP, z), (x + GRID_STEP, z + GRID_STEP), (x, z + GRID_STEP)]
                projected = []
                for wx, wz in corners:
                    rx, rz = wx * ca - wz * sa, wx * sa + wz * ca
                    projected.append((center_x + (rx - rz) * tile,
                                      center_y + (rx + rz) * tile * 0.48
                                      - terrain_height(result["seed"], wx, wz) * tile * 0.34))
                mid_x, mid_z = x + GRID_STEP // 2, z + GRID_STEP // 2
                elevation = terrain_height(result["seed"], mid_x, mid_z)
                biome = terrain_biome(result["seed"], mid_x, mid_z, elevation)
                color = {"water": "#2563a6", "desert": "#b99252",
                         "forest": "#276749", "plains": "#4b8b51"}[biome]
                polygons.append((x + z, projected, color))
        for _order, points, color in sorted(polygons, key=lambda item: item[0]):
            flat = [coordinate for point in points for coordinate in point]
            self.canvas.create_polygon(flat, fill=color, outline="#1f2937", width=0.35)

        self._draw_marker(0, 0, "#fde047", "Spawn aprox.")
        self._draw_marker(result["village_x"], result["village_z"], "#fb7185", "Aldea*")
        self.canvas.create_text(12, 12, anchor="nw", fill="#e2e8f0",
                                text=f'Seed {result["seed"]} · relieve/biomas sintéticos')
        self.canvas.create_text(width - 12, height - 12, anchor="se", fill="#fca5a5",
                                text="* Ubicación simulada; no confirmada en Bedrock")

    def _draw_marker(self, x: int, z: int, color: str, label: str) -> None:
        result = self.view_result
        if result is None:
            return
        center_x = self.canvas.winfo_width() / 2 + self.pan_x
        center_y = self.canvas.winfo_height() / 2 + self.pan_y + 20
        tile = 8.5 * self.zoom
        ca, sa = math.cos(self.camera_angle), math.sin(self.camera_angle)
        rx, rz = x * ca - z * sa, x * sa + z * ca
        px = center_x + (rx - rz) * tile
        py = center_y + (rx + rz) * tile * 0.48 - terrain_height(result["seed"], x, z) * tile * 0.34
        if -40 <= px <= self.canvas.winfo_width() + 40 and -40 <= py <= self.canvas.winfo_height() + 40:
            self.canvas.create_oval(px - 6, py - 6, px + 6, py + 6, fill=color, outline="white", width=1.5)
            self.canvas.create_text(px + 9, py - 10, text=label, anchor="sw", fill="white",
                                    font=("Segoe UI", 9, "bold"))

    def _mouse_down(self, event: tk.Event) -> None:
        self.drag_origin = (event.x, event.y)

    def _mouse_drag(self, event: tk.Event) -> None:
        if self.drag_origin:
            self.camera_angle += (event.x - self.drag_origin[0]) * 0.012
            self.drag_origin = (event.x, event.y)
            self.draw_map()

    def _mouse_pan(self, event: tk.Event) -> None:
        if self.drag_origin:
            self.pan_x += event.x - self.drag_origin[0]
            self.pan_y += event.y - self.drag_origin[1]
            self.drag_origin = (event.x, event.y)
            self.draw_map()

    def _mouse_wheel(self, event: tk.Event) -> None:
        self._zoom(1.12 if event.delta > 0 else 1 / 1.12)

    def _zoom(self, factor: float) -> None:
        self.zoom = min(3.0, max(0.35, self.zoom * factor))
        self.draw_map()

    def copy_seed(self) -> None:
        if not self.view_result:
            messagebox.showinfo("Sin selección", "Selecciona primero una seed.")
            return
        self.clipboard_clear()
        self.clipboard_append(str(self.view_result["seed"]))
        self.status_var.set("Seed copiada al portapapeles")

    def show_teleport(self) -> None:
        if not self.view_result:
            messagebox.showinfo("Sin selección", "Selecciona primero una seed.")
            return
        result = self.view_result
        command = f'/tp @s {result["village_x"]} 100 {result["village_z"]}'
        self.clipboard_clear()
        self.clipboard_append(str(result["seed"]))
        messagebox.showinfo(
            "Probar en Minecraft",
            f'Seed copiada: {result["seed"]}\n\n'
            f'Crea un mundo nuevo con esa seed y pega este comando en el chat:\n{command}\n\n'
            "La coordenada corresponde a una aldea sintética estimada; comprueba manualmente "
            "si existe la aldea y si tiene herrería. Activa los trucos para usar /tp.",
        )

    def open_chunkbase(self) -> None:
        if not self.view_result:
            messagebox.showinfo("Sin selección", "Selecciona primero una seed.")
            return
        result = self.view_result
        url = build_chunkbase_url(
            result["seed"], result["village_x"], result["village_z"]
        )
        self.webview_processes = [process for process in self.webview_processes if process.is_alive()]
        process = multiprocessing.get_context("spawn").Process(
            target=launch_chunkbase_webview,
            args=(url,),
            daemon=False,
        )
        try:
            process.start()
        except (OSError, RuntimeError) as exc:
            messagebox.showerror("No se pudo abrir Chunkbase", str(exc))
            return
        self.webview_processes.append(process)
        self.status_var.set("Chunkbase abierto en su ventana · revisa la seed manualmente")

    def export_csv(self) -> None:
        if not self.results:
            messagebox.showinfo("Sin resultados", "Todavía no hay resultados para exportar.")
            return
        path = filedialog.asksaveasfilename(
            title="Exportar resultados", defaultextension=".csv",
            filetypes=(("CSV", "*.csv"), ("Todos los archivos", "*.*")),
            initialfile="bedrock_seed_estimates.csv",
        )
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=(
                "seed", "score", "village_x", "village_z", "distance", "biome", "nearby"
            ))
            writer.writeheader()
            writer.writerows(self.results)
        self.status_var.set(f"Exportados {len(self.results)} resultados")

    def _on_close(self) -> None:
        self.stop_event.set()
        self.pause_event.set()
        self.destroy()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    SeedExplorer().mainloop()
