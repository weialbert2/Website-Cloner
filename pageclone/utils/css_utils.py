"""CSS parsing and resolution utilities."""

from __future__ import annotations

import logging
import re

import cssutils

# Suppress cssutils verbose logging
cssutils.log.setLevel(logging.CRITICAL)


def parse_stylesheet(css_text: str) -> cssutils.css.CSSStyleSheet:
    """Parse a CSS string into a stylesheet object."""
    return cssutils.parseString(css_text)


def parse_inline_style(style_str: str) -> dict[str, str]:
    """Parse an inline style attribute into a dict."""
    if not style_str:
        return {}
    result: dict[str, str] = {}
    style = cssutils.parseStyle(style_str)
    for prop in style:
        result[prop.name] = prop.value
    return result


def extract_rules(sheet: cssutils.css.CSSStyleSheet) -> list[tuple[str, dict[str, str]]]:
    """Extract all rules from a stylesheet as (selector, properties) tuples."""
    rules: list[tuple[str, dict[str, str]]] = []
    for rule in sheet:
        if rule.type == rule.STYLE_RULE:
            props: dict[str, str] = {}
            for prop in rule.style:
                props[prop.name] = prop.value
            rules.append((rule.selectorText, props))
    return rules


def selector_specificity(selector: str) -> tuple[int, int, int]:
    """Calculate CSS selector specificity as (id, class, element) tuple."""
    ids = len(re.findall(r"#[\w-]+", selector))
    classes = len(re.findall(r"\.[\w-]+", selector))
    classes += len(re.findall(r"\[[\w-]", selector))
    classes += len(re.findall(r":[\w-]+(?!:)", selector))
    elements = len(re.findall(r"(?:^|[\s>+~])[\w]+", selector))
    elements -= len(re.findall(r"(?:^|[\s>+~])\*", selector))
    return (ids, classes, max(0, elements))


# Color-related properties
COLOR_PROPERTIES = {
    "color", "background-color", "border-color",
    "border-top-color", "border-right-color",
    "border-bottom-color", "border-left-color",
    "outline-color", "text-decoration-color",
}

# Typography-related properties
TYPOGRAPHY_PROPERTIES = {
    "font-family", "font-size", "font-weight", "font-style",
    "line-height", "letter-spacing", "text-transform",
    "text-decoration", "text-align",
}

# Spacing-related properties
SPACING_PROPERTIES = {
    "margin", "margin-top", "margin-right", "margin-bottom", "margin-left",
    "padding", "padding-top", "padding-right", "padding-bottom", "padding-left",
    "gap", "row-gap", "column-gap",
}

# Layout-related properties
LAYOUT_PROPERTIES = {
    "display", "flex-direction", "flex-wrap", "justify-content",
    "align-items", "align-content", "grid-template-columns",
    "grid-template-rows", "grid-gap", "position", "float",
}

# Border-related properties
BORDER_PROPERTIES = {
    "border", "border-top", "border-right", "border-bottom", "border-left",
    "border-radius", "border-width", "border-style",
}

# Dimension-related properties
DIMENSION_PROPERTIES = {
    "width", "height", "max-width", "max-height",
    "min-width", "min-height",
}

BACKGROUND_PROPERTIES = {
    "background", "background-color", "background-image",
    "background-size", "background-position", "background-repeat",
}

SHADOW_PROPERTIES = {"box-shadow", "text-shadow"}


def categorize_property(name: str) -> str:
    """Return the category of a CSS property."""
    if name in COLOR_PROPERTIES:
        return "colors"
    if name in TYPOGRAPHY_PROPERTIES:
        return "typography"
    if name in SPACING_PROPERTIES:
        return "spacing"
    if name in LAYOUT_PROPERTIES:
        return "layout"
    if name in BORDER_PROPERTIES:
        return "borders"
    if name in DIMENSION_PROPERTIES:
        return "dimensions"
    if name in BACKGROUND_PROPERTIES:
        return "background"
    if name in SHADOW_PROPERTIES:
        return "shadows"
    return "extra"
