# Reverse-engineering notes

File: BK `.bin` = load address (0o1000), length, image. The first word is `JMP @#37664`: a loader that moves the image
from 0o1004 to 0o720 and jumps to 0o1000. All addresses below are octal, *after* relocation.

| Address | Meaning |
|---|---|
| 3136 | map, 16x16 bytes (cell codes, see `cave_core.py`) |
| 3756 | 22 tile pointers; tiles are 16x16 px, 2 bpp, 4 bytes/row, low bits = left pixel |
| 20000 | 76 levels x 104 bytes, 256 cells x 3 bits (5 per word, top bit unused) |
| 7272/7273 | player position in half-tile units (odd = mid-step); 7274/7275 last direction |
| 7464 | main loop head: player -> 11554 world scan -> 12604 checks -> 12724 monsters -> 14040 player check |
| 11554 | physics: scan rows bottom-up, left to right; 8/10 = fall started, 9/11 = falling |
| 12162 | flag that alternates left/right preference when a skull/crystal rolls off something |
| 12412 | explosion: 3x3 area -> crystals (and, as a quirk, the scan skips the blast columns afterwards) |
| 13154 | monster AI: candidates up/left/down/right, drop reverse, pick max of |dx+sx|+|dy+sy| |
| 4106 / 4110 / 12700 | level / lives / score variables |

Quirks reproduced on purpose: everything non-empty counts as "something below" for rolling (also dirt),
`sign(0)` is +1 in the monster AI, and the crystal cell is replaced by a walking marker as soon as the player starts a step.

## Two file layouts
- `Cave_Of_Dead.bin`: load address 0o1000, first word `JMP @#37664` (a loader at the end moves the image from 0o1004 to 0o720).
- `Bolder_dash.bin`: load address 0o732, plain image, same run-time addresses as above.
- Another `bolderdash.bin` seen in the wild is a self-extracting packed file (starts with `MOV PC,R4`); not supported.
Byte comparison of the run-time images: same code, differences only in tiles, 15 levels, title/texts, name entry,
joystick masks (@2614), menu item count (@2112/@2176) and a checksum (@15166).
