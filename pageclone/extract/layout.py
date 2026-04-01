"""Layout pattern detection for page sections."""

from __future__ import annotations

from bs4 import BeautifulSoup, Tag

from pageclone.output.schema import Section, SectionLayout
from pageclone.utils.css_utils import parse_inline_style


def detect_layouts(soup: BeautifulSoup, sections: list[Section]) -> None:
    """Detect and assign layout patterns to all sections."""
    body = soup.find("body")
    if not body:
        return

    section_tags = _get_section_tags(body, len(sections))

    for section, tag in zip(sections, section_tags):
        if tag is not None:
            section.layout = _detect_layout(tag)


def _detect_layout(tag: Tag) -> SectionLayout:
    """Detect the layout pattern of a section tag."""
    style = parse_inline_style(tag.get("style", ""))
    classes = tag.get("class", [])
    if isinstance(classes, str):
        classes = classes.split()
    class_str = " ".join(classes).lower()

    display = style.get("display", "")
    children = _get_meaningful_children(tag)
    child_count = len(children)

    # Detect grid
    if display == "grid" or "grid" in class_str:
        cols = _detect_grid_columns(tag, style, class_str)
        return SectionLayout(
            layout_type="grid",
            column_count=cols,
            content_alignment=_detect_content_alignment(style, class_str),
            grid_template=style.get("grid-template-columns"),
        )

    # Detect flex
    if display == "flex" or "flex" in class_str or "d-flex" in class_str:
        direction = style.get("flex-direction", "")
        if "column" in direction or "flex-col" in class_str:
            return SectionLayout(
                layout_type="stacked",
                column_count=1,
                content_alignment=_detect_content_alignment(style, class_str),
                flex_direction="column",
            )
        else:
            return SectionLayout(
                layout_type="flex",
                column_count=child_count,
                content_alignment=_detect_content_alignment(style, class_str),
                flex_direction="row",
            )

    # Detect split (exactly 2 meaningful children)
    if child_count == 2:
        return SectionLayout(
            layout_type="split",
            column_count=2,
            content_alignment=_detect_content_alignment(style, class_str),
        )

    # Detect grid from class patterns (Bootstrap, Tailwind)
    grid_cols = _detect_grid_from_classes(class_str, children)
    if grid_cols > 1:
        return SectionLayout(
            layout_type="grid",
            column_count=grid_cols,
            content_alignment=_detect_content_alignment(style, class_str),
        )

    # Default: stacked
    return SectionLayout(
        layout_type="stacked",
        column_count=1,
        content_alignment=_detect_content_alignment(style, class_str),
    )


def _get_meaningful_children(tag: Tag) -> list[Tag]:
    """Get non-script/style child tags."""
    return [
        c for c in tag.children
        if isinstance(c, Tag) and c.name not in ("script", "style", "noscript", "br", "hr")
    ]


def _detect_grid_columns(tag: Tag, style: dict[str, str], class_str: str) -> int:
    """Detect number of grid columns."""
    # From grid-template-columns
    template = style.get("grid-template-columns", "")
    if template:
        # Count repeat() or space-separated values
        if "repeat(" in template:
            import re
            match = re.search(r"repeat\((\d+)", template)
            if match:
                return int(match.group(1))
        return len(template.split())

    # From classes
    for i in range(12, 0, -1):
        if f"grid-cols-{i}" in class_str:
            return i

    children = _get_meaningful_children(tag)
    return max(1, len(children))


def _detect_grid_from_classes(class_str: str, children: list[Tag]) -> int:
    """Detect grid layout from Bootstrap/Tailwind column classes on children."""
    if not children:
        return 1

    # Check children for col-* classes
    col_count = 0
    for child in children:
        child_classes = child.get("class", [])
        if isinstance(child_classes, str):
            child_classes = child_classes.split()
        child_class_str = " ".join(child_classes).lower()

        if any(c.startswith("col-") or c.startswith("col ") for c in child_class_str.split()):
            col_count += 1

    if col_count >= 2:
        return col_count

    # Check parent for row class
    if "row" in class_str:
        return len(children)

    return 1


def _detect_content_alignment(style: dict[str, str], class_str: str) -> str:
    """Detect content alignment from styles/classes."""
    text_align = style.get("text-align", "")
    if text_align in ("center", "right", "left"):
        return text_align

    justify = style.get("justify-content", "")
    if justify == "center" or "justify-center" in class_str:
        return "center"
    if justify == "flex-end" or "justify-end" in class_str:
        return "right"

    if "text-center" in class_str or "mx-auto" in class_str:
        return "center"
    if "text-right" in class_str or "text-end" in class_str:
        return "right"

    return "left"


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
