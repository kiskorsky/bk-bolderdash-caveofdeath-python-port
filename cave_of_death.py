#!/usr/bin/env python3
"""Cave of Death / Bolder Dash -- a Python/pygame port of two BK0010 Boulder Dash games (same engine).

Controls: arrows / WASD move, R lose a life & restart level (as the original's
key), P pause, +/- speed, F11 fullscreen, N / B skip level (cheat), Esc quit.
Usage: python3 cave_of_death.py [--bin Cave_Of_Dead.bin] [--level N] [--tick MS]
The game data is read from your own copy of the original .bin (see README).
"""
import argparse, json, math, os, random, struct, sys
import pygame
import cave_data
from cave_data import TILES
from cave_core import (Game, UP, DOWN, LEFT, RIGHT, NLEVELS, MONSTER_TYPES,
                       MARK_UP, MARK_DOWN, MARK_LEFT, MARK_RIGHT)

PALETTE = [(0, 0, 0), (40, 60, 255), (40, 220, 60), (240, 50, 40)]   # BK0010 colour palette 0
SCALE = 3
FIELD = 256
HUD_H = 28
MARGIN = 24                      # neutral frame around the game area in the window
BG = (48, 48, 52)
FRAME = (150, 150, 158)
HISCORE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hiscore.json')


def build_tiles():
    out = []
    for rows in TILES:
        s = pygame.Surface((16, 16))
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                s.set_at((x, y), PALETTE[int(ch)])
        out.append(s)
    return out


