"""PNG rasterization backends, tried in order until one is available."""
from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Callable, Optional

Backend = Callable[[str, Path], Optional[bytes]]


def _resvg(svg: str, path: Path) -> Optional[bytes]:
    try:
        import resvg_py  # type: ignore
    except ImportError:
        return None
    png: bytes = resvg_py.svg_to_bytes(svg)
    path.write_bytes(png)
    return png


def _cairosvg(svg: str, path: Path) -> Optional[bytes]:
    try:
        import cairosvg  # type: ignore
    except ImportError:
        return None
    cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=str(path))
    return path.read_bytes()


def _run_converter(
    argv_for: Callable[[Path, Path], list[str]], svg: str, path: Path
) -> Optional[bytes]:
    # Keep the previous output intact until conversion succeeds. Staging beside
    # it also keeps the final atomic replace on the same filesystem.
    with tempfile.TemporaryDirectory(dir=path.parent) as directory:
        source = Path(directory) / "source.svg"
        target = Path(directory) / "output.png"
        source.write_text(svg, encoding="utf-8")
        res = subprocess.run(argv_for(source, target), capture_output=True)
        if res.returncode or not target.is_file():
            return None
        png = target.read_bytes()
        # Check the PNG signature and complete, fixed-length IEND chunk.
        if not png.startswith(b"\x89PNG\r\n\x1a\n") or not png.endswith(
            bytes.fromhex("00000000 49454e44 ae426082")
        ):
            return None
        target.replace(path)
        return png


def _inkscape(svg: str, path: Path) -> Optional[bytes]:
    inkscape_bin = shutil.which("inkscape")
    if not inkscape_bin:
        return None
    return _run_converter(lambda src, dst: [inkscape_bin, str(src), "-o", str(dst)], svg, path)


def _imagemagick(svg: str, path: Path) -> Optional[bytes]:
    magick_bin = shutil.which("magick") or shutil.which("convert")
    if not magick_bin:
        return None
    return _run_converter(lambda src, dst: [magick_bin, str(src), str(dst)], svg, path)


BACKENDS: tuple[tuple[str, Backend], ...] = (
    ("resvg-py", _resvg),
    ("cairosvg", _cairosvg),
    ("inkscape", _inkscape),
    ("imagemagick", _imagemagick),
)


def svg_to_png(svg: str, path: Path) -> bytes:
    """Rasterize ``svg`` to ``path`` with the first available backend."""
    for _name, backend in BACKENDS:
        png = backend(svg, path)
        if png is not None:
            return png
    raise RuntimeError(
        "PNG rendering requires 'resvg-py', 'cairosvg', or system utilities ('inkscape'/'magick'). "
        "Enable PNG with uv add 'diagrams-as-code[png]' or install the backend "
        "for development with uv add --dev resvg-py."
    )
