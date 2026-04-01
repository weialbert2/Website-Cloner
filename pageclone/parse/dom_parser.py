"""Parse HTML into a structured element tree."""

from __future__ import annotations

from bs4 import BeautifulSoup, NavigableString, Tag

from pageclone.output.schema import ElementNode
from pageclone.utils.css_utils import parse_inline_style

# Tags that are not meaningful for layout extraction
SKIP_TAGS = {
    "script", "style", "noscript", "meta", "link", "head",
    "br", "hr", "wbr", "template",
}

# Tags considered invisible/structural only
INVISIBLE_TAGS = {"html", "body", "main", "article", "aside"}

# Map tags to element types
TAG_TYPE_MAP = {
    "h1": "heading", "h2": "heading", "h3": "heading",
    "h4": "heading", "h5": "heading", "h6": "heading",
    "p": "paragraph", "span": "text", "strong": "text", "em": "text",
    "b": "text", "i": "text", "small": "text",
    "a": "link",
    "img": "image", "picture": "image", "svg": "icon",
    "video": "video", "audio": "audio",
    "button": "button",
    "input": "input", "textarea": "input", "select": "input",
    "form": "form",
    "ul": "list", "ol": "list", "li": "list_item",
    "table": "table", "tr": "table_row", "td": "table_cell", "th": "table_cell",
    "nav": "navigation",
    "header": "container", "footer": "container", "section": "container",
    "div": "container", "figure": "container", "figcaption": "text",
    "label": "text",
    "iframe": "embed",
}

HEADING_LEVELS = {"h1": 1, "h2": 2, "h3": 3, "h4": 4, "h5": 5, "h6": 6}


def parse_html(html: str) -> tuple[BeautifulSoup, list[ElementNode]]:
    """Parse HTML and return soup + flattened element tree."""
    soup = BeautifulSoup(html, "lxml")
    body = soup.find("body")
    if not body:
        body = soup

    elements = _build_tree(body)
    return soup, elements


def _build_tree(tag: Tag, depth: int = 0) -> list[ElementNode]:
    """Recursively build element nodes from a BS4 tag."""
    elements: list[ElementNode] = []

    for child in tag.children:
        if isinstance(child, NavigableString):
            text = child.strip()
            if text:
                elements.append(ElementNode(
                    tag="text",
                    element_type="text",
                    text=text,
                ))
            continue

        if not isinstance(child, Tag):
            continue

        tag_name = child.name.lower()
        if tag_name in SKIP_TAGS:
            continue

        element_type = TAG_TYPE_MAP.get(tag_name, "container")
        hierarchy_level = HEADING_LEVELS.get(tag_name, 0)

        # Extract text content
        text = _get_direct_text(child)

        # Extract attributes
        attrs: dict[str, str] = {}
        for key in ("href", "src", "alt", "title", "placeholder", "name", "id", "class", "data-src", "role", "aria-label"):
            val = child.get(key)
            if val:
                if isinstance(val, list):
                    attrs[key] = " ".join(val)
                else:
                    attrs[key] = str(val)

        # Parse inline styles
        inline_style = child.get("style", "")
        style_dict = parse_inline_style(inline_style) if inline_style else {}

        # Determine alignment from styles or classes
        alignment = _detect_alignment(child, style_dict)
        emphasis = _detect_emphasis(child, style_dict)

        # Build children recursively
        children = _build_tree(child, depth + 1)

        node = ElementNode(
            tag=tag_name,
            element_type=element_type,
            text=text if text else None,
            children=children,
            attributes=attrs,
            hierarchy_level=hierarchy_level,
            alignment=alignment,
            emphasis=emphasis,
        )
        elements.append(node)

    return elements


def _get_direct_text(tag: Tag) -> str:
    """Get the direct text content of a tag (not from children)."""
    texts: list[str] = []
    for child in tag.children:
        if isinstance(child, NavigableString):
            text = child.strip()
            if text:
                texts.append(text)
    return " ".join(texts)


def _detect_alignment(tag: Tag, style_dict: dict[str, str]) -> str | None:
    """Detect text/content alignment from styles or classes."""
    # From inline style
    text_align = style_dict.get("text-align")
    if text_align in ("left", "center", "right"):
        return text_align

    # From classes
    classes = tag.get("class", [])
    if isinstance(classes, str):
        classes = classes.split()

    class_str = " ".join(classes).lower()
    if "text-center" in class_str or "center" in class_str:
        return "center"
    if "text-right" in class_str or "text-end" in class_str:
        return "right"
    if "text-left" in class_str or "text-start" in class_str:
        return "left"

    return None


def _detect_emphasis(tag: Tag, style_dict: dict[str, str]) -> str | None:
    """Detect text emphasis (bold, regular, light)."""
    tag_name = tag.name.lower()
    if tag_name in ("strong", "b"):
        return "bold"

    weight = style_dict.get("font-weight", "")
    if weight in ("bold", "700", "800", "900"):
        return "bold"
    if weight in ("300", "200", "100", "lighter"):
        return "light"

    classes = tag.get("class", [])
    if isinstance(classes, str):
        classes = classes.split()
    class_str = " ".join(classes).lower()
    if "font-bold" in class_str or "fw-bold" in class_str:
        return "bold"
    if "font-light" in class_str or "fw-light" in class_str:
        return "light"

    return None
