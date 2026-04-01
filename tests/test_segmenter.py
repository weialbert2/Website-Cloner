"""Tests for page segmenter."""

from pathlib import Path

from bs4 import BeautifulSoup

from pageclone.parse.segmenter import segment_page


FIXTURE_DIR = Path(__file__).parent / "fixtures"


def test_segment_detects_header_and_footer():
    html = (FIXTURE_DIR / "simple_page.html").read_text()
    soup = BeautifulSoup(html, "lxml")
    sections = segment_page(soup)

    types = [s.section_type for s in sections]
    assert "header" in types
    assert "footer" in types


def test_segment_header_is_first():
    html = (FIXTURE_DIR / "simple_page.html").read_text()
    soup = BeautifulSoup(html, "lxml")
    sections = segment_page(soup)

    assert sections[0].section_type == "header"


def test_segment_footer_is_last():
    html = (FIXTURE_DIR / "simple_page.html").read_text()
    soup = BeautifulSoup(html, "lxml")
    sections = segment_page(soup)

    assert sections[-1].section_type == "footer"


def test_segment_ids_are_sequential():
    html = (FIXTURE_DIR / "simple_page.html").read_text()
    soup = BeautifulSoup(html, "lxml")
    sections = segment_page(soup)

    for i, s in enumerate(sections, start=1):
        assert s.order == i
        assert s.id.startswith(f"SECTION_{i:02d}_")


def test_segment_detects_hero():
    html = (FIXTURE_DIR / "simple_page.html").read_text()
    soup = BeautifulSoup(html, "lxml")
    sections = segment_page(soup)

    types = [s.section_type for s in sections]
    assert "hero" in types


def test_segment_detects_product_section():
    html = (FIXTURE_DIR / "simple_page.html").read_text()
    soup = BeautifulSoup(html, "lxml")
    sections = segment_page(soup)

    types = [s.section_type for s in sections]
    assert "product_module" in types


def test_segment_detects_faq():
    html = (FIXTURE_DIR / "simple_page.html").read_text()
    soup = BeautifulSoup(html, "lxml")
    sections = segment_page(soup)

    types = [s.section_type for s in sections]
    assert "faq" in types


def test_segment_detects_testimonials():
    html = (FIXTURE_DIR / "simple_page.html").read_text()
    soup = BeautifulSoup(html, "lxml")
    sections = segment_page(soup)

    types = [s.section_type for s in sections]
    assert "social_proof" in types


def test_segment_minimal_page():
    html = "<html><body><div>Hello World</div></body></html>"
    soup = BeautifulSoup(html, "lxml")
    sections = segment_page(soup)

    assert len(sections) >= 1


def test_segment_empty_body():
    html = "<html><body></body></html>"
    soup = BeautifulSoup(html, "lxml")
    sections = segment_page(soup)

    # Should handle gracefully
    assert isinstance(sections, list)
