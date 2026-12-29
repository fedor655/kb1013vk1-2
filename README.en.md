# KB1013VK1-2, a living die

The 4-bit microcontroller of «Nu, pogodi!» and more than ten other Soviet Elektronika handheld games of the 1980s, a relative of the Sharp SM5A of Nintendo's first Game & Watch games. Read from die photographs and run **transistor by transistor**.

### ▶ [Run it in the browser](https://fedor655.github.io/kb1013vk1-2/) (the page is in Russian)

> [!WARNING]
> **There are almost certainly mistakes here.** The circuit (the *netlist*: the list of all transistors and of the wires between them) was read from two photographs by an AI, Claude, not by an engineer, and repaired until the factory's game ran on it. The same AI wrote all the programs and texts. It all works, but the chance that some transistors, wires and sizes were read wrongly is extremely high. Nobody has compared the copy with a real chip, and no engineer has reviewed it.
>
> [How it was made and where mistakes come from](#how-it-was-made) · [Where to expect them](docs/limits.md) (in Russian)

[![The page](docs/img/page.jpg)](https://fedor655.github.io/kb1013vk1-2/)

Nothing to install. The page does not run an emulator, it runs the netlist itself. An emulator is a retelling: somebody described what every instruction of the processor does. Here nobody described the instructions, there are only transistors and wires, and the program runs on them by itself. The transistors are simplified to switches, open or closed; currents and voltages are not modelled. You can watch the signals travel along the wires, and cut out any transistor to see what breaks.

We [found](docs/origin.md) no other transistor-level model of this chip.

*[Русская версия](README.md)*

## How it was made

The work was done by an AI, [Claude](https://claude.com), in four weeks of December 2026. A human, [fedor655](https://github.com/fedor655), had the idea, set the tasks and decided where to go next, but did not check the transistors themselves.

1. We started from two photographs of the die, one with the metal and one without it. [Lisin YT](https://www.youtube.com/@lisinyt) took and shared them.
2. A program written by the AI found the tracks, contacts and gates on the photographs and joined them into a netlist.
3. Where the program was wrong, the AI looked at the photograph itself and corrected it. There are more than two thousand such corrections; 399 transistors were placed by the AI itself, one by one.
4. The netlist was run in a simulator and repaired until the factory's game ran on it.
5. The finished netlist was tested with random programs, by cutting out transistors, and against the 1987 article by the chip's designers.

### Why there are probably many mistakes

- **It was repaired until it worked.** A mistake that disturbs nothing is still inside.
- **There are only two detailed photographs**, and small places cannot be photographed again. The narrowest track is eight pixels wide, and specks and scratches hide some places.
- **The tests do not see everything.** About one transistor in six can be cut out and none of the tests will notice.
- **The sample is small.** A hundred random transistors looked at once more before publishing were all right. But that rules out only gross failure: up to 3%, some 250 transistors, may still be wrong.
- **There have been mistakes before.** Two bits of the program were read wrongly, yet the game ran, and 65 million compared instructions did not show it. Fifteen forgotten transistors turned up at the very end: 11 in a second look at the die, 4 more thanks to the old article.
- **The software model is not quite independent.** The netlist was compared with a model of the processor, but in several places the model itself had to be corrected to match the netlist. If the netlist is wrong there, both are wrong.
- **The same AI wrote the descriptions**, and they may contain mistakes too.

### What is checked best

- The factory's program was read from the photographs bit for bit: CRC32 `553e2b09` and SHA-1 are those of `im-13.bin` in MAME, the large open-source emulator of old games.
- The order of the pads, the memories and the instruction set agree with the article by the chip's designers, except for four details ([list](docs/instructions.md#чем-кристалл-отличается-от-статьи-1987-года), in Russian) and one pin, 16.

Found a mistake, or can you read a real chip? Please write in [Issues](https://github.com/fedor655/kb1013vk1-2/issues). That is the best help.

## What is here

| | |
|---|---|
| [`netlist/`](netlist/) | every transistor, wire, pad and capacitor as CSV, most of it also as one JSON file |
| [`web/`](web/) | the page: a switch-level simulator in Rust/WebAssembly and a software model of the processor that runs beside it and is compared with it at every step |
| [`program/`](program/) | our own small game in assembly language, with its assembler |
| [`lab/`](lab/) | test bench for Node.js: random programs, reading the program memory through the pads, faults |
| [`tools/`](tools/) | how the netlist was extracted from the photographs, with the list of manual corrections |
| [`docs/`](docs/) | descriptions (in Russian) |

## In short

- 14,703 transistors with the factory's program (every 1 of the program is a transistor too), 4,444 wires, 57 pads. With our own game on the page there are 12,853. CMOS, aluminium gates, one metal layer. The die carries the numbers 1 to 10, probably one for each photomask.
- The factory's program is a modified version of the «Nu, pogodi!» program; in MAME the same file belongs to another game, «Razvedchiki kosmosa» (Explorers of Space, IM-13). It has a hidden third game, already described in MAME: hold «Игра А» (Game A), press «Игра Б» (Game B), let go of А first, then of Б. This works only with the factory's program, not with our game on the page.
- Over the course of the work, successive versions of the netlist ran 77.6 million instructions of the factory's game and 864 thousand instructions of random programs beside a software model of the processor: no difference. This does not prove that there are no mistakes.
- Behaviour of the netlist that MAME's model of the processor does not have:
  - only the first byte of a skipped two-byte instruction is skipped;
  - `SSR` also overwrites the return address;
  - CN is a flag separate from BP;
  - `SMF` with CN set clears m′;
  - only three bits of the operand of `5E` are decoded;
  - `CEND` clears BL, BM, C, CB and the return register and leaves F in the accumulator;
  - after power-on R is 0 and BP is whatever it happens to be;
  - rows D–F of the data memory do not exist, writes to them are lost.
- What the two test inputs do, worked out in detail: TEST1 low = instructions from outside, TEST0 low = the program memory shown on eight segment pins. So it should be possible to dump the ROM without decapping.
- Each of the 8,479 transistors outside the program memory was cut out in turn: for 82% of them something breaks, 14% have a twin beside them, and for 4% nothing seems to change.

## Try it

Needs [Node.js](https://nodejs.org) 18 or newer. The page also opens from disk: `web/index.html`.

```
git clone https://github.com/fedor655/kb1013vk1-2
cd kb1013vk1-2
node lab/exam.js 1 5              # five random programs on the transistors, all registers compared
node lab/readout.js               # the ROM through the pads
```

The factory's program and the characters of the original game belong to others and are not in this repository; our own game sits in the ROM instead. A dump of your own chip can be opened on the page and stays in your browser: 1856 bytes, page × 64 + the value of the step counter, hex 80 in place 3F of every page.

## Credits

- **[Lisin YT](https://www.youtube.com/@lisinyt)**, co-author: decapped and photographed the die ([video](https://www.youtube.com/watch?v=jzJBuuAwXrc), [panoramas](https://drive.google.com/drive/folders/1w8KKNV0QG8LArJFnCUi_YeTZEaJWsvS4)). None of this would exist without the photographs.
- **[fedor655](https://github.com/fedor655)**: idea and project lead.
- **Claude (Anthropic)**: recognition, netlist, simulator, tests, page, game and texts.

The software model of the processor is rewritten from the sm510 core of [MAME](https://github.com/mamedev/mame/tree/master/src/devices/cpu/sm510) by hap. All mistakes in reading the photographs are ours, not those of Lisin YT or MAME.

Programs: [MIT](LICENSE). Model of the processor: [BSD-3-Clause](LICENSES/BSD-3-Clause.txt). Data, drawings and texts: [CC BY 4.0](LICENSES/CC-BY-4.0.txt), except the digits, clock signs, labels and case of the game, which were measured on a photograph by perepelin30: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). [What belongs to whom](docs/rights.md) (in Russian).
