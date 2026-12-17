"""Cave of Death -- game logic (no graphics), ported from the BK0010 original.

Cell codes (same as the original map bytes at 0o3136):
  0 empty   1 dirt   2 skull (boulder)   3 crystal   4 player   5 steel wall
  6/7 monster (frame A)        20/21 monster (frame B, 6<->20, 7<->21)
  8/9  skull   "starting to fall" / "falling"
  10/11 crystal "starting to fall" / "falling"
  12..19 player walking markers (up, down, left, right; 2 frames each)

One call to Game.tick() is one pass of the original main loop:
  player -> world physics -> death / level-complete check -> monsters -> player check.
Moves (player, monsters, falling objects) take two ticks per tile, exactly like
the original's half-step animation.
"""
from cave_data import LEVELS, NLEVELS

W = H = 16
START_LIVES = 10

EMPTY, DIRT, SKULL, CRYSTAL, PLAYER, WALL = 0, 1, 2, 3, 4, 5
UP, DOWN, LEFT, RIGHT = (0, -1), (0, 1), (-1, 0), (1, 0)
MARK_UP, MARK_DOWN, MARK_LEFT, MARK_RIGHT = 12, 14, 16, 18
MONSTER_TYPES = (6, 7, 20, 21)
# candidate order used by the monster AI: up, left, down, right
AI_ORDER = ((0, -1), (-1, 0), (0, 1), (1, 0))


class Monster:
    __slots__ = ('x', 'y', 'dx', 'dy', 'moving')

    def __init__(self, x, y):
        self.x, self.y = x, y          # tile it is in (the *old* tile while moving)
        self.dx = self.dy = 0          # last direction (kept between moves)
        self.moving = False


