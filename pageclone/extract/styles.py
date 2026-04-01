"""CSS style resolution and extraction."""

from __future__ import annotations

import re

from bs4 import BeautifulSoup, Tag

from pageclone.output.schema import (
    ElementNode,
    GlobalStyles,
    ResolvedStyles,
    Section,
)
from pageclone.utils.css_utils import (
    categorize_property,
    extract_rules,
    parse_inline_style,
    parse_stylesheet,
    selector_specificity,
)


class StyleResolver:
    """Resolves CSS styles for elements by combining external, internal, and inline styles."""

    def __init__(self, css_sheets: list[str]) -> None:
        self.rules: list[tuple[str, dict[str, str], tuple[int, int, int]]] = []
        for sheet_text in css_sheets:
            try:
                sheet = parse_stylesheet(sheet_text)
                for selector, props in extract_rules(sheet):
                    spec = selector_specificity(selector)
                    self.rules.append((selector, props, spec))
            except Exception:
                continue

        # Sort by specificity (lower first — later rules win on tie)
        self.rules.sort(key=lambda r: r[2])

    def resolve_for_tag(self, tag: Tag) -> ResolvedStyles:
        """Resolve all applicable styles for a given tag."""
        merged: dict[str, str] = {}

        # Apply matched CSS rules in specificity order
        for selector, props, _spec in self.rules:
            if _tag_matches_selector(tag, selector):
                merged.update(props)

        # Inline styles override everything
        inline = parse_inline_style(tag.get("style", ""))
        merged.update(inline)

        return _props_to_resolved(merged)

    def extract_global_styles(self, soup: BeautifulSoup) -> GlobalStyles:
        """Extract page-level global styles."""
        body = soup.find("body")
        html_tag = soup.find("html")

        body_styles: dict[str, str] = {}
        if body and isinstance(body, Tag):
            body_styles = self._get_tag_styles(body)
        if html_tag and isinstance(html_tag, Tag):
            html_styles = self._get_tag_styles(html_tag)
            # HTML styles are base, body overrides
            html_styles.update(body_styles)
            body_styles = html_styles

        # Collect all colors and fonts used
        all_colors: set[str] = set()
        all_font_sizes: set[str] = set()
        all_font_families: set[str] = set()

        for _selector, props, _spec in self.rules:
            for prop_name, prop_val in props.items():
                if _is_color_value(prop_val):
                    all_colors.add(prop_val)
                if prop_name == "font-size":
                    all_font_sizes.add(prop_val)
                if prop_name == "font-family":
                    all_font_families.add(prop_val)

        # Build typography info
        typography: dict[str, str] = {}
        if body_styles.get("font-family"):
            typography["font_family"] = body_styles["font-family"]
        elif all_font_families:
            typography["font_family"] = sorted(all_font_families, key=len)[0]
        if body_styles.get("font-size"):
            typography["base_font_size"] = body_styles["font-size"]
        if body_styles.get("line-height"):
            typography["base_line_height"] = body_styles["line-height"]

        # Build color info
        colors: dict[str, str] = {}
        if body_styles.get("color"):
            colors["text"] = body_styles["color"]
        if body_styles.get("background-color"):
            colors["background"] = body_styles["background-color"]

        # Detect max content width
        max_width = None
        for _selector, props, _spec in self.rules:
            mw = props.get("max-width")
            if mw and "px" in mw:
                max_width = mw
                break

        # Build typography scale
        typography_scale = [
            {"size": size} for size in sorted(all_font_sizes)
        ]

        return GlobalStyles(
            colors=colors,
            color_palette=sorted(all_colors),
            typography=typography,
            typography_scale=typography_scale,
            spacing_scale=[],  # Filled by spacing extractor
            max_content_width=max_width,
        )

    def _get_tag_styles(self, tag: Tag) -> dict[str, str]:
        """Get all resolved styles for a single tag."""
        merged: dict[str, str] = {}
        for selector, props, _spec in self.rules:
            if _tag_matches_selector(tag, selector):
                merged.update(props)
        inline = parse_inline_style(tag.get("style", ""))
        merged.update(inline)
        return merged


