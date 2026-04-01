"""Element property extraction — type, text, hierarchy, alignment, width, emphasis."""

from __future__ import annotations

from bs4 import BeautifulSoup, Tag

from pageclone.output.schema import ElementNode, Section
from pageclone.parse.dom_parser import (
    HEADING_LEVELS,
    TAG_TYPE_MAP,
    _build_tree,
    _detect_alignment,
    _detect_emphasis,
    _get_direct_text,
)
from pageclone.utils.css_utils import parse_inline_style


def extract_elements_for_sections(
    soup: BeautifulSoup,
    sections: list[Section],
) -> None:
    """Populate each section with its extracted elements."""
    body = soup.find("body")
    if not body:
        return

    # Get section boundary tags
    section_tags = _get_section_tags(body, len(sections))

    for section, tag in zip(sections, section_tags):
        if tag is not None:
            section.elements = _extract_from_tag(tag)


def _get_section_tags(body: Tag, count: int) -> list[Tag | None]:
    """Map sections back to their DOM tags."""
    # Collect top-level meaningful children
    semantic = body.find_all(
        ["header", "nav", "section", "article", "aside", "footer"],
        recursive=False,
    )

    if semantic:
        tags: list[Tag | None] = list(semantic)
    else:
        wrapper = body
        # Check for single wrapper div
        direct_divs = [
            c for c in body.children
            if isinstance(c, Tag) and c.name in ("div", "main")
        ]
        if len(direct_divs) == 1:
            child_count = sum(
                1 for c in direct_divs[0].children
                if isinstance(c, Tag) and c.name not in ("script", "style", "noscript")
            )
            if child_count > 1:
                wrapper = direct_divs[0]

        tags = [
            c for c in wrapper.children
            if isinstance(c, Tag) and c.name not in ("script", "style", "noscript", "link", "meta")
        ]

    # Pad or trim to match section count
    while len(tags) < count:
        tags.append(None)
    return tags[:count]


def _extract_from_tag(tag: Tag) -> list[ElementNode]:
    """Extract element tree from a section tag."""
    return _build_tree(tag)


def classify_button_style(tag: Tag) -> str:
    """Determine button style variant: filled, outline, or ghost."""
    classes = tag.get("class", [])
    if isinstance(classes, str):
        classes = classes.split()
    class_str = " ".join(classes).lower()

    style_dict = parse_inline_style(tag.get("style", ""))

    # Check for outline indicators
    if "outline" in class_str or "bordered" in class_str:
        return "outline"
    if style_dict.get("background") in ("transparent", "none"):
        return "ghost"
    if style_dict.get("background-color") in ("transparent", "none"):
        return "ghost"
    if "ghost" in class_str or "link" in class_str:
        return "ghost"

    return "filled"


def detect_element_width(tag: Tag) -> str:
    """Detect element width: full, container, or auto."""
    classes = tag.get("class", [])
    if isinstance(classes, str):
        classes = classes.split()
    class_str = " ".join(classes).lower()

    style_dict = parse_inline_style(tag.get("style", ""))

    width = style_dict.get("width", "")
    if width == "100%":
        return "full"

    if "w-full" in class_str or "col-12" in class_str or "w-100" in class_str:
        return "full"
    if "container" in class_str or "max-w-" in class_str:
        return "container"

    return "auto"