class Game:
    def __init__(self, level=0, lives=START_LIVES, score=0):
        self.level, self.lives, self.score = level, lives, score
        self.roll_left_first = True     # original keeps this flag across levels
        self.status = 'playing'         # playing | game_over | won
        self.events = []
        self.death_snapshot = None
        self.complete_snapshot = None
        self.load_level(level)

    # ------------------------------------------------------------ helpers
    def get(self, x, y):
        return self.cells[(y & 15) * 16 + (x & 15)]

    def put(self, x, y, v):
        self.cells[(y & 15) * 16 + (x & 15)] = v

    def emit(self, name):
        self.events.append(name)

    # ------------------------------------------------------------ levels
    def load_level(self, n):
        self.level = n
        self.cells = [int(ch) for row in LEVELS[n] for ch in row]
        self.monsters = []
        self.px = self.py = 0
        for y in range(H):
            for x in range(W):
                t = self.get(x, y)
                if t == PLAYER:
                    self.px, self.py = x, y
                elif t >= 6:
                    self.monsters.append(Monster(x, y))
        self.pdx = self.pdy = 0         # last player direction
        self.pmoving = False
        self.crystals_left = 1

    # ------------------------------------------------------------ main tick
    def tick(self, direction=None, suicide=False):
        """Advance one step. direction is UP/DOWN/LEFT/RIGHT or None."""
        self.events = []
        if self.status != 'playing':
            return self.events
        if suicide:
            self.die(explode_at=None)
            return self.events
        if self.player_phase(direction):
            return self.events
        self.world_update()
        # --- 12604: player cell must still be the player (or a walking marker)
        t = self.player_anchor_cell()
        if t != PLAYER and t < 12:
            self.die(explode_at=None)
            return self.events
        # --- 12646: no crystals left => level complete
        if self.crystals_left == 0:
            self.level_complete()
            return self.events
        if self.monsters:
            self.monsters_phase()
            # --- 14040: monster stepped onto the player?
            t = self.player_anchor_cell()
            if t != PLAYER and (t < 12 or t >= 20):
                self.die(explode_at=self.player_units())
        return self.events

    # ------------------------------------------------------------ player
    def player_units(self):
        """Player position in half-tile units (what the original stores in 7272/7273)."""
        if self.pmoving:
            return 2 * self.px + self.pdx, 2 * self.py + self.pdy
        return 2 * self.px, 2 * self.py

    def player_anchor_cell(self):
        ux, uy = self.player_units()
        return self.cells[((uy >> 1) & 15) * 16 + ((ux >> 1) & 15)]

    def player_phase(self, direction):
        """Returns True if the player died / level changed during this phase."""
        if self.pmoving:                              # 10012: finish the half step
            tx, ty = self.px + self.pdx, self.py + self.pdy
            if self.get(self.px, self.py) == PLAYER:
                self.put(self.px, self.py, EMPTY)
            self.put(tx, ty, PLAYER)
            self.px, self.py = tx, ty
            self.pmoving = False
            return False
        if direction is None:
            return False
        dx, dy = direction
        self.pdx, self.pdy = dx, dy
        tx, ty = self.px + dx, self.py + dy
        if not (0 <= tx < W and 0 <= ty < H):
            return False
        t = self.get(tx, ty)
        if t in (EMPTY, DIRT):
            self.start_move(tx, ty)
        elif t in (SKULL, 9):                         # 10336: push a row of skulls
            bx, by = tx, ty
            while True:
                bx += dx
                by += dy
                if not (0 <= bx < W and 0 <= by < H):
                    return False
                b = self.get(bx, by)
                if b in (SKULL, 9):
                    continue
                if b != EMPTY:
                    return False
                break
            self.put(bx, by, SKULL)
            self.put(tx, ty, EMPTY)
            self.start_move(tx, ty)
        elif t in (CRYSTAL, 11):                      # collect
            self.score += 1
            self.emit('collect')
            self.start_move(tx, ty)
        elif t in MONSTER_TYPES:                      # walked into a monster
            self.die(explode_at=(2 * tx, 2 * ty))
            return True
        return False

    def start_move(self, tx, ty):
        dx, dy = self.pdx, self.pdy
        if dx == 0:
            marker = MARK_UP if dy < 0 else MARK_DOWN
        else:
            marker = MARK_LEFT if dx < 0 else MARK_RIGHT
        self.put(tx, ty, marker)
        self.pmoving = True

    # ------------------------------------------------------------ physics
    def world_update(self):
        self.crystals_left = 0
        for y in range(H - 1, -1, -1):
            x = 0
            while x < W:
                x = self.scan_cell(x, y) + 1

    def scan_cell(self, x, y):
        t = self.get(x, y)
        if t == 3:
            self.crystals_left += 1
            return self.rest_check(x, y, 3)
        if t == 2:
            return self.rest_check(x, y, 2)
        if t == 8 or t == 10:                         # 12064: second half of a fall step
            if t == 10:
                self.crystals_left += 1
            if y > 0:
                self.put(x, y - 1, EMPTY)
            self.put(x, y, t + 1)
            return x
        if t == 9 or t == 11:                         # 11650: falling object
            if t == 11:
                self.crystals_left += 1
            return self.fall_check(x, y, t)
        return x

    def fall_check(self, x, y, t):
        if y == H - 1:                                # landed on the floor
            self.put(x, y, (t - 5) >> 1)
            self.emit('land')
            return x
        below = self.get(x, y + 1)
        if below in (PLAYER, 6, 7) or below >= 12:    # crushes player / monster
            # the original leaves its scan column register past the blast area,
            # so the rest of the explosion's columns are skipped in this row
            return self.explode(2 * x, 2 * (y + 1))
        if below != EMPTY:
            self.emit('thud')
        return self.rest_check(x, y, (t - 5) >> 1)

    def rest_check(self, x, y, t):
        """11752: t is 2 or 3 (object at rest, or one that just stopped falling)."""
        if y == H - 1:
            return x
        if self.get(x, y + 1) == EMPTY:               # start falling
            m = 2 * t + 4
            self.put(x, y + 1, m)
            self.put(x, y, m)
            return x
        # something below: try to roll off sideways, alternating preference
        if self.roll_left_first:
            self.roll_left_first = False
            order = (self.roll_left, self.roll_right)
        else:
            self.roll_left_first = True
            order = (self.roll_right, self.roll_left)
        for fn in order:
            r = fn(x, y, t)
            if r is not None:
                return r
        self.put(x, y, t)
        return x

    def roll_right(self, x, y, t):
        if x == W - 1 or self.get(x + 1, y + 1) != EMPTY or self.get(x + 1, y) != EMPTY:
            return None
        self.put(x + 1, y, t)
        self.put(x, y, EMPTY)
        return x + 1                                  # skip the cell we just filled

    def roll_left(self, x, y, t):
        if x == 0 or self.get(x - 1, y + 1) != EMPTY or self.get(x - 1, y) != EMPTY:
            return None
        self.put(x - 1, y, t)
        self.put(x, y, EMPTY)
        return x

    def explode(self, ux, uy):
        """12412: turn the 3x3 area around (ux,uy) (half-tile units) into crystals."""
        r1, r2 = ux + 2, uy + 2
        r3, r4 = r1, r2
        r1 -= 4
        if r1 < 0:
            r1 += 2
        r2 -= 4
        if r2 < 0:
            r2 += 2
        if r3 >= 31:
            r3 -= 2
        if r4 >= 31:
            r4 -= 2
        yy = r2
        while True:
            xx = r1
            while True:
                self.put(xx >> 1, yy >> 1, CRYSTAL)
                xx += 2
                if r3 < xx:
                    break
            yy += 2
            if r4 < yy:
                break
        self.emit('explode')
        return xx >> 1      # tile where the original's scan register ends up

    # ------------------------------------------------------------ monsters
    @staticmethod
    def toggle(t):
        return t + 14 if t < 14 else t - 14

    def monsters_phase(self):
        i = 0
        while i < len(self.monsters):
            m = self.monsters[i]
            t = self.get(m.x, m.y)
            if t not in MONSTER_TYPES:                # killed (e.g. by an explosion)
                if m.moving:
                    self.put(m.x + m.dx, m.y + m.dy, EMPTY)
                del self.monsters[i]
                continue
            if m.moving:                              # finish half step
                nt = self.toggle(t)
                self.put(m.x, m.y, EMPTY)
                m.x += m.dx
                m.y += m.dy
                self.put(m.x, m.y, nt)
                m.moving = False
            else:
                self.monster_choose(m, t)
            i += 1

    def monster_choose(self, m, t):
        cands = []
        for dx, dy in AI_ORDER:
            nx, ny = m.x + dx, m.y + dy
            if 0 <= nx < W and 0 <= ny < H and self.get(nx, ny) in (EMPTY, PLAYER):
                cands.append((dx, dy))
        if not cands:                                 # stuck: just flip animation frame
            self.put(m.x, m.y, self.toggle(t))
            return
        if len(cands) > 1:
            rev = (-m.dx, -m.dy)
            if rev in cands:
                cands.remove(rev)
        if len(cands) == 1:
            cx, cy = cands[0]
        else:
            ux, uy = self.player_units()
            sx = -1 if ux - 2 * m.x < 0 else 1       # sign(0) counts as +1 (as in the original)
            sy = -1 if uy - 2 * m.y < 0 else 1
            best, cx, cy = 0, 0, 0
            for dx, dy in cands:
                s = abs(dx + sx) + abs(dy + sy)
                if s > best:
                    best, cx, cy = s, dx, dy
        m.dx, m.dy = cx, cy
        m.moving = True
        self.put(m.x + cx, m.y + cy, self.toggle(t))

    # ------------------------------------------------------------ life cycle
    def die(self, explode_at):
        if explode_at is not None:
            self.explode(*explode_at)
        self.emit('die')
        self.death_snapshot = list(self.cells)   # for the front end (explosion freeze frame)
        self.lives -= 1
        if self.lives <= 0:
            self.lives = 0
            self.status = 'game_over'
        else:
            self.load_level(self.level)

    def level_complete(self):
        self.emit('level_complete')
        self.complete_snapshot = list(self.cells)   # for the front end's slide transition
        self.lives += 1
        if self.level + 1 >= NLEVELS:
            self.status = 'won'
        else:
            self.load_level(self.level + 1)
