"""CLI entry point for pageclone."""

from __future__ import annotations

import sys

import click

from pageclone import __version__


@click.group()
@click.version_option(__version__, prog_name="pageclone")
def cli() -> None:
    """PageClone — High-fidelity page replication engine."""


@cli.command()
@click.option("--url", "-u", help="URL of the page to clone.")
@click.option("--screenshot", "-s", help="Path to a screenshot image file.")
@click.option("--output", "-o", default="./output", help="Output directory (default: ./output).")
@click.option("--json-only", is_flag=True, help="Output only the JSON analysis.")
@click.option("--prompt-only", is_flag=True, help="Output only the master prompt.")
def clone(
    url: str | None,
    screenshot: str | None,
    output: str,
    json_only: bool,
    prompt_only: bool,
) -> None:
    """Clone a page from URL or screenshot."""
    if not url and not screenshot:
        click.echo("Error: Either --url or --screenshot must be provided.", err=True)
        sys.exit(1)

    from pageclone.pipeline import run_pipeline

    try:
        click.echo(f"PageClone v{__version__}")
        click.echo("")

        if url:
            click.echo(f"Fetching: {url}")
        if screenshot:
            click.echo(f"Screenshot: {screenshot}")

        click.echo("Running pipeline...")
        click.echo("")

        analysis = run_pipeline(
            url=url,
            screenshot=screenshot,
            output_dir=output,
            json_only=json_only,
            prompt_only=prompt_only,
        )

        click.echo(f"Title: {analysis.title}")
        click.echo(f"Sections detected: {len(analysis.sections)}")

        for section in analysis.sections:
            elem_count = _count_elements(section.elements)
            click.echo(
                f"  [{section.id}] "
                f"layout={section.layout.layout_type}, "
                f"elements={elem_count}"
            )

        click.echo("")
        if not prompt_only:
            click.echo(f"JSON output:   {output}/analysis.json")
        if not json_only:
            click.echo(f"Prompt output: {output}/master_prompt.txt")
        click.echo("")
        click.echo("Done.")

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


def _count_elements(elements: list) -> int:
    """Count total elements including nested children."""
    count = len(elements)
    for elem in elements:
        if hasattr(elem, "children") and elem.children:
            count += _count_elements(elem.children)
    return count


if __name__ == "__main__":
    cli()