# ---------------------------------------------------------------- sound
def make_sounds():
    try:
        pygame.mixer.init(frequency=22050, size=-16, channels=1, allowedchanges=0)
    except pygame.error:
        return {}
    rate = 22050

    def tone(freqs, ms, vol=0.25, noise=False):
        n = int(rate * ms / 1000)
        buf = bytearray()
        for i in range(n):
            f = freqs[min(len(freqs) - 1, i * len(freqs) // n)]
            v = (random.uniform(-1, 1) if noise else (1 if (i * f // rate) % 2 == 0 else -1)) * vol * (1 - i / n)
            buf += struct.pack('<h', int(v * 32767))
        return pygame.mixer.Sound(buffer=bytes(buf))
    def whoosh(ms=1400):
        n = int(rate * ms / 1000); buf = bytearray(); lp = 0.0
        for i in range(n):
            p = i / n
            k = 0.03 + 0.5 * math.sin(math.pi * p) ** 2          # filter opens, then closes
            lp += k * (random.uniform(-1, 1) - lp)
            v = lp * math.sin(math.pi * p) ** 1.5 * 1.6
            buf += struct.pack('<h', int(max(-1, min(1, v)) * 0.5 * 32767))
        return pygame.mixer.Sound(buffer=bytes(buf))
    return {
        'whoosh': whoosh(),
        'collect': tone([880, 1320], 90), 'thud': tone([110], 60, 0.3), 'land': tone([140], 70, 0.3),
        'explode': tone([200] * 6, 350, 0.35, noise=True), 'die': tone([440, 330, 220, 110], 600),
        'level_complete': tone([523, 659, 784, 1046], 500),
    }


# ---------------------------------------------------------------- rendering
class Renderer:
    def __init__(self, screen):
        self.screen = screen
        self.tiles = build_tiles()
        self.canvas = pygame.Surface((FIELD, FIELD + HUD_H))
        self.font = pygame.font.SysFont('couriernew,monospace', 14, bold=True)
        self.big = pygame.font.SysFont('couriernew,monospace', 26, bold=True)
        self.arrival = None        # (x, y, tile) shown for one tick after the player finishes a step

    def draw_field(self, g, cells=None):
        cv = self.canvas
        cv.fill((0, 0, 0))
        cells = cells if cells is not None else g.cells
        T = self.tiles
        skip = set()
        px_sprite = None
        if cells is g.cells:
            if g.pmoving:
                skip.add((g.px, g.py))
                skip.add((g.px + g.pdx, g.py + g.pdy))
                marker = {(0, -1): MARK_UP, (0, 1): MARK_DOWN, (-1, 0): MARK_LEFT, (1, 0): MARK_RIGHT}[(g.pdx, g.pdy)]
                px_sprite = (T[marker], g.px * 16 + g.pdx * 8, g.py * 16 + g.pdy * 8)
            elif self.arrival and self.arrival[:2] == (g.px, g.py):
                px_sprite = (T[self.arrival[2]], g.px * 16, g.py * 16)
                skip.add((g.px, g.py))
        mon_sprites = []
        if cells is g.cells:
            for m in g.monsters:
                if m.moving:
                    tx, ty = m.x + m.dx, m.y + m.dy
                    skip.add((m.x, m.y)); skip.add((tx, ty))
                    mon_sprites.append((T[cells[ty * 16 + tx]], m.x * 16 + m.dx * 8, m.y * 16 + m.dy * 8))
        consumed = set()
        for x in range(16):
            for y in range(15, -1, -1):          # bottom-up so "falling" marker pairs resolve correctly
                t = cells[y * 16 + x]
                if t == 0 or (x, y) in skip or t >= 12 and t not in MONSTER_TYPES:
                    continue
                if t in (8, 10):
                    if (x, y) in consumed:
                        continue
                    if y > 0 and cells[(y - 1) * 16 + x] == t:
                        consumed.add((x, y - 1))
                    cv.blit(T[2 if t == 8 else 3], (x * 16, y * 16 - 8))
                    continue
                cv.blit(T[{9: 2, 11: 3}.get(t, t)], (x * 16, y * 16))
        for s, x, y in mon_sprites:
            cv.blit(s, (x, y))
        if px_sprite:
            cv.blit(px_sprite[0], px_sprite[1:])

    def draw_hud(self, g, msg=''):
        y = FIELD + 6
        txt = 'MEN %-3d SCORE %-4d LEVEL %d/%d' % (g.lives, g.score, g.level + 1, NLEVELS)
        self.canvas.blit(self.font.render(txt, False, (240, 240, 80)), (4, y))

    def field_image(self, cells):
        raise NotImplementedError

    def toast(self, msg, color=(240, 50, 40)):
        img = self.big.render(msg, False, color)
        r = img.get_rect(center=(FIELD // 2, FIELD // 2)).inflate(16, 10)
        pygame.draw.rect(self.canvas, (0, 0, 0), r)
        pygame.draw.rect(self.canvas, color, r, 2)
        self.canvas.blit(img, img.get_rect(center=r.center))

    def present(self):
        w, h = self.screen.get_size()
        k = max(1, min((w - 2 * MARGIN) // FIELD, (h - 2 * MARGIN) // (FIELD + HUD_H)))
        surf = pygame.transform.scale(self.canvas, (FIELD * k, (FIELD + HUD_H) * k))
        x0, y0 = (w - surf.get_width()) // 2, (h - surf.get_height()) // 2
        self.screen.fill(BG)
        self.screen.blit(surf, (x0, y0))
        pygame.draw.rect(self.screen, FRAME, (x0 - 3, y0 - 3, surf.get_width() + 6, surf.get_height() + 6), 3)
        pygame.draw.line(self.screen, FRAME, (x0, y0 + FIELD * k), (x0 + surf.get_width() - 1, y0 + FIELD * k), 2)
        pygame.display.flip()

    def banner(self, lines, colors=None):
        shade = pygame.Surface((FIELD, FIELD)); shade.set_alpha(170); self.canvas.blit(shade, (0, 0))
        y = 70
        for i, (txt, big) in enumerate(lines):
            f = self.big if big else self.font
            img = f.render(txt, False, (colors or [(240, 240, 80)] * len(lines))[i])
            if img.get_width() > FIELD - 8:
                img = pygame.transform.smoothscale(img, (FIELD - 8, img.get_height() * (FIELD - 8) // img.get_width()))
            self.canvas.blit(img, ((FIELD - img.get_width()) // 2, y))
            y += img.get_height() + 10


# ---------------------------------------------------------------- main
def start_slide(R, g, old_cells):
    """Old level slides down off the screen, new one slides in from the top (as in the original)."""
    R.arrival = None
    R.draw_field(g, old_cells); old = R.canvas.subsurface((0, 0, FIELD, FIELD)).copy()
    R.draw_field(g); new = R.canvas.subsurface((0, 0, FIELD, FIELD)).copy()
    return {'old': old, 'new': new, 't': 0}


def load_best():
    try:
        return json.load(open(HISCORE)).get(cave_data.TITLE, 0)
    except Exception:
        return 0


def save_best(v):
    try:
        try:
            data = json.load(open(HISCORE))
        except Exception:
            data = {}
        data[cave_data.TITLE] = v
        json.dump(data, open(HISCORE, 'w'))
    except OSError:
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bin', help='path to the original Cave_Of_Dead.bin (default: search ./, program dir, ./data, $CAVE_BIN)')
    ap.add_argument('--level', type=int, default=1, help='start level 1..%d' % NLEVELS)
    ap.add_argument('--tick', type=int, default=90, help='milliseconds per game tick (default 90)')
    a = ap.parse_args()
    if a.bin and not os.path.isfile(a.bin):
        sys.exit('File not found / Файл не найден: %s' % a.bin)
    path = cave_data.find_bin(a.bin)
    if not path:
        sys.exit('Cannot find Cave_Of_Dead.bin.\nPut your copy of the original game file next to this program, '
                 'or run:  python3 cave_of_death.py --bin /path/to/Cave_Of_Dead.bin\n'
                 'Не найден Cave_Of_Dead.bin: положите оригинальный файл рядом с программой или укажите --bin.')
    try:
        cave_data.load(path)
    except ValueError as e:
        sys.exit(str(e))
    pygame.init()
    pygame.display.set_caption(cave_data.TITLE.title())
    screen = pygame.display.set_mode((FIELD * SCALE + 2 * MARGIN, (FIELD + HUD_H) * SCALE + 2 * MARGIN), pygame.RESIZABLE)
    R = Renderer(screen)
    snd = make_sounds()
    clock = pygame.time.Clock()
    best = load_best()
    state, tick_ms, acc = 'title', a.tick, 0
    g = Game(max(0, min(NLEVELS - 1, a.level - 1)))
    held, freeze, flash, flash_t, suicide = [], 0, '', 0, False
    slide, pending_old, SLIDE_MS = None, None, 1500
    keymap = {pygame.K_LEFT: LEFT, pygame.K_a: LEFT, pygame.K_RIGHT: RIGHT, pygame.K_d: RIGHT,
              pygame.K_UP: UP, pygame.K_w: UP, pygame.K_DOWN: DOWN, pygame.K_s: DOWN}
    start_level = g.level
    while True:
        dt = clock.tick(60)
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    return
                if e.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen()
                if state == 'title' and e.key in (pygame.K_RETURN, pygame.K_SPACE):
                    g = Game(start_level); state = 'play'
                elif state in ('over', 'won') and e.key in (pygame.K_RETURN, pygame.K_SPACE):
                    state = 'title'
                elif state == 'play':
                    if e.key in keymap:
                        held.append(keymap[e.key])
                    elif e.key == pygame.K_r:
                        suicide = True
                    elif e.key == pygame.K_p:
                        state = 'paused'
                    elif e.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                        tick_ms = max(30, tick_ms - 10)
                    elif e.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                        tick_ms = min(300, tick_ms + 10)
                    elif e.key == pygame.K_n:
                        g.load_level((g.level + 1) % NLEVELS)
                    elif e.key == pygame.K_b:
                        g.load_level((g.level - 1) % NLEVELS)
                elif state == 'paused' and e.key == pygame.K_p:
                    state = 'play'
            if e.type == pygame.KEYUP and e.key in keymap and keymap[e.key] in held:
                held.remove(keymap[e.key])
        if flash_t > 0:
            flash_t -= dt
        if state == 'play':
            if slide:
                slide['t'] += dt
                if slide['t'] >= SLIDE_MS:
                    slide = None; acc = 0
            elif freeze > 0:
                freeze -= dt
                if freeze <= 0 and pending_old is not None:
                    slide = start_slide(R, g, pending_old); pending_old = None
                    if 'whoosh' in snd: snd['whoosh'].play()
            else:
                acc += dt
                while acc >= tick_ms and freeze <= 0 and not slide:
                    acc -= tick_ms
                    was_moving, marker = g.pmoving, None
                    if was_moving:
                        marker = {(0, -1): MARK_UP, (0, 1): MARK_DOWN, (-1, 0): MARK_LEFT, (1, 0): MARK_RIGHT}[(g.pdx, g.pdy)] + 1
                    ev = g.tick(held[-1] if held else None, suicide)
                    suicide = False
                    R.arrival = (g.px, g.py, marker) if (was_moving and not g.pmoving and marker) else None
                    for n in ev:
                        if n in snd:
                            snd[n].play()
                    if 'die' in ev and g.status == 'playing':
                        freeze = 900; flash, flash_t = 'OUCH!', 1500; pending_old = g.death_snapshot
                    if 'level_complete' in ev and g.status == 'playing':
                        flash, flash_t = 'LEVEL CLEAR', 1200
                        slide = start_slide(R, g, g.complete_snapshot)
                        if 'whoosh' in snd: snd['whoosh'].play()
                    if g.status != 'playing':
                        best = max(best, g.score); save_best(best)
                        state = 'over' if g.status == 'game_over' else 'won'
                        break
        # ---- draw
        if state == 'title':
            R.draw_field(g); R.draw_hud(g)
            R.banner([(cave_data.TITLE, True), ('BK0010 original, Python port', False), ('', False),
                      ('ENTER - play', False), ('arrows/WASD move  R restart', False),
                      ('P pause  +/- speed', False), ('best score: %d' % best, False)],
                     [(240, 50, 40), (240, 240, 80), (0, 0, 0), (40, 220, 60), (200, 200, 200), (200, 200, 200), (240, 240, 80)])
        else:
            if slide:
                p = min(1.0, slide['t'] / SLIDE_MS); off = int((1 - (1 - p) ** 2) * FIELD)   # ease-out
                R.canvas.fill((0, 0, 0))
                R.canvas.blit(slide['old'], (0, off)); R.canvas.blit(slide['new'], (0, off - FIELD))
            elif freeze > 0 and g.death_snapshot:
                R.draw_field(g, g.death_snapshot)
            else:
                R.draw_field(g)
            R.draw_hud(g)
            if flash_t > 0 and state == 'play':
                R.toast(flash)
            if state == 'paused':
                R.banner([('PAUSED', True)])
            elif state == 'over':
                R.banner([('GAME OVER', True), ('score %d' % g.score, False), ('best %d' % best, False)], [(240, 50, 40), (240, 240, 80), (240, 240, 80)])
            elif state == 'won':
                R.banner([('YOU WIN!', True), ('score %d' % g.score, False)], [(40, 220, 60), (240, 240, 80)])
        R.present()


if __name__ == '__main__':
    main()
