"""Tests for prompt compiler."""

from pageclone.output.prompt_compiler import compile_prompt
from pageclone.output.schema import (
    ElementNode,
    GlobalStyles,
    PageAnalysis,
    Section,
    SectionLayout,
    SectionSpacing,
    ResolvedStyles,
)


def _make_analysis() -> PageAnalysis:
    """Create a minimal PageAnalysis for testing."""
    return PageAnalysis(
        url="https://example.com",
        title="Test Page",
        global_styles=GlobalStyles(
            colors={"text": "#333", "background": "#fff"},
            color_palette=["#333", "#fff", "#e94560"],
            typography={"font_family": "Inter, sans-serif", "base_font_size": "16px"},
            spacing_scale=["8px", "16px", "24px", "32px"],
            max_content_width="1200px",
        ),
        sections=[
            Section(
                id="SECTION_01_HEADER",
                section_type="header",
                order=1,
                layout=SectionLayout(layout_type="flex", column_count=3, content_alignment="left", flex_direction="row"),
                spacing=SectionSpacing(padding_top="small", padding_bottom="small", element_gap="medium"),
                elements=[
                    ElementNode(tag="div", element_type="container", text="Logo"),
                    ElementNode(tag="nav", element_type="navigation"),
                    ElementNode(tag="button", element_type="button", text="Shop Now", style_variant="filled"),
                ],
            ),
            Section(
                id="SECTION_02_HERO",
                section_type="hero",
                order=2,
                layout=SectionLayout(layout_type="stacked", column_count=1, content_alignment="center"),
                spacing=SectionSpacing(padding_top="large", padding_bottom="large", element_gap="medium"),
                elements=[
                    ElementNode(tag="h1", element_type="heading", text="Welcome", hierarchy_level=1, alignment="center"),
                    ElementNode(tag="p", element_type="paragraph", text="Subtitle text"),
                    ElementNode(tag="a", element_type="link", text="Get Started", style_variant="filled"),
                ],
            ),
            Section(
                id="SECTION_03_FOOTER",
                section_type="footer",
                order=3,
                layout=SectionLayout(layout_type="grid", column_count=4),
            ),
        ],
    )


def test_compile_produces_output():
    analysis = _make_analysis()
    prompt = compile_prompt(analysis)

    assert isinstance(prompt, str)
    assert len(prompt) > 0


def test_compile_includes_title():
    analysis = _make_analysis()
    prompt = compile_prompt(analysis)

    assert "Test Page" in prompt


def test_compile_includes_global_styles():
    analysis = _make_analysis()
    prompt = compile_prompt(analysis)

    assert "GLOBAL STYLES" in prompt
    assert "Inter" in prompt
    assert "#333" in prompt


def test_compile_includes_all_sections():
    analysis = _make_analysis()
    prompt = compile_prompt(analysis)

    assert "SECTION_01_HEADER" in prompt
    assert "SECTION_02_HERO" in prompt
    assert "SECTION_03_FOOTER" in prompt


def test_compile_includes_layout_system():
    analysis = _make_analysis()
    prompt = compile_prompt(analysis)

    assert "LAYOUT SYSTEM" in prompt


def test_compile_includes_responsive_rules():
    analysis = _make_analysis()
    prompt = compile_prompt(analysis)

    assert "RESPONSIVE RULES" in prompt
    assert "Mobile" in prompt
    assert "Desktop" in prompt


def test_compile_includes_functional_logic():
    analysis = _make_analysis()
    prompt = compile_prompt(analysis)

    assert "FUNCTIONAL LOGIC" in prompt
    assert "Navigation" in prompt  # Because header section exists


def test_compile_includes_asset_instructions():
    analysis = _make_analysis()
    prompt = compile_prompt(analysis)

    assert "ASSET INSTRUCTIONS" in prompt


def test_compile_includes_elements():
    analysis = _make_analysis()
    prompt = compile_prompt(analysis)

    assert "ELEMENT_" in prompt
    assert "Shop Now" in prompt
    assert "Welcome" in prompt
