"""Tests for spacing detection."""

from pageclone.extract.spacing import _classify_gap, _classify_spacing_value, _collect_spacing_values, _detect_scale


def test_collect_spacing_values_from_css():
    css = """
    .section { padding: 64px 0; margin-bottom: 32px; }
    .container { padding: 0 24px; }
    .grid { gap: 16px; }
    """
    values = _collect_spacing_values([css])
    assert len(values) > 0
    assert 64.0 in values
    assert 32.0 in values
    assert 24.0 in values
    assert 16.0 in values


def test_detect_scale():
    values = [4, 8, 16, 24, 32, 48, 64, 16, 24, 32]
    scale = _detect_scale(values)
    assert len(scale) > 0
    assert "16px" in scale


def test_detect_scale_empty():
    scale = _detect_scale([])
    assert len(scale) > 0  # Returns default scale


def test_classify_spacing_small():
    result = _classify_spacing_value("8px", "", "pt")
    assert result == "small"


def test_classify_spacing_medium():
    result = _classify_spacing_value("32px", "", "pt")
    assert result == "medium"


def test_classify_spacing_large():
    result = _classify_spacing_value("64px", "", "pt")
    assert result == "large"


def test_classify_gap_tight():
    result = _classify_gap("4px", "")
    assert result == "tight"


def test_classify_gap_medium():
    result = _classify_gap("16px", "")
    assert result == "medium"


def test_classify_gap_loose():
    result = _classify_gap("32px", "")
    assert result == "loose"
