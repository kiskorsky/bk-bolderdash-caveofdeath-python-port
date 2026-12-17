"""Loads tiles and levels from the user's own copy of the original BK0010 game file.

The original game data is NOT part of this repository. Point the program at your
`Cave_Of_Dead.bin` (--bin PATH, the CAVE_BIN environment variable, or just put the file
next to the program) and the data is extracted at start-up.

Layout of the original image (after the tape loader moves it from 0o1004 to 0o720):
  0o3756   table of 22 tile pointers (2 bits/pixel, 16x16 px, 4 bytes per row)
  0o20000  76 levels, 104 bytes each: 256 cells x 3 bits, 5 cells per 16-bit word
"""
import os
import struct

NTILES, NLEVELS = 22, 76
TILES = []     # filled in place by load(): 22 tiles, each 16 rows of 16 chars ('0'..'3' = BK colour index)
LEVELS = []    # filled in place by load(): 76 levels, each 16 rows of 16 chars (cell codes, see cave_core)

CANDIDATES = ('Cave_Of_Dead.bin', 'cave_of_dead.bin', 'Cave_of_Dead.bin', 'CAVE_OF_DEAD.BIN',
              'Bolder_dash.bin', 'bolder_dash.bin', 'Bolder_Dash.bin')
TITLE = 'CAVE OF DEATH'     # set by load(): which game the file contains


def find_bin(cli_path=None):
    """Return the path of the original .bin or None."""
    here = os.path.dirname(os.path.abspath(__file__))
    paths = [cli_path, os.environ.get('CAVE_BIN')]
    for d in (os.getcwd(), here, os.path.join(here, 'data')):
        paths += [os.path.join(d, n) for n in CANDIDATES]
    for p in paths:
        if p and os.path.isfile(p):
            return p
    return None


def load_image(path):
    """Return a 64K memory image as the game sees it at run time (handles both known file layouts)."""
    d = open(path, 'rb').read()
    if len(d) < 8:
        raise ValueError('file too short')
    base, length = struct.unpack('<HH', d[:4])
    if length != len(d) - 4:
        raise ValueError('%s: BK .bin header does not match the file size' % path)
    first = struct.unpack('<H', d[4:6])[0]
    if first == 0o10704:       # MOV PC,R4 -- the self-extracting packer stub
        raise ValueError('%s is a packed file (self-extracting). Unpack it first, e.g. dump the memory '
                         'in a BK0010 emulator after the game has started.' % path)
    mem = bytearray(65536)
    mem[base:base + length] = d[4:]
    if base == 0o1000 and d[4:8] == struct.pack('<HH', 0o137, 0o37664):
        # "Cave of Death" layout: a loader at the end moves the image from 0o1004 down to 0o720
        mem[0o720:0o720 + (0o37664 - 0o1004)] = mem[0o1004:0o37664]
    return mem


def load(path):
    global TITLE
    mem = load_image(path)
    w = lambda a: mem[a] | (mem[a + 1] << 8)

    tiles = []
    for i in range(NTILES):
        p = w(0o3756 + 2 * i)
        if not 0o1000 <= p <= 0o37000:
            raise ValueError('%s does not look like a supported BK0010 Boulder Dash game' % path)
        rows = []
        for y in range(16):
            row = ''
            for x in range(2):
                v = w(p + y * 4 + x * 2)
                row += ''.join(str((v >> (2 * k)) & 3) for k in range(8))   # low bits = left pixel
            rows.append(row)
        tiles.append(rows)

    levels = []
    for n in range(NLEVELS):
        a = 0o20000 + n * 104
        bits = ''.join(format(w(a + 2 * i), '016b')[1:] for i in range(52))   # top bit of each word unused
        rows = [''.join(str(int(bits[(r * 16 + c) * 3:(r * 16 + c) * 3 + 3], 2)) for c in range(16))
                for r in range(16)]
        flat = ''.join(rows)
        if flat.count('4') != 1 or flat.count('6') + flat.count('7') < 1:
            raise ValueError('%s does not look like a supported BK0010 Boulder Dash game (level %d)' % (path, n + 1))
        levels.append(rows)
    TILES[:] = tiles
    LEVELS[:] = levels
    TITLE = 'BOLDER DASH' if b'>BOLDER DASH' in bytes(mem[0o17000:0o20100]) else 'CAVE OF DEATH'
    return TILES, LEVELS
