"""Handle screenshot-based input."""

from __future__ import annotations

from pathlib import Path

from pageclone.output.schema import PageContent


def load_screenshot(path: str) -> PageContent:
    """Validate and load a screenshot file path.

    Since we can't extract HTML from a screenshot without OCR/vision,
    this creates a minimal PageContent with the screenshot path stored.
    The pipeline will use this to note that visual reference is available.
    """
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Screenshot not found: {path}")

    suffix = file_path.suffix.lower()
    if suffix not in (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"):
        raise ValueError(f"Unsupported image format: {suffix}")

    # Validate it's a real image using Pillow
    from PIL import Image

    img = Image.open(file_path)
    img.verify()

    return PageContent(
        html="",
        css_sheets=[],
        asset_urls=[],
        base_url="",
        screenshot_path=str(file_path.resolve()),
    )
