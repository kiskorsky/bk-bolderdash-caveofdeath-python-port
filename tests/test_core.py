"""Unit tests for the game logic. They use small synthetic levels, so no original game data is needed.
Run:  python3 -m unittest discover -s tests"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import cave_data
from cave_core import Game, UP, DOWN, LEFT, RIGHT


def level(rows, anchor=True):
    """rows: dict {y: 'string of up to 16 cell digits'}; everything else is empty.
    A crystal at the bottom-right corner keeps the level from completing at once."""
    grid = [['0'] * 16 for _ in range(16)]
    if anchor:
        grid[15][15] = '3'
    for y, s in rows.items():
        for x, ch in enumerate(s):
            grid[y][x] = ch
    return [''.join(r) for r in grid]


def make(rows, anchor=True):
    cave_data.LEVELS[:] = [level(rows, anchor), level({0: '4'})] + [level({})] * 74
    return Game(0)


class CoreTests(unittest.TestCase):
    def test_skull_falls_two_ticks_per_tile(self):
        g = make({0: '4', 2: '0020', 8: '5555'})
        g.tick(); self.assertEqual(g.get(2, 3), 8)           # starts falling: marker in both cells
        g.tick(); self.assertEqual(g.get(2, 3), 9)           # arrived one tile lower
        self.assertEqual(g.get(2, 2), 0)

    def test_skull_rolls_off_a_pillar(self):
        g = make({0: '4', 8: '0020', 9: '0050'})             # skull on a one-cell pillar, open space left and right
        g.tick()
        self.assertEqual((g.get(1, 8), g.get(2, 8)), (2, 0))  # prefers rolling left first (original's start state)

    def test_player_pushes_skull_row(self):
        g = make({1: '4220', 2: '11111'})
        g.tick(RIGHT)                                        # row 4 2 2 _  ->  _ 4 2 2
        self.assertEqual(g.get(3, 1), 2)
        self.assertEqual(g.get(1, 1), 18)                    # walking marker in the cell being entered
        g.tick()
        self.assertEqual((g.px, g.py), (1, 1))

    def test_collect_last_crystal_completes_level(self):
        g = make({1: '43'}, anchor=False)
        ev = g.tick(RIGHT)                                   # the crystal cell is taken at once -> none left
        self.assertIn('collect', ev)
        self.assertIn('level_complete', ev)
        self.assertEqual((g.score, g.level, g.lives), (1, 1, 11))

    def test_crushed_player_explodes_into_crystals(self):
        g = make({0: '2', 1: '0', 2: '4', 3: '1'})
        for _ in range(8):
            ev = g.tick()
            if 'die' in ev:
                break
        self.assertIn('die', ev)
        self.assertEqual(g.lives, 9)
        blast = [g.death_snapshot[y * 16 + x] for y in (1, 2, 3) for x in (0, 1)]
        self.assertEqual(blast, [3] * 6)                     # 3x3 area clipped by the left edge


if __name__ == '__main__':
    unittest.main()
