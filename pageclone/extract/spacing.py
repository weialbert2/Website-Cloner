"""Spacing system detection and estimation."""

from __future__ import annotations

import re
from collections import Counter

from bs4 import BeautifulSoup, Tag

from pageclone.output.schema import Section, SectionSpacing
from pageclone.utils.css_utils import SPACING_PROPERTIES, parse_inline_style


def detect_spacing(
    soup: BeautifulSoup,
    sections: list[Section],
    css_sheets: list[str],
) -> list[str]:
    """Detect the spacing system and apply spacing to sections.

    Returns the detected spacing scale.
    """
    all_values = _collect_spacing_values(css_sheets)
    spacing_scale = _detect_scale(all_values)

    body = soup.find("body")
    if not body:
        return spacing_scale

    section_tags = _get_section_tags(body, len(sections))

    for section, tag in zip(sections, section_tags):
        if tag is not None:
            section.spacing = _estimate_section_spacing(tag, spacing_scale)

    return spacing_scale


def _collect_spacing_values(css_sheets: list[str]) -> list[float]:
    """Collect all spacing values (in px) from CSS sheets."""
    values: list[float] = []

    for sheet in css_sheets:
        # Find all px values in spacing contexts
        for match in re.finditer(
            r"(?:margin|padding|gap)[\w-]*\s*:\s*([^;]+)",
            sheet,
            re.IGNORECASE,
        ):
            raw = match.group(1)
            for px_match in re.finditer(r"(\d+(?:\.\d+)?)\s*px", raw):
                val = float(px_match.group(1))
                if 0 < val < 500:  # Reasonable range
                    values.append(val)

        # Also grab rem values (assume 16px base)
        for match in re.finditer(
            r"(?:margin|padding|gap)[\w-]*\s*:\s*([^;]+)",
            sheet,
            re.IGNORECASE,
        ):
            raw = match.group(1)
            for rem_match in re.finditer(r"(\d+(?:\.\d+)?)\s*rem", raw):
                val = float(rem_match.group(1)) * 16
                if 0 < val < 500:
                    values.append(val)

    return values


def _detect_scale(values: list[float]) -> list[str]:
    """Detect a consistent spacing scale from collected values."""
    if not values:
        return ["4px", "8px", "16px", "24px", "32px", "48px", "64px"]

    # Round values to nearest 4px
    rounded = [round(v / 4) * 4 for v in values]
    counter = Counter(rounded)

    # Get most common values, sorted
    common = sorted(set(v for v, _ in counter.most_common(10) if v > 0))

    if not common:
        return ["4px", "8px", "16px", "24px", "32px", "48px", "64px"]

    return [f"{int(v)}px" for v in common]


def _estimate_section_spacing(tag: Tag, scale: list[str]) -> SectionSpacing:
    """Estimate spacing for a section based on its styles and content."""
    style = parse_inline_style(tag.get("style", ""))
    classes = tag.get("class", [])
    if isinstance(classes, str):
        classes = classes.split()
    class_str = " ".join(classes).lower()

    padding_top = _classify_spacing_value(
        style.get("padding-top", style.get("padding", "")),
        class_str,
        "py",
        "pt",
    )
    padding_bottom = _classify_spacing_value(
        style.get("padding-bottom", style.get("padding", "")),
        class_str,
        "py",
        "pb",
    )

    # Estimate element gap from gap property or spacing between children
    gap_value = style.get("gap", style.get("row-gap", ""))
    element_gap = _classify_gap(gap_value, class_str)

    return SectionSpacing(
        padding_top=padding_top,
        padding_bottom=padding_bottom,
        element_gap=element_gap,
    )


def _classify_spacing_value(
    css_value: str,
    class_str: str,
    *class_prefixes: str,
) -> str:
    """Classify a spacing value as small/medium/large."""
    # From CSS value
    px = _extract_px(css_value)
    if px is not None:
        if px <= 16:
            return "small"
        if px <= 48:
            return "medium"
        return "large"

    # From Tailwind-style classes
    for prefix in class_prefixes:
        for cls in class_str.split():
            if cls.startswith(f"{prefix}-"):
                try:
                    val = int(cls.split("-")[-1])
                    if val <= 4:
                        return "small"
                    if val <= 12:
                        return "medium"
                    return "large"
                except ValueError:
                    continue

    return "medium"


def _classify_gap(css_value: str, class_str: str) -> str:
    """Classify gap as tight/medium/loose."""
    px = _extract_px(css_value)
    if px is not None:
        if px <= 8:
            return "tight"
        if px <= 24:
            return "medium"
        return "loose"

    if "gap-" in class_str:
        for cls in class_str.split():
            if cls.startswith("gap-"):
                try:
                    val = int(cls.split("-")[-1])
                    if val <= 2:
                        return "tight"
                    if val <= 6:
                        return "medium"
                    return "loose"
                except ValueError:
                    continue

    return "medium"


def _extract_px(value: str) -> float | None:
    """Extract pixel value from a CSS value string."""
    if not value:
        return None
    match = re.search(r"(\d+(?:\.\d+)?)\s*px", value)
    if match:
        return float(match.group(1))
    match = re.search(r"(\d+(?:\.\d+)?)\s*rem", value)
    if match:
        return float(match.group(1)) * 16
    return None


def _get_section_tags(body: Tag, count: int) -> list[Tag | None]:
    """Map sections to DOM tags."""
    semantic = body.find_all(
        ["header", "nav", "section", "article", "aside", "footer"],
        recursive=False,
    )
    if semantic:
        tags: list[Tag | None] = list(semantic)
    else:
        wrapper = body
        direct_divs = [
            c for c in body.children
            if isinstance(c, Tag) and c.name in ("div", "main")
        ]
        if len(direct_divs) == 1:
            cc = sum(1 for c in direct_divs[0].children if isinstance(c, Tag) and c.name not in ("script", "style"))
            if cc > 1:
                wrapper = direct_divs[0]
        tags = [
            c for c in wrapper.children
            if isinstance(c, Tag) and c.name not in ("script", "style", "noscript", "link", "meta")
        ]
    while len(tags) < count:
        tags.append(None)
    return tags[:count]
