"""Algorithms only. These tests do not use a live robot or a referee."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image

SRC = Path(__file__).resolve().parents[1] / 'MazeDev/controllers/maze_explorer'
sys.path.insert(0, str(SRC))
from grid import GOAL, Grid, centre
from vision import floor_offset, ice_ahead, recognise, templates


def test_coordinate_frame():
    assert centre((1, 1)) == (.125, -.125)
    assert centre(GOAL) == (3.625, -3.625)


def test_mapping_and_wall_bits():
    g = Grid()
    g.observe((1, 1), 0, False)
    g.observe((1, 1), 3, False)
    g.visited.add((1, 1))
    assert g.edges[(1, 2)][2] is False
    assert g.edges[(2, 1)][1] is False
    assert list(g.table())[0][:2] == [9, 15]


def test_goal_exclusion_and_shortest_path():
    g = Grid()
    g.visited.update([(15, 14), (14, 14), (14, 15)])
    for cell, d in [((14, 14), 0), ((14, 14), 3), ((14, 15), 3), ((15, 14), 0)]:
        g.observe(cell, d, False)
    assert g.route((15, 14), 0) is None
    assert g.route((15, 14), 0, True) == [0]
    assert len(g.route((14, 14), 0, True)) == 2
    g.observe((14, 14), 1, False)
    assert g.route((15, 14), 0) == [1, 1]


def test_template_matching(monkeypatch):
    monkeypatch.chdir(SRC)
    masks = templates()
    for n in range(12):
        model = Image.open(f'templates/sign_{n}.png').convert('RGB')
        frame = Image.new('RGB', (160, 120), 'grey')
        frame.paste(model.resize((80, 80)), (40, 3))
        result = recognise(frame, .177, masks)
        assert result and result[0] == n
    assert recognise(Image.new('RGB',(160,120),'grey'), .18, masks) is None


def test_ice_is_local_to_near_floor():
    frame = np.zeros((120, 160, 4), dtype=np.uint8)
    frame[:80, :] = [220, 205, 180, 255]
    assert not ice_ahead(frame.tobytes())
    frame[86:108, 25:75] = [220, 205, 180, 255]
    assert ice_ahead(frame.tobytes())


def test_floor_seam_projection_and_steering():
    for offset, heading in [(.024, .01), (-.017, -.014), (0., .012)]:
        frame = np.zeros((120, 160, 4), dtype=np.uint8)
        for y in range(90, 118):
            scale = .028 / (y + .5 - 60)
            x = round(80 + (offset - (.03 + 179*scale)*heading)/scale)
            frame[y, :x] = [72, 74, 102, 255]
            frame[y, x:] = [155, 165, 230, 255]
        assert abs(floor_offset(frame.tobytes(), heading) - offset) < .001
        frame[90:104] = 0
        assert floor_offset(frame.tobytes(), heading) is None


def test_floor_seam_rejects_ice_and_inconsistent_edges():
    frame = np.zeros((120, 160, 4), dtype=np.uint8)
    frame[:, :80] = [220, 205, 180, 255]
    frame[:, 80:] = [70, 75, 100, 255]
    assert floor_offset(frame.tobytes(), 0.) is None
    frame[::2, :60] = [155, 165, 230, 255]
    frame[1::2, 100:] = [155, 165, 230, 255]
    assert floor_offset(frame.tobytes(), 0.) is None
