"""Write a diagram's SVG, PNG, PDF and Bill of Materials to a directory."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Iterable, Optional, Union

if TYPE_CHECKING:
    from diagrams_as_code.diagram import Diagram


@dataclass(frozen=True)
class OutputFormat:
    """File suffix and whether a text response can include this output."""

    suffix: str
    inline: bool


# Order matters. Write images before generating a README that links to one.
OUTPUT_FORMATS = MappingProxyType({
    "svg": OutputFormat(".svg", True),
    "png": OutputFormat(".png", False),
    "pdf": OutputFormat(".pdf", False),
    "bom": OutputFormat("_README.md", True),
})
FORMATS: tuple[str, ...] = tuple(OUTPUT_FORMATS)
#: What ``render_all`` writes when no formats are named.
DEFAULT_FORMATS: tuple[str, ...] = ("svg", "png", "bom")


def render_all(
    diag: Diagram,
    out_dir: Union[str, Path],
    stem: str,
    formats: Iterable[str] = DEFAULT_FORMATS,
    readme_name: Optional[str] = None,
) -> dict[str, Path]:
    """Render ``diag`` as ``<stem>.svg``, ``<stem>.png`` and a BOM README.

    Name ``"pdf"`` in ``formats`` to write ``<stem>.pdf`` as well.
    """
    wanted = set(formats)
    unknown = sorted(wanted - set(FORMATS))
    if unknown:
        raise ValueError(f"unknown output format(s) {unknown}; choose from {list(FORMATS)}")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    written: dict[str, Path] = {}
    for fmt in FORMATS:
        if fmt not in wanted:
            continue
        path = out / (stem + OUTPUT_FORMATS[fmt].suffix)
        if fmt == "svg":
            diag.render_svg(path)
        elif fmt == "png":
            diag.render_png(path)
        elif fmt == "pdf":
            diag.render_pdf(path)
        elif fmt == "bom":
            if readme_name:
                path = out / readme_name
            image = written.get("svg") or written.get("png")
            diag.generate_readme(image.name if image else None, path)
        else:
            raise ValueError(f"no writer for {fmt}")
        written[fmt] = path
    return written
