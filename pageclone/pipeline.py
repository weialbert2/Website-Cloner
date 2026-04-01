"""Pipeline orchestrator — wires all stages together."""

from __future__ import annotations

from pathlib import Path

from pageclone.extract.elements import extract_elements_for_sections
from pageclone.extract.layout import detect_layouts
from pageclone.extract.spacing import detect_spacing
from pageclone.extract.styles import StyleResolver, apply_styles_to_sections
from pageclone.fetch.fetcher import fetch_page
from pageclone.fetch.screenshot import load_screenshot
from pageclone.output.json_writer import write_json
from pageclone.output.prompt_compiler import write_prompt
from pageclone.output.schema import PageAnalysis
from pageclone.parse.dom_parser import parse_html
from pageclone.parse.segmenter import segment_page


def run_pipeline(
    url: str | None = None,
    screenshot: str | None = None,
    output_dir: str = "./output",
    json_only: bool = False,
    prompt_only: bool = False,
) -> PageAnalysis:
    """Execute the full page replication pipeline.

    Args:
        url: URL to fetch and analyze.
        screenshot: Path to a screenshot file.
        output_dir: Directory to write output files.
        json_only: Only output JSON, skip prompt.
        prompt_only: Only output prompt, skip JSON.

    Returns:
        The complete PageAnalysis result.
    """
    if not url and not screenshot:
        raise ValueError("Either --url or --screenshot must be provided.")

    # STEP 1: Fetch
    if url:
        page_content = fetch_page(url)
    else:
        page_content = load_screenshot(screenshot)

    # If screenshot-only (no HTML), return minimal analysis
    if not page_content.html:
        analysis = PageAnalysis(
            url=url,
            screenshot_path=page_content.screenshot_path,
            title="[Screenshot — manual analysis required]",
        )
        _write_outputs(analysis, output_dir, json_only, prompt_only)
        return analysis

    # STEP 2: Parse HTML
    soup, element_tree = parse_html(page_content.html)
    title = ""
    title_tag = soup.find("title")
    if title_tag:
        title = title_tag.get_text(strip=True)

    # STEP 3: Segment page into sections
    sections = segment_page(soup)

    # STEP 4: Extract elements for each section
    extract_elements_for_sections(soup, sections)

    # STEP 5: Resolve and apply styles
    resolver = StyleResolver(page_content.css_sheets)
    apply_styles_to_sections(resolver, soup, sections)
    global_styles = resolver.extract_global_styles(soup)

    # STEP 6: Detect layouts
    detect_layouts(soup, sections)

    # STEP 7: Detect spacing
    spacing_scale = detect_spacing(soup, sections, page_content.css_sheets)
    global_styles.spacing_scale = spacing_scale

    # STEP 8: Build final analysis
    analysis = PageAnalysis(
        url=url,
        screenshot_path=page_content.screenshot_path,
        title=title,
        global_styles=global_styles,
        sections=sections,
    )

    # STEP 9: Write outputs
    _write_outputs(analysis, output_dir, json_only, prompt_only)

    return analysis


def _write_outputs(
    analysis: PageAnalysis,
    output_dir: str,
    json_only: bool,
    prompt_only: bool,
) -> tuple[str | None, str | None]:
    """Write JSON and/or prompt output files."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    json_path = None
    prompt_path = None

    if not prompt_only:
        json_path = write_json(analysis, str(out / "analysis.json"))

    if not json_only:
        prompt_path = write_prompt(analysis, str(out / "master_prompt.txt"))

    return json_path, prompt_path
