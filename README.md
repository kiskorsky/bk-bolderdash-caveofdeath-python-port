# Cave of Death / Bolder Dash — Python port

**[Русский](#русский) · [English](#english)**

![screenshot](docs/screenshot.png)

---

## Русский

Неофициальный порт игры **Cave of Death** (клон Boulder Dash для советского компьютера БК-0010) на Python + pygame.
Порт читает и оригинальную **Bolder Dash** для БК-0010, из которой Cave of Death, судя по сравнению кода, и сделана: движок у них один и тот же.
Игровая логика восстановлена дизассемблированием оригинального кода и проверена на точное совпадение с оригиналом.

### Важно: нужен ваш собственный файл игры
Оригинальные графика и уровни **не входят в репозиторий** — они принадлежат автору оригинала.
Программа читает их при запуске из вашей копии `Cave_Of_Dead.bin` или `Bolder_dash.bin` (образ для БК-0010, не упакованный). Упакованные файлы (самораспаковывающиеся) не поддерживаются.

### Запуск
```
pip install pygame
python3 cave_of_death.py --bin /путь/к/Cave_Of_Dead.bin     # или Bolder_dash.bin
```
Если положить `Cave_Of_Dead.bin` или `Bolder_dash.bin` рядом с `cave_of_death.py` (или в папку `data/`, или задать переменную `CAVE_BIN`),
параметр `--bin` не нужен. Другие параметры: `--level N` (стартовый уровень), `--tick МС` (длительность такта, по умолчанию 90).

### Управление
Стрелки / WASD — ход · **R** — потерять жизнь и начать уровень заново (как клавиша в оригинале) · **P** — пауза ·
**+ / −** — скорость · **N / B** — следующий / предыдущий уровень (чит) · **F11** — полный экран · **Esc** — выход.

### Правила (как в оригинале)
- Нужно собрать все кристаллы — уровень завершится, вы получите +1 жизнь. Всего 76 уровней, на старте 10 жизней.
- Землю можно «съедать». Черепа и кристаллы падают и скатываются, череп можно толкать (в том числе цепочку черепов, в любую сторону).
- Раздавленный игрок или монстр взрывается: область 3×3 превращается в кристаллы.
- Монстры идут к игроку, выбирая направление по знаку разности координат, и не разворачиваются назад без нужды.
- Игрок, монстры и падающие предметы двигаются по полклетки за такт (клетка = 2 такта).
- Между уровнями старый уезжает вниз, новый выезжает сверху (как в оригинале).

### Проверка точности
`tools/verify.py` запускает оригинальный машинный код на встроенном мини-эмуляторе PDP-11 и `cave_core.Game`
с одинаковым вводом и сравнивает после каждого такта карту, игрока, монстров, очки и жизни.
На всех 76 уровнях (случайный ввод и бот, собирающий кристаллы) расхождений нет.
```
CAVE_BIN=/путь/к/Cave_Of_Dead.bin python3 tools/verify.py 0,9,21 400 3
python3 -m unittest discover -s tests        # быстрые тесты логики, оригинальные данные не нужны
```

### Структура
| Файл | Назначение |
|---|---|
| `cave_core.py` | вся игровая логика без графики (`Game.tick()` = один проход главного цикла оригинала) |
| `cave_data.py` | чтение тайлов и уровней из вашего `.bin` |
| `cave_of_death.py` | pygame-фронтенд: рендер, ввод, звук, рекорд |
| `tools/` | `pdp11dis.py` — дизассемблер, `emu.py` — мини-эмулятор, `verify.py` — сверка, `extract.py` — выгрузка тайлов в PNG |
| `docs/NOTES.md` | заметки о формате файла и найденных правилах |

### Cave of Death и Bolder Dash: в чём разница
Код игры у них совпадает; различаются графика (в Bolder Dash камни, алмазы, бабочка/светлячок и Рокфорд), 15 уровней из 76 (1, 25, 40–50, 62, 76), заставка, ввод имени для рекорда (в Cave of Death разрешены кириллические буквы), число пунктов меню, цвет заставки и контрольная сумма. Правила и поведение монстров одинаковы: порт сверен с кодом обеих игр.

### Не портировано
Меню (KEYBOARD / JOYSTICK / EDIT), редактор уровней, ввод имени в таблицу рекордов, оригинальные звуки
(вместо них простые синтезированные), магнитофонные экраны.

### Авторы и благодарности
- **Cave of Death** (БК-0010) — автор Peter Sdobnov (имя указано в самой игре в строке «Champion»); по сведениям автора этого порта,
  игра является клоном версии Boulder Dash Алексея Мелентьева для БК. *Эти сведения не проверялись независимо — если вы знаете точнее, пожалуйста, откройте issue.*
- **Bolder Dash** (БК-0010) — на заставке указано «firma <MRLC>»; авторство Алексея Мелентьева, названное автором порта, независимо не проверялось.
- **Boulder Dash** — Peter Liepa и Chris Gray, First Star Software, 1984.
- Этот порт — **Kiskorsky**, фанат игры.
- Реверс-инжиниринг, написание кода порта, эмулятора и тестов выполнены с помощью **Claude** (Claude, Anthropic): ИИ-ассистент по заданию и под руководством Kiskorsky.
- Проект неофициальный и не связан с авторами оригинала, First Star Software и Anthropic.

### Лицензия
Исходный код — [MIT](LICENSE). Лицензия **не распространяется** на оригинальную игру и её данные (графику, уровни).
Если вы правообладатель и хотите, чтобы что-то было изменено, откройте issue.

---

## English

An unofficial Python + pygame port of **Cave of Death**, a Boulder Dash clone for the Soviet BK-0010 computer.
It also reads the original BK-0010 **Bolder Dash**, from which Cave of Death was evidently made: a code comparison shows the same engine.
The game logic was recovered by disassembling the original machine code and is verified to match the original tick by tick.

### Important: you need your own copy of the game file
The original graphics and levels are **not included** in this repository — they belong to the original author.
The program reads them at start-up from your copy of `Cave_Of_Dead.bin` or `Bolder_dash.bin` (BK-0010 tape images, not packed). Packed (self-extracting) files are not supported.

### Run
```
pip install pygame
python3 cave_of_death.py --bin /path/to/Cave_Of_Dead.bin     # or Bolder_dash.bin
```
If `Cave_Of_Dead.bin` or `Bolder_dash.bin` sits next to `cave_of_death.py` (or in `data/`, or `CAVE_BIN` is set), `--bin` is not needed.
Other options: `--level N` (start level), `--tick MS` (tick length, default 90).

### Controls
Arrows / WASD move · **R** lose a life and restart the level (the original's key) · **P** pause · **+ / −** speed ·
**N / B** next / previous level (cheat) · **F11** fullscreen · **Esc** quit.

### Rules (as in the original)
- Collect every crystal to clear the level (+1 life). 76 levels, 10 lives to start with.
- Dirt can be eaten. Skulls and crystals fall and roll off; skulls can be pushed (whole rows, in any direction).
- A crushed player or monster explodes: the 3×3 area turns into crystals.
- Monsters head towards the player using the sign of the coordinate difference and avoid turning back unless forced.
- The player, monsters and falling objects move half a tile per tick (a tile takes 2 ticks).
- Between levels the old one slides down and the new one slides in from the top, as in the original.

### Accuracy check
`tools/verify.py` runs the original machine code on a built-in mini PDP-11 emulator next to `cave_core.Game`,
feeds both the same input and compares map, player, monsters, score and lives after every tick.
No differences on all 76 levels (random input and a crystal-collecting bot).
```
CAVE_BIN=/path/to/Cave_Of_Dead.bin python3 tools/verify.py 0,9,21 400 3
python3 -m unittest discover -s tests        # quick logic tests, no original data needed
```

### Layout
| File | Purpose |
|---|---|
| `cave_core.py` | all game logic, no graphics (`Game.tick()` = one pass of the original main loop) |
| `cave_data.py` | reads tiles and levels from your `.bin` |
| `cave_of_death.py` | pygame front end: rendering, input, sound, best score |
| `tools/` | `pdp11dis.py` disassembler, `emu.py` mini emulator, `verify.py` comparison, `extract.py` tile sheet dump |
| `docs/NOTES.md` | notes on the file format and the rules found |

### Cave of Death vs Bolder Dash
The game code is the same; they differ in graphics (Bolder Dash has boulders, diamonds, butterfly/firefly and Rockford), 15 of the 76 levels (1, 25, 40–50, 62, 76), the title screen, high-score name entry (Cave of Death allows Cyrillic letters), the menu item count, a title colour and a checksum. Rules and monster behaviour are identical: the port is verified against the code of both games.

### Not ported
The menu (KEYBOARD / JOYSTICK / EDIT), the level editor, high-score name entry, the original sounds
(simple synthesized ones are used instead), tape-loading screens.

### Credits
- **Cave of Death** (BK-0010) — by Peter Sdobnov (the name appears in the game's own "Champion" line); according to the maintainer of this port
  it is a clone of Alexey Melentyev's BK version of Boulder Dash. *This has not been independently verified — if you know better, please open an issue.*
- **Bolder Dash** (BK-0010) — the title screen says "firma <MRLC>"; the authorship by Alexey Melentyev given by the maintainer has not been independently verified.
- **Boulder Dash** — Peter Liepa and Chris Gray, First Star Software, 1984.
- This port — **Kiskorsky**, a fan of the game.
- Reverse engineering, the port, the emulator and the tests were written with **Claude** (Anthropic's AI assistant), directed by Kiskorsky.
- Unofficial; not affiliated with the original authors, First Star Software or Anthropic.

### License
Source code: [MIT](LICENSE). The license does **not** cover the original game or its data (graphics, levels).
If you are a rights holder and want something changed, please open an issue.
