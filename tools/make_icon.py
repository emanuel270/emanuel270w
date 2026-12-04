from __future__ import annotations

from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Code_Generated_Image.png"
ASSET_DIR = ROOT / "assets"


def create_icons(source: Path = SOURCE, asset_dir: Path = ASSET_DIR) -> None:
    asset_dir.mkdir(parents=True, exist_ok=True)
    with Image.open(source) as source_image:
        logo = source_image.convert("RGBA")
        logo.thumbnail((256, 256), Image.Resampling.LANCZOS)
        logo.save(asset_dir / "logo.png", optimize=True)
        logo.save(
            asset_dir / "app.ico",
            format="ICO",
            sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
        )


if __name__ == "__main__":
    create_icons()
