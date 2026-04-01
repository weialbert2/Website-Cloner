"""Tests for DOM parser."""

from pathlib import Path

from pageclone.parse.dom_parser import parse_html


FIXTURE_DIR = Path(__file__).parent / "fixtures"


def test_parse_html_returns_soup_and_elements():
    html = (FIXTURE_DIR / "simple_page.html").read_text()
    soup, elements = parse_html(html)

    assert soup is not None
    assert len(elements) > 0


def test_parse_detects_headings():
    html = "<html><body><h1>Title</h1><h2>Subtitle</h2></body></html>"
    soup, elements = parse_html(html)

    headings = [e for e in elements if e.element_type == "heading"]
    assert len(headings) == 2
    assert headings[0].hierarchy_level == 1
    assert headings[1].hierarchy_level == 2


def test_parse_detects_links():
    html = '<html><body><a href="/about">About</a></body></html>'
    soup, elements = parse_html(html)

    links = [e for e in elements if e.element_type == "link"]
    assert len(links) == 1
    assert links[0].attributes.get("href") == "/about"


def test_parse_detects_images():
    html = '<html><body><img src="test.jpg" alt="Test"></body></html>'
    soup, elements = parse_html(html)

    images = [e for e in elements if e.element_type == "image"]
    assert len(images) == 1
    assert images[0].attributes.get("alt") == "Test"


def test_parse_detects_buttons():
    html = "<html><body><button>Click Me</button></body></html>"
    soup, elements = parse_html(html)

    buttons = [e for e in elements if e.element_type == "button"]
    assert len(buttons) == 1
    assert buttons[0].text == "Click Me"


def test_parse_detects_alignment():
    html = '<html><body><div style="text-align: center">Centered</div></body></html>'
    soup, elements = parse_html(html)

    centered = [e for e in elements if e.alignment == "center"]
    assert len(centered) >= 1


def test_parse_detects_emphasis():
    html = "<html><body><strong>Bold text</strong></body></html>"
    soup, elements = parse_html(html)

    bold = [e for e in elements if e.emphasis == "bold"]
    assert len(bold) >= 1


def test_parse_skips_script_tags():
    html = "<html><body><script>var x = 1;</script><p>Text</p></body></html>"
    soup, elements = parse_html(html)

    # Should not include script element
    assert all(e.tag != "script" for e in elements)


def test_parse_full_page():
    html = (FIXTURE_DIR / "simple_page.html").read_text()
    soup, elements = parse_html(html)

    # Should find header, sections, footer
    tags = [e.tag for e in elements]
    assert "header" in tags
    assert "footer" in tags
    # Should have multiple section elements
    section_count = tags.count("section")
    assert section_count >= 3
