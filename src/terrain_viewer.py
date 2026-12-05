from __future__ import annotations

import json

from PySide6.QtCore import QUrl
from PySide6.QtWebEngineWidgets import QWebEngineView

from src.paths import resource_path


class TerrainViewer(QWebEngineView):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._loaded = False
        self._pending_map: dict | None = None
        html_path = resource_path("assets/terrain_viewer.html")
        self.setHtml(
            html_path.read_text(encoding="utf-8"),
            QUrl.fromLocalFile(str(html_path.parent) + "/"),
        )
        self.loadFinished.connect(self._on_loaded)

    def set_map(
        self,
        seed: int,
        biome_map: dict,
        center_x: int,
        center_z: int,
        radius: int,
        minecraft_version: str,
        markers: list[dict],
    ) -> None:
        self._pending_map = {
            "seed": seed,
            "centerX": center_x,
            "centerZ": center_z,
            "radius": radius,
            "minecraftVersion": minecraft_version,
            "markers": markers,
            "biomes": biome_map["biomes"],
            "originX": biome_map["origin_x"],
            "originZ": biome_map["origin_z"],
            "stepBlocks": biome_map["step_blocks"],
        }
        if self._loaded:
            self._send_map()

    def _on_loaded(self, succeeded: bool) -> None:
        self._loaded = succeeded
        if succeeded and self._pending_map is not None:
            self._send_map()

    def _send_map(self) -> None:
        if self._pending_map is None:
            return
        payload = json.dumps(self._pending_map, separators=(",", ":"), allow_nan=False)
        self.page().runJavaScript(f"window.setBiomeMap({payload});")
