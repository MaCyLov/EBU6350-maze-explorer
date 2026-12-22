"""Synthetic sensor tests, separate from the six Webots experiments."""
from io import StringIO
from math import pi
from pathlib import Path
import importlib.util
import sys
from types import SimpleNamespace

import pytest

SRC = Path(__file__).resolve().parents[1] / 'MazeDev/controllers/maze_explorer'
sys.path.insert(0, str(SRC))
from monitor import PositionMonitor, reference


def test_reference_needs_unambiguous_return():
    assert reference(.125, .331) == .5
    assert reference(-.375, .331) == 0
    assert reference(.125, .431) is None
    assert reference(.125, 1.331) is None


def test_noise_and_steering_do_not_fire():
    m = PositionMonitor()
    for error in [.02, .08, .08, -.08, -.08, .02] * 10:
        assert m.update(.5, .125, .331 - error, 0.) >= .5
    for _ in range(10):
        assert m.update(.5, .125, .331, .21) >= .5


@pytest.mark.parametrize('invalid', [(None, .125, .21, 0), (.5, .125, 2., 0),
                                     (.5, .125, .21, .08), (.5, .125, .02, 0)])
def test_invalid_frame_breaks_streak(invalid):
    m = PositionMonitor()
    for _ in range(2):
        assert m.update(.5, .125, .21, 0) >= .5
    assert m.update(*invalid) >= .5
    assert m.update(.5, .125, .21, 0) >= .5


@pytest.fixture
def explorer(monkeypatch):
    # No simulator bindings, files, or referee positions are used here.
    monkeypatch.setitem(sys.modules, 'controller', SimpleNamespace(Robot=None))
    spec = importlib.util.spec_from_file_location('explorer', SRC/'maze_explorer.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Explorer.__new__(module.Explorer)


@pytest.mark.parametrize('face', range(4))
@pytest.mark.parametrize('bias', [-.12, .12])
def test_active_check_on_synthetic_drift(explorer, face, bias):
    bot = explorer
    bot.t, bot.face, bot.yaw = 5., face, face*pi/2
    bot.x, bot.y = (v * (.125 + bias) for v in [(1,0,-1,0)[face], (0,1,0,-1)[face]])
    bot.out = SimpleNamespace(checks=StringIO())
    m = PositionMonitor()
    for _ in range(3):
        bot.confidence = m.update(.5, bot.axis(), .331, 0)
    assert bot.confidence == pytest.approx(.25)
    bot.step = lambda: setattr(bot, 't', bot.t+.032)
    bot.turn = lambda d: None
    bot.distance = lambda: .331
    bot.check(.5)
    assert bot.axis() == pytest.approx(.125)
    t, confidence, dx, dy, dh = map(float, bot.out.checks.getvalue().split(','))
    assert t == 5. and confidence == .25 and dh == 0.
    assert abs(dx) + abs(dy) == pytest.approx(.12)
    assert bot.cooldown == bot.t + 1.5


@pytest.mark.parametrize('face', range(4))
@pytest.mark.parametrize('side', [-1, 1])
def test_side_fix_requires_known_near_wall(explorer, face, side):
    from grid import Grid, centre
    cell = (7, 8)
    bot = explorer
    bot.x, bot.y = centre(cell)
    bot.face, bot.t, bot.grid = face, 4., Grid()
    raw = [104.09, 67.] if side < 0 else [67., 104.09]
    bot.side_fix(cell, raw)
    assert (bot.x, bot.y) == centre(cell)
    d = (face + side) % 4
    bot.grid.observe(cell, d, True)
    bot.side_fix(cell, [70., 70.])
    assert (bot.x, bot.y) == centre(cell)
    bot.side_fix(cell, raw)
    expected = list(centre(cell))
    expected[d % 2] += .024 if d < 2 else -.024
    assert (bot.x, bot.y) == pytest.approx(expected)
