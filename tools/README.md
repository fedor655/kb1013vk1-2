# Инструменты

Программы, которыми схема снята с фотографий. Их писала нейросеть по ходу дела, пояснения внутри на английском, и описания в таблицах ниже взяты прямо из них. Это рабочие инструменты одного проекта, а не готовый продукт, и ошибки в них тоже возможны.

Чтобы повторить с начала, нужны снимки из [папки Lisin YT](https://drive.google.com/drive/folders/1w8KKNV0QG8LArJFnCUi_YeTZEaJWsvS4) («10х.jpg» и «10х без металла.jpg»), Python с NumPy, SciPy, OpenCV и scikit-image и около 8 ГБ места. Пути вида `D:/kb1013-work` замените на свои. Порядок шагов описан в начале [дневника](../docs/journal.md) (шаг 4 там устарел: вместо `tiles.py merge` схему собирает `egraph.py <work> overrides_chip.json build`) и в [рассказе о чтении](../docs/how-it-was-read.md).

## Подготовка снимков

| Файл | Что делает |
|---|---|
| [`prep_full.py`](prep_full.py) | Decode the two full-die photos once into raw memory-mappable .npy files |
| [`register_global.py`](register_global.py) | Global registration of the metal (10x) image onto the no-metal (10x) image |
| [`local_register.py`](local_register.py) | Refine metal->no-metal alignment for one region and cut the aligned pilot crops |
| [`global_wells.py`](global_wells.py) | p-well mask for the whole die (wells can be larger than any tile) |
| [`tiles.py`](tiles.py) | Whole-die processing in overlapping tiles |
| [`crop_pair.py`](crop_pair.py) | Cut aligned crops from the no-metal and metal 10x mosaics |

## Распознавание

| Файл | Что делает |
|---|---|
| [`extract.py`](extract.py) | Transistor-level netlist extraction from an aligned (no-metal, metal) crop pair |
| [`segment.py`](segment.py) | Layer segmentation for an aligned (no-metal, metal) crop pair |
| [`windows_detect.py`](windows_detect.py) | Detect contact cuts and gate (thin-oxide) windows in a no-metal crop by template matching |
| [`chan.py`](chan.py) | Channels of wide transistors that the window detector missed (input to egraph.py build) |
| [`strips.py`](strips.py) | a second, independent marking of the diffusion level (23 Dec 2026) |
| [`mbridge.py`](mbridge.py) | Bridge breaks in straight metal lines (input to egraph.py build) |
| [`wl.py`](wl.py) | channel sizes and node capacitances from the photos |

## Шаблоны регулярных мест

| Файл | Что делает |
|---|---|
| [`ramtpl.py`](ramtpl.py) | RAM macro: the 13 x 20 bit static RAM of KB1013VK1-2 (SM5A: 5 x 13 nibbles) rebuilt from a cell template instead of the generic extraction (input to egraph.py build, overrides key "ram") |
| [`romtpl.py`](romtpl.py) | ROM word lines as template nets (input to egraph.py build, overrides key "rom") |
| [`irtpl.py`](irtpl.py) | the instruction-register cells above the ROM-decoder matrix, rebuilt from a template |
| [`cinvtpl.py`](cinvtpl.py) | the complement inverters of the instruction-decoder rows (the column at x ~6220-6345 over the ROM), rebuilt from a template |
| [`rom_extract.py`](rom_extract.py) | Read the ROM array (NAND chains of p-transistors) from the no-metal photo |
| [`rom_pmos.py`](rom_pmos.py) | ROM as it lies in the silicon (overrides key "rom": {"model": "pmos"}); replaces the devices of romtpl.py in the finished netlist |

## Сборка схемы и поиск ошибок

| Файл | Что делает |
|---|---|
| [`egraph.py`](egraph.py) | Global element graph of the chip: the netlist, and tools to hunt shorts |
| [`analyze.py`](analyze.py) | CMOS sanity analysis of an extracted transistor netlist |
| [`netstats.py`](netstats.py) | Quick quality metrics of the chip netlist (to compare extraction runs) |
| [`compare_mirror.py`](compare_mirror.py) | Self-consistency check: two mirrored copies of the same cell must give the same transistors and the same connectivity |

## Посмотреть глазами

| Файл | Что делает |
|---|---|
| [`view.py`](view.py) | Raw side-by-side view of both layers for manual tracing |
| [`view_full.py`](view_full.py) | View any die region (global no-metal coordinates) in both layers |
| [`viewwin.py`](viewwin.py) | Debug view of a die region: windows as extracted, plus one net painted |
| [`shownet.py`](shownet.py) | Paint global nets over the die (debugging shorts / opens) |
| [`render_nets.py`](render_nets.py) | Render a zoomed, labelled view of the extracted nets for manual review |

## Запуск

| Файл | Что делает |
|---|---|
| [`sim.py`](sim.py) | Switch-level simulation of an extracted netlist (no timing, equal drive strengths) |
| [`swsim7.py`](swsim7.py) | Python front end of the switch-level simulator core v7 (the model of v6 with a shorter question) (swsim7.dll): fights between drivers are solved as a resistive network, per-node toggle counters, a log of fighting groups |
| [`simlib.py`](simlib.py) | the netlist alone (K = oscillator, reset pad); shared by boot.py, why.py, free.py |
| [`sm5a_emu.py`](sm5a_emu.py) | Behavioural reference model of the Sharp SM5A (KB1013VK1-2) MCU |

Перед `swsim7.py` надо собрать [`swsim7.c`](swsim7.c): `gcc -O3 -march=native -shared -o swsim7.dll swsim7.c -lm`. Модель `sm5a_emu.py` переписана с ядра MAME ([BSD-3-Clause](../LICENSES/BSD-3-Clause.txt)).

## Ручные правки

[`overrides_chip.json`](overrides_chip.json) — почти все места, где распознавание ошиблось: координаты и причина. Программа сборки читает их сама. Последние 15 транзисторов у выводов, 61 конденсатор и 2 резистора добавляют `archive/night28/edge28.py` и `edge29.py`.

## Остальное

- `glass/` — рисунки табло для игры «Лови кристалл»: `python build_art.py pictures` собирает из них `art.js`.
- `publish/` — как из рабочей схемы получаются таблицы в `netlist/` и данные страницы. Без рабочих файлов не запустится, лежит для понимания.
- `archive/` — около семисот разовых опытов: поиск ошибок, сверки, испытания. Не причёсано, оставлено как есть, чтобы можно было проверить любой шаг.
