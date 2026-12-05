from __future__ import annotations

import multiprocessing
import os
import sys
from threading import Event
from typing import Any

from PySide6.QtCore import QSignalBlocker, QThread, Signal, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QStyle,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.export import write_results_csv
from src.paths import resource_path
from src.seed_engine import (
    BIOMES,
    BIOME_NAMES,
    LEGACY_VERSIONS,
    MC_VERSION,
    MODERN_VERSIONS,
    STRUCTURES,
    STRUCTURE_NAMES,
    structure_available_in_version,
    EngineError,
    SeedEngine,
    parse_search_inputs,
    search_seeds,
)
from src.terrain_viewer import TerrainViewer


BIOME_LABELS_ES = {
    "Ocean": "Océano",
    "Plains": "Llanuras",
    "Desert": "Desierto",
    "Windswept Hills": "Colinas ventosas",
    "Forest": "Bosque",
    "Taiga": "Taiga",
    "Swamp": "Pantano",
    "River": "Río",
    "Nether Wastes": "Nether",
    "The End": "El End",
    "Snowy Plains": "Llanuras nevadas",
    "Mushroom Fields": "Campos de setas",
    "Beach": "Playa",
    "Jungle": "Jungla",
    "Sparse Jungle": "Jungla dispersa",
    "Deep Ocean": "Océano profundo",
    "Birch Forest": "Bosque de abedules",
    "Dark Forest": "Bosque oscuro",
    "Savanna": "Sabana",
    "Badlands": "Badlands",
    "Warm Ocean": "Océano cálido",
    "Lukewarm Ocean": "Océano templado",
    "Cold Ocean": "Océano frío",
    "Deep Frozen Ocean": "Océano helado profundo",
    "Soul Sand Valley": "Valle de almas",
    "Crimson Forest": "Bosque carmesí",
    "Warped Forest": "Bosque distorsionado",
    "Basalt Deltas": "Deltas de basalto",
    "Dripstone Caves": "Cuevas de estalactitas",
    "Lush Caves": "Cuevas frondosas",
    "Meadow": "Pradera",
    "Grove": "Arboleda",
    "Snowy Slopes": "Laderas nevadas",
    "Jagged Peaks": "Picos escarpados",
    "Frozen Peaks": "Picos helados",
    "Stony Peaks": "Picos pedregosos",
    "Deep Dark": "Oscuridad profunda",
    "Mangrove Swamp": "Pantano de manglares",
    "Cherry Grove": "Arboleda de cerezos",
    "Pale Garden": "Jardín pálido",
}

STRUCTURE_LABELS_ES = {
    "Desert Pyramid": "Templo del desierto",
    "Jungle Temple": "Templo de la jungla",
    "Swamp Hut": "Cabaña del pantano",
    "Igloo": "Iglú",
    "Village": "Aldea",
    "Ocean Ruin": "Ruinas oceánicas",
    "Shipwreck": "Naufragio",
    "Ocean Monument": "Monumento oceánico",
    "Woodland Mansion": "Mansión del bosque",
    "Pillager Outpost": "Puesto de saqueadores",
    "Ruined Portal": "Portal en ruinas",
    "Nether Ruined Portal": "Portal en ruinas del Nether",
    "Ancient City": "Ciudad antigua",
    "Buried Treasure": "Tesoro enterrado",
    "Mineshaft": "Mina",
    "Ravine": "Barranco",
    "Lava Lake": "Lago de lava",
    "Stronghold": "Fortaleza",
    "Desert Well": "Pozo del desierto",
    "Amethyst Geode": "Geoda de amatista",
    "Nether Fortress": "Fortaleza del Nether",
    "Bastion": "Bastión",
    "End City": "Ciudad del End",
    "Trail Ruins": "Ruinas del sendero",
    "Trial Chambers": "Cámaras de prueba",
    "Overworld Fossil (Coal)": "Fósil del Overworld (carbón)",
    "Overworld Fossil (Diamond)": "Fósil del Overworld (diamante)",
    "Nether Fossil": "Fósil del Nether",
}


class SearchWorker(QThread):
    progress = Signal(int, int)
    completed = Signal(object, bool)
    failed = Signal(str)

    def __init__(self, options: dict[str, Any]) -> None:
        super().__init__()
        self.options = options
        self.cancel_requested = Event()

    def request_stop(self) -> None:
        self.cancel_requested.set()

    def run(self) -> None:
        try:
            results = search_seeds(
                **self.options,
                progress=lambda done, total: self.progress.emit(done, total),
                cancel_event=self.cancel_requested,
            )
            self.completed.emit(results, self.cancel_requested.is_set())
        except (EngineError, OSError, ValueError, RuntimeError) as exc:
            self.failed.emit(str(exc))


