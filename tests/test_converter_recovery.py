"""Exercise external converter staging without requiring installed converters."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from subprocess import CompletedProcess
from threading import Barrier

import pytest

from diagrams_as_code import rasterize

GOLDEN = Path(__file__).parent / "golden" / "technical"
SVG = '<svg xmlns="http://www.w3.org/2000/svg"/>'


@pytest.fixture
def destination(tmp_path, monkeypatch):
    monkeypatch.setattr(rasterize.shutil, "which", lambda name: name)
    target = tmp_path / "diagram.png"
    sibling = tmp_path / "diagram.temp.svg"
    target.write_bytes(b"previous")
    sibling.write_text("keep")
    yield target
    assert sibling.read_text() == "keep"
    assert set(tmp_path.iterdir()) == {target, sibling}


def test_converter_exception_cleans_partial_output(destination, monkeypatch):
    def interrupted(argv, **kwargs):
        Path(argv[-1]).write_bytes(b"partial")
        raise OSError("conversion interrupted")

    monkeypatch.setattr(rasterize.subprocess, "run", interrupted)
    with pytest.raises(OSError, match="conversion interrupted"):
        rasterize._inkscape(SVG, destination)
    assert destination.read_bytes() == b"previous"


def test_overlapping_conversions_keep_each_callers_result(destination, monkeypatch):
    images = {
        '<svg id="a"/>': (GOLDEN / "02_control_loop.png").read_bytes(),
        '<svg id="b"/>': (GOLDEN / "03_transformer_block.png").read_bytes(),
    }
    staged = Barrier(2, timeout=10)

    def convert(argv, **kwargs):
        source, output = Path(argv[1]), Path(argv[-1])
        svg = source.read_text()
        output.write_bytes(images[svg])
        assert destination.read_bytes() == b"previous"
        # Both outputs must exist before either conversion can publish.
        staged.wait()
        assert source.read_text() == svg
        return CompletedProcess(argv, 0)

    monkeypatch.setattr(rasterize.subprocess, "run", convert)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = {svg: pool.submit(rasterize._inkscape, svg, destination) for svg in images}
        assert {svg: job.result() for svg, job in jobs.items()} == images
    assert destination.read_bytes() in images.values()


def test_failed_converter_cleans_up_before_fallback(destination, monkeypatch):
    png = (GOLDEN / "02_control_loop.png").read_bytes()
    calls = []
    failed_output = None

    def convert(argv, **kwargs):
        nonlocal failed_output
        calls.append(argv[0])
        output = Path(argv[-1])
        if argv[0] == "inkscape":
            failed_output = output
            output.write_bytes(b"partial")
            return CompletedProcess(argv, 1)
        assert destination.read_bytes() == b"previous"
        assert failed_output is not None and not failed_output.exists()
        assert not output.exists()
        output.write_bytes(png)
        return CompletedProcess(argv, 0)

    monkeypatch.setattr(rasterize.subprocess, "run", convert)
    monkeypatch.setattr(rasterize, "BACKENDS", (
        ("inkscape", rasterize._inkscape),
        ("imagemagick", rasterize._imagemagick),
    ))
    assert rasterize.svg_to_png(SVG, destination) == png
    assert calls == ["inkscape", "magick"]
    assert destination.read_bytes() == png
