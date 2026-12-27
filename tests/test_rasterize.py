from __future__ import annotations

from pathlib import Path

import pytest

from diagrams_as_code import rasterize

SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="4" height="4"/>'


def test_backend_order_is_stable() -> None:
    assert [name for name, _ in rasterize.BACKENDS] == [
        "resvg-py",
        "cairosvg",
        "inkscape",
        "imagemagick",
    ]


def test_first_available_backend_wins(tmp_path: Path, monkeypatch) -> None:
    calls: list[str] = []

    def missing(svg: str, path: Path):
        calls.append("missing")
        return None

    def works(svg: str, path: Path):
        calls.append("works")
        path.write_bytes(b"PNG")
        return b"PNG"

    monkeypatch.setattr(rasterize, "BACKENDS", (("a", missing), ("b", works), ("c", missing)))
    assert rasterize.svg_to_png(SVG, tmp_path / "x.png") == b"PNG"
    assert calls == ["missing", "works"]


def test_no_backend_raises_with_install_hint(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(rasterize, "BACKENDS", (("a", lambda s, p: None),))
    with pytest.raises(RuntimeError, match="uv add --dev resvg-py") as error:
        rasterize.svg_to_png(SVG, tmp_path / "x.png")
    assert "uv add 'diagrams-as-code[png]'" in str(error.value)
    assert not (tmp_path / "x.png").exists()


@pytest.mark.parametrize("backend", [rasterize._inkscape, rasterize._imagemagick])
@pytest.mark.parametrize("result", ["failure", "missing", "empty", "invalid", "truncated", "success"])
def test_converter_preserves_existing_files(tmp_path, monkeypatch, backend, result):
    target = tmp_path / "diagram.png"
    sibling = tmp_path / "diagram.temp.svg"
    target.write_bytes(b"previous")
    sibling.write_text("keep")
    png = pytest.importorskip("resvg_py").svg_to_bytes(SVG)

    def convert(argv, **kwargs):
        assert Path(argv[1]).read_text() == SVG
        if result != "missing":
            Path(argv[-1]).write_bytes({"empty": b"", "invalid": b"bad", "truncated": png[:-1]}.get(result, png))
        return rasterize.subprocess.CompletedProcess(argv, int(result == "failure"))

    monkeypatch.setattr(rasterize.shutil, "which", lambda name: name)
    monkeypatch.setattr(rasterize.subprocess, "run", convert)
    data = backend(SVG, target)
    assert data == (png if result == "success" else None)
    assert target.read_bytes() == (png if result == "success" else b"previous")
    assert sibling.read_text() == "keep"
    assert set(tmp_path.iterdir()) == {target, sibling}
