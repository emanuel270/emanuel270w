from __future__ import annotations

import multiprocessing
import os
import sys
from typing import Any

from PySide6.QtCore import QThread, Signal, Qt
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.seed_engine import (
    BIOMES,
    BIOME_NAMES,
    MC_VERSION,
    STRUCTURES,
    STRUCTURE_NAMES,
    EngineError,
    SeedEngine,
    parse_search_inputs,
    search_seeds,
)
from src.terrain_viewer import TerrainViewer


class SearchWorker(QThread):
    progress = Signal(int, int)
    completed = Signal(object)
    failed = Signal(str)

    def __init__(self, options: dict[str, Any]) -> None:
        super().__init__()
        self.options = options

    def run(self) -> None:
        try:
            results = search_seeds(
                **self.options,
                progress=lambda done, total: self.progress.emit(done, total),
            )
            self.completed.emit(results)
        except (EngineError, OSError, ValueError, RuntimeError) as exc:
            self.failed.emit(str(exc))


class SeedExplorer(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("BedrockSeed3D")
        self.resize(1320, 880)
        self.results: list[dict] = []
        self.worker: SearchWorker | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        root = QWidget()
        outer = QVBoxLayout(root)
        outer.setContentsMargins(14, 14, 14, 14)

        title = QLabel("BEDROCK SEED 3D")
        title.setStyleSheet("font-size: 23px; font-weight: 700; color: #e2e8f0;")
        subtitle = QLabel(
            f"cubiomes-bedrock · Bedrock {self._version()} · generación local multiproceso"
        )
        subtitle.setStyleSheet("color: #94a3b8;")
        outer.addWidget(title)
        outer.addWidget(subtitle)

        splitter = QSplitter()
        splitter.addWidget(self._build_controls())

        right = QWidget()
        right_layout = QVBoxLayout(right)
        self.viewer = TerrainViewer()
        self.viewer.setMinimumHeight(340)
        right_layout.addWidget(self.viewer, 3)
        self.results_table = QTableWidget(0, 4)
        self.results_table.setHorizontalHeaderLabels(
            ["Seed", "Bioma encontrado", "Estructura", "X / Z"]
        )
        self.results_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.results_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.results_table.cellDoubleClicked.connect(self._show_selected_map)
        right_layout.addWidget(self.results_table, 2)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        outer.addWidget(splitter, 1)

        self.status_label = QLabel("Listo")
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 1000)
        self.progress_bar.setValue(0)
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumHeight(105)
        outer.addWidget(self.status_label)
        outer.addWidget(self.progress_bar)
        outer.addWidget(self.log)
        self.setCentralWidget(root)
        self.setStyleSheet(
            "QMainWindow, QWidget { background: #111827; color: #e5e7eb; }"
            "QGroupBox { border: 1px solid #334155; border-radius: 6px; margin-top: 10px; "
            "padding: 8px; font-weight: 600; }"
            "QLineEdit, QComboBox, QListWidget, QTableWidget, QTextEdit { "
            "background: #172235; border: 1px solid #334155; border-radius: 4px; "
            "padding: 5px; selection-background-color: #2563eb; }"
            "QPushButton { background: #2563eb; border: 0; border-radius: 5px; "
            "padding: 9px; font-weight: 600; }"
            "QPushButton:hover { background: #1d4ed8; }"
            "QHeaderView::section { background: #1e293b; padding: 5px; border: 0; }"
        )

    @staticmethod
    def _version() -> str:
        return MC_VERSION

    def _build_controls(self) -> QWidget:
        panel = QWidget()
        panel.setMinimumWidth(300)
        panel.setMaximumWidth(380)
        layout = QVBoxLayout(panel)
        search_group = QGroupBox("Búsqueda")
        form = QFormLayout(search_group)
        self.seed_input = QLineEdit("0")
        self.count_input = QLineEdit("1000000")
        self.radius_input = QLineEdit("300")
        self.center_x_input = QLineEdit("0")
        self.center_z_input = QLineEdit("0")
        for widget in (
            self.seed_input,
            self.count_input,
            self.radius_input,
            self.center_x_input,
            self.center_z_input,
        ):
            widget.setMaximumWidth(170)
        form.addRow("Seed inicial:", self.seed_input)
        form.addRow("Seeds a probar:", self.count_input)
        form.addRow("Radio (bloques):", self.radius_input)
        form.addRow("Centro X:", self.center_x_input)
        form.addRow("Centro Z:", self.center_z_input)
        self.scale_combo = QComboBox()
        for scale in (16, 64, 256):
            self.scale_combo.addItem(f"1:{scale} bloques", scale)
        self.scale_combo.setCurrentIndex(1)
        form.addRow("Muestreo biomas:", self.scale_combo)
        layout.addWidget(search_group)

        biome_group = QGroupBox("Biomas (cualquiera seleccionado)")
        biome_layout = QVBoxLayout(biome_group)
        self.biome_list = self._make_list(BIOMES)
        biome_layout.addWidget(self.biome_list)
        layout.addWidget(biome_group, 1)

        structure_group = QGroupBox("Estructuras (todas las seleccionadas)")
        structure_layout = QVBoxLayout(structure_group)
        self.structure_list = self._make_list(STRUCTURES)
        self.structure_list.item(4).setSelected(True)
        structure_layout.addWidget(self.structure_list)
        layout.addWidget(structure_group, 1)

        self.search_button = QPushButton("Generar y filtrar")
        self.search_button.clicked.connect(self._start_search)
        layout.addWidget(self.search_button)
        note = QLabel(
            "El muestreo 1:16 es más detallado; 1:256 es más rápido. "
            "Las estructuras se filtran por intentos viables del motor."
        )
        note.setWordWrap(True)
        note.setStyleSheet("color: #94a3b8;")
        layout.addWidget(note)
        return panel

    @staticmethod
    def _make_list(values: dict[str, int]) -> QListWidget:
        listing = QListWidget()
        listing.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        for name, value in values.items():
            item = QListWidgetItem(name)
            item.setData(Qt.ItemDataRole.UserRole, value)
            listing.addItem(item)
        return listing

    @staticmethod
    def _selected_ids(listing: QListWidget) -> tuple[int, ...]:
        return tuple(
            int(item.data(Qt.ItemDataRole.UserRole))
            for item in listing.selectedItems()
        )

    def _start_search(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            return
        try:
            seed, count, radius = parse_search_inputs(
                self.seed_input.text(),
                int(self.count_input.text()),
                int(self.radius_input.text()),
            )
            center_x, center_z = int(self.center_x_input.text()), int(self.center_z_input.text())
            if not (-(1 << 31) <= center_x < (1 << 31)) or not (
                -(1 << 31) <= center_z < (1 << 31)
            ):
                raise ValueError("Las coordenadas centrales deben caber en 32 bits.")
        except ValueError as exc:
            QMessageBox.warning(self, "Parámetros no válidos", str(exc))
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
            "workers": min(os.cpu_count() or 1, 32),
        }
        if not options["biome_ids"] and not options["structure_ids"]:
            QMessageBox.warning(
                self,
                "Falta un filtro",
                "Selecciona al menos un bioma o una estructura.",
            )
            return
        self.results = []
        self.results_table.setRowCount(0)
        self.progress_bar.setRange(0, count)
        self.progress_bar.setValue(0)
        self.search_button.setEnabled(False)
        self.status_label.setText("Preparando búsqueda…")
        self._log(
            f"Iniciando {count:,} seeds desde {seed}; radio {radius:,}; "
            f"{options['workers']} procesos."
        )
        self.worker = SearchWorker(options)
        self.worker.progress.connect(self._update_progress)
        self.worker.completed.connect(self._search_complete)
        self.worker.failed.connect(self._search_failed)
        self.worker.start()

    def _update_progress(self, done: int, total: int) -> None:
        self.progress_bar.setValue(done)
        self.status_label.setText(f"Comprobadas {done:,} / {total:,} seeds")

    def _search_complete(self, results: list[dict]) -> None:
        self.results = results
        self.search_button.setEnabled(True)
        self.progress_bar.setValue(self.progress_bar.maximum())
        self.status_label.setText(f"Completado · {len(results):,} resultados")
        self._log(f"Búsqueda terminada: {len(results):,} seeds coinciden.")
        shown = results[:5000]
        self.results_table.setRowCount(len(shown))
        for row, result in enumerate(shown):
            values = (
                str(result["seed"]),
                BIOME_NAMES.get(result["biome_id"], "—"),
                STRUCTURE_NAMES.get(result["structure_id"], "—"),
                f"{result['structure_x']}, {result['structure_z']}",
            )
            for column, value in enumerate(values):
                self.results_table.setItem(row, column, QTableWidgetItem(value))
        self.results_table.resizeColumnsToContents()
        if len(results) > len(shown):
            self._log("La tabla muestra los primeros 5.000; el total completo permanece en memoria.")
        if results:
            self._load_map(results[0]["seed"])

    def _search_failed(self, error: str) -> None:
        self.search_button.setEnabled(True)
        self.status_label.setText("La búsqueda falló")
        self._log(f"Error: {error}")
        QMessageBox.critical(self, "Error de búsqueda", error)

    def _show_selected_map(self, row: int, _column: int) -> None:
        if 0 <= row < min(len(self.results), 5000):
            self._load_map(self.results[row]["seed"])

    def _load_map(self, seed: int) -> None:
        try:
            radius = int(self.radius_input.text())
            center_x = int(self.center_x_input.text())
            center_z = int(self.center_z_input.text())
            biome_map = SeedEngine().biome_map(seed, center_x, center_z, radius)
        except (EngineError, OSError, ValueError) as exc:
            self._log(f"No se pudo actualizar el visor: {exc}")
            return
        self.viewer.set_map(seed, biome_map)

    def _log(self, message: str) -> None:
        self.log.append(message)


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("BedrockSeed3D")
    window = SeedExplorer()
    window.show()
    return app.exec()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