class SeedExplorer(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("BedrockSeed3D")
        self.setMinimumSize(1040, 700)
        self.resize(1420, 920)
        self.setWindowIcon(QIcon(str(resource_path("assets/bedrockseed3d.svg"))))
        self.results: list[dict] = []
        self.worker: SearchWorker | None = None
        self.engine: SeedEngine | None = None
        self.search_context: tuple[int, int, int, str] | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        root = QWidget()
        outer = QVBoxLayout(root)
        outer.setContentsMargins(22, 18, 22, 16)
        outer.setSpacing(14)

        header = QHBoxLayout()
        logo = QLabel()
        logo.setPixmap(
            QIcon(str(resource_path("assets/bedrockseed3d.svg"))).pixmap(52, 52)
        )
        logo.setFixedSize(52, 52)
        header.addWidget(logo)
        heading = QVBoxLayout()
        title = QLabel("BedrockSeed3D")
        title.setObjectName("appTitle")
        subtitle = QLabel(
            f"Explorador local de seeds · Minecraft Bedrock {MC_VERSION}"
        )
        subtitle.setObjectName("subtitle")
        heading.addWidget(title)
        heading.addWidget(subtitle)
        header.addLayout(heading, 1)
        self.engine_badge = QLabel("MOTOR NATIVO · LOCAL")
        self.engine_badge.setObjectName("statusBadge")
        header.addWidget(self.engine_badge, 0, Qt.AlignmentFlag.AlignVCenter)
        outer.addLayout(header)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(self._build_controls())

        workspace = QWidget()
        work_layout = QVBoxLayout(workspace)
        work_layout.setContentsMargins(0, 0, 0, 0)
        work_layout.setSpacing(12)
        map_card = self._card("MAPA DE BIOMAS", "Vista 2D · arrastra para mover, rueda para acercar")
        map_layout = map_card.layout()
        self.viewer = TerrainViewer()
        self.viewer.setMinimumHeight(300)
        map_layout.addWidget(self.viewer, 1)
        work_layout.addWidget(map_card, 3)

        results_card = self._card("SEEDS ENCONTRADAS", "Selecciona un resultado para actualizar el mapa")
        results_layout = results_card.layout()
        self.results_table = QTableWidget(0, 4)
        self.results_table.setHorizontalHeaderLabels(
            ["Seed", "Bioma", "Estructuras encontradas", "Coordenadas X / Z"]
        )
        self.results_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.results_table.setSelectionMode(
            QTableWidget.SelectionMode.SingleSelection
        )
        self.results_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.results_table.verticalHeader().hide()
        self.results_table.horizontalHeader().setStretchLastSection(True)
        self.results_table.currentCellChanged.connect(self._show_selected_map)
        results_layout.addWidget(self.results_table, 1)
        work_layout.addWidget(results_card, 2)

        splitter.addWidget(workspace)
        splitter.setSizes([340, 1040])
        outer.addWidget(splitter, 1)

        footer = QHBoxLayout()
        self.status_label = QLabel("Listo para buscar")
        self.status_label.setObjectName("statusLabel")
        footer.addWidget(self.status_label, 1)
        self.progress_label = QLabel("")
        self.progress_label.setObjectName("muted")
        footer.addWidget(self.progress_label)
        outer.addLayout(footer)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 1000)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(7)
        outer.addWidget(self.progress_bar)

        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(300)
        self.log.setPlaceholderText("El progreso y los errores aparecerán aquí.")
        self.log.setFixedHeight(76)
        outer.addWidget(self.log)
        self.setCentralWidget(root)
        self.setStyleSheet(
            """
            QMainWindow, QWidget { background:#0d1421; color:#e7edf5; font-family:"Segoe UI",sans-serif; font-size:13px; }
            #appTitle { font-size:25px; font-weight:700; color:#f3f7fb; }
            #subtitle, #muted { color:#91a2b8; }
            #statusBadge { color:#8ce4c1; background:#123126; border:1px solid #20573f; border-radius:12px; padding:6px 11px; font-size:10px; font-weight:700; letter-spacing:1px; }
            QFrame#card { background:#121c2b; border:1px solid #26354a; border-radius:12px; }
            QLabel#cardTitle { color:#9fb0c4; font-size:10px; font-weight:700; letter-spacing:1px; }
            QLabel#cardSubtitle { color:#71839a; font-size:11px; }
            QLineEdit, QComboBox, QListWidget, QTableWidget, QPlainTextEdit { background:#0d1624; border:1px solid #293950; border-radius:7px; padding:7px; selection-background-color:#157e69; }
            QLineEdit:focus, QComboBox:focus { border-color:#39bc91; }
            QListWidget::item { padding:5px 4px; border-radius:4px; }
            QListWidget::item:selected { background:#164c40; color:#e7fff5; }
            QTableWidget { gridline-color:#25344a; }
            QTableWidget::item { padding:7px; }
            QHeaderView::section { color:#aab8ca; background:#182438; border:0; border-bottom:1px solid #2b3c53; padding:9px 7px; font-size:11px; font-weight:600; }
            QPushButton { color:#dce7f1; background:#1b293d; border:1px solid #2d405b; border-radius:7px; padding:8px 11px; font-weight:600; }
            QPushButton:hover { background:#253950; border-color:#43617d; }
            QPushButton:disabled { color:#68788c; background:#172131; border-color:#243146; }
            QPushButton#primary { color:#071a15; background:#51d6a5; border:0; font-weight:700; padding:10px 12px; }
            QPushButton#primary:hover { background:#73e5b9; }
            QPushButton#danger { color:#ffb5ab; background:#3a2328; border-color:#633840; }
            QProgressBar { background:#1b293d; border:0; border-radius:3px; }
            QProgressBar::chunk { background:#41d29d; border-radius:3px; }
            QSplitter::handle { background:#0d1421; width:10px; }
            QScrollArea { border:0; background:transparent; }
            """
        )

    @staticmethod
    def _card(title: str, subtitle: str = "") -> QFrame:
        card = QFrame()
        card.setObjectName("card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 12, 14, 14)
        layout.setSpacing(8)
        heading = QHBoxLayout()
        title_label = QLabel(title)
        title_label.setObjectName("cardTitle")
        heading.addWidget(title_label)
        if subtitle:
            subtitle_label = QLabel(subtitle)
            subtitle_label.setObjectName("cardSubtitle")
            heading.addWidget(subtitle_label, 1, Qt.AlignmentFlag.AlignRight)
        layout.addLayout(heading)
        return card

    def _build_controls(self) -> QWidget:
        contents = QWidget()
        layout = QVBoxLayout(contents)
        layout.setContentsMargins(0, 0, 8, 0)
        layout.setSpacing(11)

        search_card = self._card("PARÁMETROS DE BÚSQUEDA")
        form = QFormLayout()
        form.setVerticalSpacing(9)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        self.seed_input = QLineEdit("0")
        self.seed_input.setPlaceholderText("0–2⁶⁴−1")
        self.count_input = QLineEdit("1000000")
        self.count_input.setPlaceholderText("hasta 100 000 000")
        self.radius_input = QLineEdit("300")
        self.center_x_input = QLineEdit("0")
        self.center_z_input = QLineEdit("0")
        for field in (
            self.seed_input,
            self.count_input,
            self.radius_input,
            self.center_x_input,
            self.center_z_input,
        ):
            field.setMinimumWidth(90)
        form.addRow("Seed inicial", self.seed_input)
        form.addRow("Seeds a probar", self.count_input)
        form.addRow("Radio (bloques)", self.radius_input)
        coordinates = QWidget()
        coordinates_layout = QHBoxLayout(coordinates)
        coordinates_layout.setContentsMargins(0, 0, 0, 0)
        coordinates_layout.setSpacing(6)
        coordinates_layout.addWidget(QLabel("X"))
        coordinates_layout.addWidget(self.center_x_input)
        coordinates_layout.addWidget(QLabel("Z"))
        coordinates_layout.addWidget(self.center_z_input)
        form.addRow("Centro", coordinates)
        self.scale_combo = QComboBox()
        for scale in (16, 64, 256):
            self.scale_combo.addItem(f"1:{scale} bloques", scale)
        self.scale_combo.setCurrentIndex(1)
        form.addRow("Detalle del filtro", self.scale_combo)
        self.profile_combo = QComboBox()
        self.profile_combo.addItem("Moderno · 1.18–1.21", "modern")
        self.profile_combo.addItem("Histórico · experimental", "legacy")
        self.profile_combo.currentIndexChanged.connect(self._populate_versions)
        form.addRow("Perfil", self.profile_combo)
        self.version_combo = QComboBox()
        self.version_combo.currentIndexChanged.connect(
            self._sync_structure_availability
        )
        form.addRow("Versión Bedrock", self.version_combo)
        self._populate_versions()
        search_card.layout().addLayout(form)
        layout.addWidget(search_card)

        biome_card = self._card("BIOMAS", "Coincide con cualquiera")
        self.biome_list = self._make_list(BIOMES, BIOME_LABELS_ES)
        self.biome_list.setMinimumHeight(150)
        biome_card.layout().addWidget(self.biome_list)
        layout.addWidget(biome_card, 1)

        structure_card = self._card("ESTRUCTURAS", "Exige todas las seleccionadas")
        self.structure_list = self._make_list(STRUCTURES, STRUCTURE_LABELS_ES)
        self.structure_list.setMinimumHeight(140)
        self.structure_list.item(4).setSelected(True)
        self._sync_structure_availability()
        structure_card.layout().addWidget(self.structure_list)
        layout.addWidget(structure_card, 1)

        actions = QHBoxLayout()
        self.search_button = QPushButton("Buscar seeds")
        self.search_button.setObjectName("primary")
        self.search_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPlay)
        )
        self.search_button.clicked.connect(self._start_search)
        actions.addWidget(self.search_button, 1)
        self.stop_button = QPushButton("Detener")
        self.stop_button.setObjectName("danger")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self._stop_search)
        actions.addWidget(self.stop_button)
        layout.addLayout(actions)

        lower_actions = QHBoxLayout()
        self.export_button = QPushButton("Exportar CSV")
        self.export_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_DialogSaveButton)
        )
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self._export_csv)
        lower_actions.addWidget(self.export_button, 1)
        clear_button = QPushButton("Limpiar filtros")
        clear_button.clicked.connect(self._clear_filters)
        lower_actions.addWidget(clear_button)
        layout.addLayout(lower_actions)

        hint = QLabel(
            "El mapa muestra biomas en 2D. Las ubicaciones de estructuras son "
            "aproximaciones del motor; compruébalas en el juego."
        )
        hint.setWordWrap(True)
        hint.setObjectName("muted")
        layout.addWidget(hint)
        layout.addStretch(1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(contents)
        scroll.setMinimumWidth(300)
        scroll.setMaximumWidth(375)
        scroll.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        return scroll

    @staticmethod
    def _make_list(values: dict[str, int], labels: dict[str, str]) -> QListWidget:
        listing = QListWidget()
        listing.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        for name, value in values.items():
            item = QListWidgetItem(labels.get(name, name))
            item.setData(Qt.ItemDataRole.UserRole, value)
            if values is STRUCTURES:
                item.setIcon(SeedExplorer._structure_icon(value))
            listing.addItem(item)
        return listing

    @staticmethod
    def _structure_icon(structure_id: int) -> QIcon:
        glyphs = {
            1: "D", 2: "J", 3: "H", 4: "I", 5: "V", 6: "R",
            7: "S", 8: "M", 9: "W", 10: "P", 11: "O", 12: "N",
            13: "A", 14: "$", 15: "Mi", 16: "Rv", 17: "L",
            19: "W", 20: "G",
            18: "F", 22: "N", 23: "B", 24: "E", 27: "T", 28: "C",
            30: "FC", 31: "FD", 32: "FN",
        }
        colors = (
            "#d6b96e", "#6dbb75", "#668b76", "#d9e3ed", "#71c78a",
            "#47a8c8", "#668aab", "#53b6bc", "#a58b6f", "#e58b50",
            "#cb7956", "#9d81bb", "#b9a184", "#b85151", "#c18a4d",
            "#8e79ba", "#9c876b", "#d4a948", "#9c725e", "#d3ad52",
            "#84946b", "#bd7448", "#cfaf4b", "#9e87bc", "#e0b968",
            "#aa9782", "#d3ba7a", "#b5846c", "#8d7868", "#d8c0a0",
            "#b7806d", "#8c6881",
        )
        pixmap = QPixmap(24, 24)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor("#102033"), 1))
        painter.setBrush(QColor(colors[structure_id % len(colors)]))
        painter.drawEllipse(1, 1, 22, 22)
        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(
            pixmap.rect(),
            Qt.AlignmentFlag.AlignCenter,
            glyphs.get(structure_id, "?"),
        )
        painter.end()
        return QIcon(pixmap)

    def _populate_versions(self) -> None:
        if not hasattr(self, "version_combo"):
            return
        is_legacy = self.profile_combo.currentData() == "legacy"
        versions = LEGACY_VERSIONS if is_legacy else MODERN_VERSIONS
        previous = self.version_combo.currentData()
        with QSignalBlocker(self.version_combo):
            self.version_combo.clear()
            for version in versions:
                self.version_combo.addItem(version, version)
            if previous in versions:
                self.version_combo.setCurrentIndex(versions.index(previous))
            elif is_legacy:
                self.version_combo.setCurrentIndex(len(versions) - 1)
            elif MC_VERSION in versions:
                self.version_combo.setCurrentIndex(versions.index(MC_VERSION))
        self._sync_structure_availability()
        self.version_combo.setToolTip(
            "Perfil histórico: reglas antiguas del mismo motor; experimental y con menor precisión."
            if is_legacy
            else "Perfil actual del motor cubiomes-bedrock."
        )

    def _sync_structure_availability(self) -> None:
        if not hasattr(self, "structure_list") or not hasattr(self, "version_combo"):
            return
        version = str(self.version_combo.currentData() or "")
        for index in range(self.structure_list.count()):
            item = self.structure_list.item(index)
            structure_id = int(item.data(Qt.ItemDataRole.UserRole))
            available = structure_available_in_version(structure_id, version)
            item.setHidden(not available)
            if not available:
                item.setSelected(False)

    @staticmethod
    def _selected_ids(listing: QListWidget) -> tuple[int, ...]:
        return tuple(
            int(item.data(Qt.ItemDataRole.UserRole))
            for item in listing.selectedItems()
        )

    def _clear_filters(self) -> None:
        self.biome_list.clearSelection()
        self.structure_list.clearSelection()

    def _start_search(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            return
        try:
            seed, count, radius = parse_search_inputs(
                self.seed_input.text(),
                int(self.count_input.text()),
                int(self.radius_input.text()),
            )
            center_x = int(self.center_x_input.text())
            center_z = int(self.center_z_input.text())
            if not all(-(1 << 31) <= value < (1 << 31) for value in (center_x, center_z)):
                raise ValueError("Las coordenadas centrales deben caber en 32 bits.")
        except ValueError as exc:
            QMessageBox.warning(self, "Revisa los parámetros", str(exc))
            return

        options = {
            "first_seed": seed,
            "count": count,
            "center_x": center_x,
            "center_z": center_z,
            "radius": radius,
            "biome_ids": self._selected_ids(self.biome_list),
            "structure_ids": self._selected_ids(self.structure_list),
            "biome_scale": int(self.scale_combo.currentData()),
            "minecraft_version": str(self.version_combo.currentData()),
            "workers": min(os.cpu_count() or 1, 32),
        }
        if not options["biome_ids"] and not options["structure_ids"]:
            QMessageBox.warning(
                self, "Falta un filtro", "Selecciona al menos un bioma o una estructura."
            )
            return

        self.results = []
        self.search_context = (
            center_x,
            center_z,
            radius,
            options["minecraft_version"],
        )
        self.results_table.setRowCount(0)
        self.export_button.setEnabled(False)
        self.progress_bar.setRange(0, count)
        self.progress_bar.setValue(0)
        self.progress_label.setText(f"0 / {count:,}")
        self.status_label.setText("Preparando búsqueda…")
        self.search_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self._log(
            f"Búsqueda iniciada: {count:,} seeds, radio {radius:,}, "
            f"{options['workers']} procesos · Bedrock {options['minecraft_version']}."
        )
        self.worker = SearchWorker(options)
        self.worker.progress.connect(self._update_progress)
        self.worker.completed.connect(self._search_complete)
        self.worker.failed.connect(self._search_failed)
        self.worker.start()

    def _stop_search(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            self.stop_button.setEnabled(False)
            self.status_label.setText("Deteniendo al cerrar los lotes activos…")
            self._log("Cancelación solicitada; se esperan los lotes nativos activos.")
            self.worker.request_stop()

    def _update_progress(self, done: int, total: int) -> None:
        self.progress_bar.setValue(done)
        self.progress_label.setText(f"{done:,} / {total:,}")
        self.status_label.setText(f"Analizando seeds · {done / total:.0%}")

    def _search_complete(self, results: list[dict], cancelled: bool) -> None:
        self.results = results
        self.search_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.export_button.setEnabled(bool(results))
        count = int(self.count_input.text())
        self.progress_bar.setRange(0, count)
        self.progress_bar.setValue(min(count, self.progress_bar.value()))
        if not cancelled:
            self.progress_bar.setValue(count)
            self.progress_label.setText(f"{count:,} / {count:,}")
        self.status_label.setText(
            f"{'Búsqueda detenida' if cancelled else 'Búsqueda completada'} · "
            f"{len(results):,} resultados"
        )
        self._log(
            f"{'Búsqueda detenida' if cancelled else 'Búsqueda terminada'}: "
            f"{len(results):,} coincidencias."
        )
        visible_results = results[:5000]
        self.results_table.setUpdatesEnabled(False)
        self.results_table.blockSignals(True)
        self.results_table.setRowCount(len(visible_results))
        for row, result in enumerate(visible_results):
            structures = result["structures"]
            structure_names = [
                STRUCTURE_LABELS_ES.get(
                    STRUCTURE_NAMES.get(item["structure_id"], ""), "Estructura"
                )
                for item in structures
            ]
            structure_coordinates = [
                f"{name}: {item['structure_x']}, {item['structure_z']}"
                for name, item in zip(structure_names, structures)
            ]
            values = (
                str(result["seed"]),
                BIOME_LABELS_ES.get(BIOME_NAMES.get(result["biome_id"], ""), "—"),
                ", ".join(structure_names) if structure_names else "—",
                "; ".join(structure_coordinates) if structure_coordinates else "—",
            )
            for column, value in enumerate(values):
                self.results_table.setItem(row, column, QTableWidgetItem(value))
        self.results_table.resizeColumnsToContents()
        self.results_table.setUpdatesEnabled(True)
        self.results_table.blockSignals(False)
        if len(results) > len(visible_results):
            self._log("La tabla enseña las primeras 5.000; CSV exporta todos los resultados.")
        if results:
            self.results_table.blockSignals(True)
            self.results_table.setCurrentCell(0, 0)
            self.results_table.blockSignals(False)
            self._load_map(results[0])

    def _search_failed(self, error: str) -> None:
        self.search_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.status_label.setText("La búsqueda falló")
        self._log(f"Error de búsqueda: {error}")
        QMessageBox.critical(self, "Error de búsqueda", error)

    def _show_selected_map(self, row: int, _column: int, *_previous: int) -> None:
        if 0 <= row < min(len(self.results), 5000):
            self._load_map(self.results[row])

    def _load_map(self, result: dict) -> None:
        try:
            if self.engine is None:
                self.engine = SeedEngine()
            if self.search_context is None:
                raise ValueError("No hay parámetros guardados para mostrar el mapa.")
            center_x, center_z, radius, minecraft_version = self.search_context
            biome_map = self.engine.biome_map(
                result["seed"],
                center_x,
                center_z,
                radius,
                minecraft_version=minecraft_version,
            )
            markers = [
                {
                    "id": item["structure_id"],
                    "x": item["structure_x"],
                    "z": item["structure_z"],
                    "name": STRUCTURE_LABELS_ES.get(
                        STRUCTURE_NAMES.get(item["structure_id"], ""), "Estructura"
                    ),
                }
                for item in result["structures"]
            ]
            self.viewer.set_map(
                result["seed"],
                biome_map,
                center_x,
                center_z,
                radius,
                minecraft_version,
                markers,
            )
        except (EngineError, OSError, ValueError) as exc:
            self._log(f"No se pudo cargar el mapa: {exc}")

    def _export_csv(self) -> None:
        if not self.results:
            return
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar resultados",
            "bedrockseed3d-results.csv",
            "CSV (*.csv)",
        )
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as output:
                write_results_csv(self.results, output)
        except OSError as exc:
            QMessageBox.critical(self, "No se pudo exportar", str(exc))
            self._log(f"Error al exportar CSV: {exc}")
            return
        self._log(f"CSV guardado: {path}")

    def _log(self, message: str) -> None:
        self.log.appendPlainText(message)

    def closeEvent(self, event) -> None:
        if self.worker is not None and self.worker.isRunning():
            self.worker.request_stop()
            self.worker.wait()
        event.accept()


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("BedrockSeed3D")
    app.setOrganizationName("BedrockSeed3D")
    window = SeedExplorer()
    window.show()
    return app.exec()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
