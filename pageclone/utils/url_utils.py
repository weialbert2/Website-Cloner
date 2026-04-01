"""URL normalization and resolution utilities."""

from urllib.parse import urljoin, urlparse


def normalize_url(url: str) -> str:
    """Ensure URL has a scheme."""
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    return url


def resolve_url(base: str, relative: str) -> str:
    """Resolve a relative URL against a base URL."""
    return urljoin(base, relative)


def get_domain(url: str) -> str:
    """Extract the domain from a URL."""
    parsed = urlparse(normalize_url(url))
    return parsed.netloc


def is_same_domain(url: str, base_url: str) -> bool:
    """Check if a URL belongs to the same domain as the base URL."""
    return get_domain(url) == get_domain(base_url)
