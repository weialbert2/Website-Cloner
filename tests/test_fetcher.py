"""Tests for URL fetcher (unit tests with mocked requests)."""

from unittest.mock import MagicMock, patch

from pageclone.fetch.fetcher import fetch_page


@patch("pageclone.fetch.fetcher.requests.get")
def test_fetch_page_returns_page_content(mock_get):
    """Test that fetch_page returns a PageContent with HTML and CSS."""
    html = """
    <html>
    <head>
        <title>Test</title>
        <style>body { color: red; }</style>
    </head>
    <body><h1>Hello</h1></body>
    </html>
    """
    mock_response = MagicMock()
    mock_response.text = html
    mock_response.raise_for_status = MagicMock()
    mock_get.return_value = mock_response

    result = fetch_page("https://example.com")

    assert result.html == html
    assert len(result.css_sheets) >= 1  # Inline style
    assert result.base_url == "https://example.com"


@patch("pageclone.fetch.fetcher.requests.get")
def test_fetch_page_extracts_asset_urls(mock_get):
    """Test that image URLs are extracted."""
    html = """
    <html><body>
        <img src="/img/photo.jpg" alt="Photo">
        <img src="https://cdn.example.com/banner.png" alt="Banner">
    </body></html>
    """
    mock_response = MagicMock()
    mock_response.text = html
    mock_response.raise_for_status = MagicMock()
    mock_get.return_value = mock_response

    result = fetch_page("https://example.com")

    assert len(result.asset_urls) == 2


@patch("pageclone.fetch.fetcher.requests.get")
def test_fetch_normalizes_url(mock_get):
    """Test that URLs without scheme get https:// prepended."""
    mock_response = MagicMock()
    mock_response.text = "<html><body></body></html>"
    mock_response.raise_for_status = MagicMock()
    mock_get.return_value = mock_response

    fetch_page("example.com")

    call_args = mock_get.call_args
    assert call_args[0][0] == "https://example.com"
