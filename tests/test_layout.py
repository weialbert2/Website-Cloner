"""Tests for layout detection."""

from bs4 import BeautifulSoup

from pageclone.extract.layout import _detect_layout


def test_detect_grid_layout():
    html = '<div style="display: grid; grid-template-columns: repeat(3, 1fr);"><div>1</div><div>2</div><div>3</div></div>'
    soup = BeautifulSoup(html, "lxml")
    tag = soup.find("div")
    layout = _detect_layout(tag)

    assert layout.layout_type == "grid"
    assert layout.column_count == 3


def test_detect_flex_row_layout():
    html = '<div style="display: flex;"><div>1</div><div>2</div><div>3</div></div>'
    soup = BeautifulSoup(html, "lxml")
    tag = soup.find("div")
    layout = _detect_layout(tag)

    assert layout.layout_type == "flex"
    assert layout.flex_direction == "row"


def test_detect_flex_column_layout():
    html = '<div style="display: flex; flex-direction: column;"><div>1</div><div>2</div></div>'
    soup = BeautifulSoup(html, "lxml")
    tag = soup.find("div")
    layout = _detect_layout(tag)

    assert layout.layout_type == "stacked"


def test_detect_split_layout():
    html = "<div><div>Left</div><div>Right</div></div>"
    soup = BeautifulSoup(html, "lxml")
    tag = soup.find("div")
    layout = _detect_layout(tag)

    assert layout.layout_type == "split"
    assert layout.column_count == 2


def test_detect_stacked_layout_single_child():
    html = "<div><p>Only child</p></div>"
    soup = BeautifulSoup(html, "lxml")
    tag = soup.find("div")
    layout = _detect_layout(tag)

    assert layout.layout_type == "stacked"
    assert layout.column_count == 1


def test_detect_center_alignment():
    html = '<div style="text-align: center;"><p>Centered</p></div>'
    soup = BeautifulSoup(html, "lxml")
    tag = soup.find("div")
    layout = _detect_layout(tag)

    assert layout.content_alignment == "center"


def test_detect_grid_from_class():
    html = '<div class="grid grid-cols-4"><div>1</div><div>2</div><div>3</div><div>4</div></div>'
    soup = BeautifulSoup(html, "lxml")
    tag = soup.find("div")
    layout = _detect_layout(tag)

    assert layout.layout_type == "grid"
    assert layout.column_count == 4
