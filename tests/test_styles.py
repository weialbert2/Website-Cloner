"""Tests for style extraction."""

from bs4 import BeautifulSoup

from pageclone.extract.styles import StyleResolver


def test_style_resolver_parses_css():
    css = "body { color: #333; font-size: 16px; }"
    resolver = StyleResolver([css])
    assert len(resolver.rules) > 0


def test_style_resolver_resolves_tag_styles():
    css = "p { color: red; font-size: 14px; }"
    resolver = StyleResolver([css])

    html = "<html><body><p>Hello</p></body></html>"
    soup = BeautifulSoup(html, "lxml")
    p = soup.find("p")
    styles = resolver.resolve_for_tag(p)

    assert styles.colors.get("color") == "red"
    assert styles.typography.get("font-size") == "14px"


def test_style_resolver_class_matching():
    css = ".highlight { color: blue; }"
    resolver = StyleResolver([css])

    html = '<html><body><span class="highlight">Text</span></body></html>'
    soup = BeautifulSoup(html, "lxml")
    span = soup.find("span")
    styles = resolver.resolve_for_tag(span)

    assert styles.colors.get("color") == "blue"


def test_style_resolver_id_matching():
    css = "#main { background-color: #fff; }"
    resolver = StyleResolver([css])

    html = '<html><body><div id="main">Content</div></body></html>'
    soup = BeautifulSoup(html, "lxml")
    div = soup.find("div")
    styles = resolver.resolve_for_tag(div)

    assert styles.colors.get("background-color") == "#fff"


def test_inline_styles_override():
    css = "p { color: red; }"
    resolver = StyleResolver([css])

    html = '<html><body><p style="color: blue;">Text</p></body></html>'
    soup = BeautifulSoup(html, "lxml")
    p = soup.find("p")
    styles = resolver.resolve_for_tag(p)

    assert styles.colors.get("color") == "blue"


def test_extract_global_styles():
    css = """
    body { font-family: Inter, sans-serif; font-size: 16px; color: #333; background-color: #fff; }
    .container { max-width: 1200px; }
    h1 { font-size: 48px; }
    h2 { font-size: 36px; }
    p { font-size: 16px; }
    """
    resolver = StyleResolver([css])

    html = "<html><body><h1>Title</h1></body></html>"
    soup = BeautifulSoup(html, "lxml")
    global_styles = resolver.extract_global_styles(soup)

    assert global_styles.typography.get("font_family") is not None
    assert global_styles.colors.get("text") == "#333"
    assert global_styles.max_content_width == "1200px"


def test_multiple_css_sheets():
    css1 = "p { color: red; }"
    css2 = "p { font-weight: bold; }"
    resolver = StyleResolver([css1, css2])

    html = "<html><body><p>Text</p></body></html>"
    soup = BeautifulSoup(html, "lxml")
    p = soup.find("p")
    styles = resolver.resolve_for_tag(p)

    assert styles.colors.get("color") == "red"
    assert styles.typography.get("font-weight") == "bold"
