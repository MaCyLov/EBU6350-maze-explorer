"""Offline developer checks. Never imported by the Webots controller."""
from pathlib import Path
import os
import sys
import zipfile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "MazeDev"
STUDENT = PROJECT / "controllers" / "maze_explorer"


def test_distribution_unchanged():
    with zipfile.ZipFile(ROOT / "ProjectPack_v2.zip") as archive:
        for entry in archive.infolist():
            if entry.is_dir():
                continue
            relative = Path(entry.filename).relative_to("ProjectPack")
            if relative.suffix in {".wbt", ".proto", ".json", ".png", ".py", ".m"}:
                if relative.name != "maze_explorer.m":
                    assert (PROJECT / relative).read_bytes() == archive.read(entry), relative


def test_templates():
    for number in range(12):
        name = f"sign_{number}.png"
        template = STUDENT / "templates" / name
        assert template.read_bytes() == (PROJECT / "worlds" / "textures" / name).read_bytes()
        with Image.open(template) as image:
            assert image.size == (128, 128)
            image.verify()


def test_webots_bindings(monkeypatch):
    home = Path(os.environ.get("WEBOTS_HOME", "/Applications/Webots.app"))
    monkeypatch.setenv("WEBOTS_HOME", str(home))
    monkeypatch.syspath_prepend(str(home / "Contents/lib/controller/python"))
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    from controller import Robot
    assert callable(Robot.step)
    assert sys.version_info >= (3, 10)


def test_analysis_stack():
    import numpy as np
    from scipy.spatial.distance import euclidean
    from matplotlib.figure import Figure
    from io import BytesIO
    assert np.isclose(euclidean([0, 0], [3, 4]), 5)
    fig = Figure()
    fig.subplots().plot([0, 1], [0, 1])
    buf = BytesIO()
    fig.savefig(buf, format="png")
    assert buf.tell() > 1000
