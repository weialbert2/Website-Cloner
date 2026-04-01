"""Segment a page into ordered sections."""

from __future__ import annotations

import re
from bs4 import BeautifulSoup, Tag

from pageclone.output.schema import Section, SectionLayout, SectionSpacing

# Section type detection patterns (class/id substrings → section type)
SECTION_PATTERNS: list[tuple[str, str]] = [
    (r"header|navbar|nav-bar|topbar|top-bar", "header"),
    (r"hero|banner|jumbotron|masthead|splash", "hero"),
    (r"trust|badge|partner|logo-bar|as-seen|featured-in", "trust_badges"),
    (r"product|item|shop|catalog|merchandise", "product_module"),
    (r"bundle|package|combo|deal|offer|pricing", "bundles"),
    (r"testimonial|review|social-proof|rating|customer", "social_proof"),
    (r"feature|benefit|highlight|usp|why-us|advantage", "features"),
    (r"faq|accordion|question|help|support", "faq"),
    (r"footer|bottom-bar|site-info", "footer"),
    (r"cart|drawer|sidebar-cart|mini-cart|basket", "cart_drawer"),
    (r"mobile-menu|hamburger-menu|off-canvas|slide-menu", "mobile_menu"),
    (r"cta|call-to-action|signup|subscribe|newsletter", "cta"),
    (r"about|story|mission|who-we-are", "about"),
    (r"contact|get-in-touch|reach-us", "contact"),
    (r"gallery|portfolio|showcase|slider|carousel", "gallery"),
    (r"blog|article|post|news", "blog"),
    (r"stats|counter|numbers|metrics", "stats"),
    (r"team|staff|people|members", "team"),
    (r"comparison|vs|versus|compare", "comparison"),
    (r"video|media|embed", "media"),
]


def segment_page(soup: BeautifulSoup) -> list[Section]:
    """Segment a parsed page into ordered sections."""
    body = soup.find("body")
    if not body:
        return []

    raw_sections = _find_section_boundaries(body)
    sections: list[Section] = []

    for i, (tag, section_type) in enumerate(raw_sections, start=1):
        section_id = f"SECTION_{i:02d}_{section_type.upper()}"
        sections.append(Section(
            id=section_id,
            section_type=section_type,
            order=i,
            layout=SectionLayout(),
            spacing=SectionSpacing(),
        ))

    # Ensure header is first if detected
    _reorder_known_sections(sections)

    return sections


def _find_section_boundaries(body: Tag) -> list[tuple[Tag, str]]:
    """Find top-level section boundaries and classify them."""
    sections: list[tuple[Tag, str]] = []

    # Strategy 1: Look for semantic HTML5 elements
    semantic_tags = body.find_all(["header", "nav", "section", "article", "aside", "footer"], recursive=False)

    if semantic_tags:
        for tag in semantic_tags:
            section_type = _classify_tag(tag)
            sections.append((tag, section_type))
    else:
        # Strategy 2: Use direct children of body (or first major wrapper)
        wrapper = _find_main_wrapper(body)
        for child in wrapper.children:
            if not isinstance(child, Tag):
                continue
            if child.name in ("script", "style", "noscript", "link", "meta"):
                continue
            section_type = _classify_tag(child)
            sections.append((child, section_type))

    # If no sections found, treat body as single content section
    if not sections:
        sections.append((body, "content"))

    return sections


def _find_main_wrapper(body: Tag) -> Tag:
    """Find the main content wrapper (often a single div wrapping everything)."""
    direct_divs = [
        child for child in body.children
        if isinstance(child, Tag) and child.name in ("div", "main")
    ]

    # If body has a single wrapper div, look inside it
    if len(direct_divs) == 1:
        wrapper = direct_divs[0]
        children_count = sum(
            1 for c in wrapper.children
            if isinstance(c, Tag) and c.name not in ("script", "style", "noscript")
        )
        if children_count > 1:
            return wrapper

    return body


def _classify_tag(tag: Tag) -> str:
    """Classify a tag into a section type based on its attributes and content."""
    tag_name = tag.name.lower()

    # Direct semantic mapping
    if tag_name == "header":
        return "header"
    if tag_name == "footer":
        return "footer"
    if tag_name == "nav":
        return "header"

    # Check class and id against patterns
    classes = tag.get("class", [])
    if isinstance(classes, str):
        classes = classes.split()
    class_str = " ".join(classes).lower()
    tag_id = (tag.get("id") or "").lower()
    combined = f"{class_str} {tag_id}"

    for pattern, section_type in SECTION_PATTERNS:
        if re.search(pattern, combined):
            return section_type

    # Content-based heuristics
    return _classify_by_content(tag)


def _classify_by_content(tag: Tag) -> str:
    """Classify a section by analyzing its content."""
    # Check for hero indicators: large heading + CTA button
    h1 = tag.find("h1")
    if h1:
        buttons = tag.find_all(["button", "a"])
        has_cta = any(
            _looks_like_button(b) for b in buttons
        )
        if has_cta:
            return "hero"

    # Check for form elements
    if tag.find("form"):
        return "contact"

    # Check for image grids
    images = tag.find_all("img")
    if len(images) >= 3:
        return "gallery"

    # Check for FAQ-like structure (details/summary or accordion)
    if tag.find("details") or tag.find("summary"):
        return "faq"

    # Check for list of items (potential features or benefits)
    items = tag.find_all(["li", "article"])
    if len(items) >= 3:
        headings = tag.find_all(["h2", "h3", "h4"])
        if headings:
            return "features"

    return "content"


def _looks_like_button(tag: Tag) -> bool:
    """Check if a tag looks like a CTA button."""
    if tag.name == "button":
        return True
    classes = tag.get("class", [])
    if isinstance(classes, str):
        classes = classes.split()
    class_str = " ".join(classes).lower()
    return any(kw in class_str for kw in ("btn", "button", "cta"))


def _reorder_known_sections(sections: list[Section]) -> None:
    """Ensure header is first and footer is last."""
    # Move header to front
    for i, s in enumerate(sections):
        if s.section_type == "header" and i > 0:
            sections.insert(0, sections.pop(i))
            break

    # Move footer to end
    for i, s in enumerate(sections):
        if s.section_type == "footer" and i < len(sections) - 1:
            sections.append(sections.pop(i))
            break

    # Re-number
    for i, s in enumerate(sections, start=1):
        s.order = i
        s.id = f"SECTION_{i:02d}_{s.section_type.upper()}"