def apply_styles_to_sections(
    resolver: StyleResolver,
    soup: BeautifulSoup,
    sections: list[Section],
) -> None:
    """Apply resolved styles to all elements in sections."""
    body = soup.find("body")
    if not body:
        return

    # Get section tags
    section_tags = _get_section_tags_for_styles(body, len(sections))

    for section, tag in zip(sections, section_tags):
        if tag is None:
            continue
        # Section-level styles
        section.styles = resolver.resolve_for_tag(tag)
        # Element-level styles (recursive)
        _apply_styles_recursive(resolver, tag, section.elements)


def _apply_styles_recursive(
    resolver: StyleResolver,
    parent_tag: Tag,
    elements: list[ElementNode],
) -> None:
    """Recursively apply styles to element nodes."""
    child_tags = [
        c for c in parent_tag.children
        if isinstance(c, Tag) and c.name not in ("script", "style", "noscript")
    ]

    for i, element in enumerate(elements):
        if element.tag == "text":
            continue
        if i < len(child_tags):
            tag = child_tags[i]
            element.styles = resolver.resolve_for_tag(tag)
            if element.children and isinstance(tag, Tag):
                _apply_styles_recursive(resolver, tag, element.children)


def _get_section_tags_for_styles(body: Tag, count: int) -> list[Tag | None]:
    """Map sections to DOM tags for style extraction."""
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


def _props_to_resolved(props: dict[str, str]) -> ResolvedStyles:
    """Convert a flat dict of CSS properties to a ResolvedStyles object."""
    styles = ResolvedStyles()

    for name, value in props.items():
        category = categorize_property(name)
        if category == "colors":
            styles.colors[name] = value
        elif category == "typography":
            styles.typography[name] = value
        elif category == "spacing":
            styles.spacing[name] = value
        elif category == "borders":
            styles.borders[name] = value
        elif category == "dimensions":
            styles.dimensions[name] = value
        elif category == "background":
            styles.background[name] = value
        elif category == "shadows":
            styles.shadows.append(value)
        elif category == "layout":
            if name == "display":
                styles.display = value
            else:
                styles.extra[name] = value
        else:
            styles.extra[name] = value

    return styles


def _tag_matches_selector(tag: Tag, selector: str) -> bool:
    """Simple CSS selector matching (supports tag, .class, #id, and combinations)."""
    # Handle comma-separated selectors
    if "," in selector:
        return any(
            _tag_matches_selector(tag, s.strip())
            for s in selector.split(",")
        )

    # Handle descendant selectors (simplified — just check the last part)
    parts = selector.strip().split()
    if len(parts) > 1:
        # Check if the last part matches the tag
        return _matches_simple_selector(tag, parts[-1])

    return _matches_simple_selector(tag, selector.strip())


def _matches_simple_selector(tag: Tag, selector: str) -> bool:
    """Match a simple selector (no combinators) against a tag."""
    if not selector:
        return False

    # Universal selector
    if selector == "*":
        return True

    # Parse selector into parts
    # e.g., "div.class1.class2#id" → tag=div, classes=[class1, class2], id=id
    sel_tag = None
    sel_classes: list[str] = []
    sel_id = None

    # Extract ID
    if "#" in selector:
        parts = selector.split("#", 1)
        selector = parts[0]
        id_rest = parts[1]
        # ID might have classes after it
        if "." in id_rest:
            id_parts = id_rest.split(".")
            sel_id = id_parts[0]
            sel_classes.extend(id_parts[1:])
        else:
            sel_id = id_rest

    # Extract classes
    if "." in selector:
        class_parts = selector.split(".")
        if class_parts[0]:
            sel_tag = class_parts[0]
        sel_classes.extend(p for p in class_parts[1:] if p)
    elif selector:
        sel_tag = selector

    # Match tag name
    if sel_tag and tag.name != sel_tag:
        return False

    # Match ID
    if sel_id and tag.get("id") != sel_id:
        return False

    # Match classes
    if sel_classes:
        tag_classes = tag.get("class", [])
        if isinstance(tag_classes, str):
            tag_classes = tag_classes.split()
        for cls in sel_classes:
            if cls not in tag_classes:
                return False

    return True


def _is_color_value(value: str) -> bool:
    """Check if a CSS value looks like a color."""
    value = value.strip().lower()
    if value.startswith(("#", "rgb", "hsl")):
        return True
    # Common named colors
    named_colors = {
        "black", "white", "red", "blue", "green", "yellow", "orange",
        "purple", "pink", "gray", "grey", "transparent", "inherit",
    }
    return value in named_colors
