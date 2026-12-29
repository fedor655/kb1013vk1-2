# KB1013VK1-2: a transistor-level model of the chip

The KB1013VK1-2 (КБ1013ВК1-2) is a Soviet single-chip microcomputer of the first half of the 1980s. It was the basis of the Elektronika handheld games, including "Nu, pogodi!" («Ну, погоди!»). This repository contains its circuit, reconstructed from two photographs of the die, and a model that executes a program on the circuit itself, transistor by transistor.

### ▶ [Open the model in the browser](https://fedor655.github.io/kb1013vk1-2/) (in Russian)

> [!WARNING]
> **The circuit almost certainly contains errors.** It was reconstructed from photographs by a neural network, Claude (Anthropic). No chip specialist has reviewed the result, and the model has not been compared with a real chip. Successful execution of a program shows that the circuit is functional. It does not prove that every element was read correctly.
>
> [Sources of errors, an estimate of their number and the less reliable areas](docs/limits.md) (in Russian)

> [!IMPORTANT]
> **The program in the model is not the original one.** It is called "Wolf and eggs" («Волк и яйца»), was written from scratch for this project and contains no Nintendo code. The factory program of "Nu, pogodi!" is identical, byte for byte, to that of Nintendo's Mickey Mouse, and the rights in the original program belong to Nintendo. The factory program is published neither on the page of the model nor in the repository. The project is not affiliated with Nintendo and is not endorsed by it.
>
> At the request of a rights holder, disputed materials will be corrected or removed. [Rights and licences](docs/rights.md) (in Russian)

[![Model of the die in the browser](docs/img/page.jpg)](https://fedor655.github.io/kb1013vk1-2/)

*[Русская версия](README.md)*

## What the model shows

An emulator reproduces the behaviour of a processor from a description of its instructions. In this model the instructions are not described anywhere. Only the transistors and the connections between them are given, and the execution of instructions results from their switching. A transistor is represented by a switch that is either open or closed; such a model is called switch-level. Currents and voltages are not calculated.

The page of the model provides:

- the state of every net of the die while a program is running (a net is everything that is electrically connected together);
- a game with its display, buttons and sound;
- the photographs of the die in full resolution, with the recognised transistors marked;
- removal of any transistor and observation of the consequences.

## Object of study

| Parameter | Value |
|---|---|
| Type | 4-bit single-chip microcomputer with a liquid-crystal display driver |
| Functional equivalent | Sharp SM5A, used in the first 15 Nintendo Game & Watch models |
| Technology | CMOS, aluminium gates, one metal layer |
| Die size | about 4 × 5 mm |
| Program memory | 1827 bytes |
| Data memory | 65 cells of 4 bits |
| Display | 72 segments: 36 pins and 2 common electrodes |
| Clock | 16,384 machine cycles per second, 32,768 Hz crystal |

The history of the chip, information about its designers and earlier work are collected in [Origin of the chip](docs/origin.md) (in Russian).

## Source data

Two panoramas of the same die, taken by [Lisin YT](https://www.youtube.com/@lisinyt) at 10× magnification, were used: one with the metal layer (10,309 × 7740 pixels) and one after the metal had been etched away (10,345 × 7849 pixels). One pixel corresponds to about 0.58 µm. The narrowest track is about 8 pixels wide.

Reduced copies of the photographs are in [`photos/`](photos/), the full versions are in [Releases](https://github.com/fedor655/kb1013vk1-2/releases). Every element of the circuit has coordinates on the photograph, so any transistor can be checked independently.

## Method

1. **Image registration.** The image with metal was mapped to the coordinates of the image without metal. The residual error is less than one pixel.
2. **Layer segmentation.** Metal, n+ and p+ diffusion areas (silicon with two kinds of dopant), the field (areas under thick oxide) and contact windows (openings in the oxide where metal meets silicon) were separated by colour and brightness.
3. **Construction of connections.** Areas of metal and diffusion became the vertices of a graph, contacts became its edges. A connected component of the graph forms a net.
4. **Regular blocks.** The data memory, the program memory and the instruction register were assembled from templates. The position of every cell was checked on the photograph.
5. **Error correction.** Violations of CMOS logic and failures in simulation pointed to places of wrong recognition. Each such place was examined again on the photographs. More than 2000 corrections were made, and 399 transistors were added without automatic recognition.
6. **Simulation and verification.** The circuit was run in a switch-level model and compared with a reference model of the processor, a program that executes the same instructions from their description.

All stages were carried out by the neural network. Detailed description: [Method of reconstruction](docs/how-it-was-read.md) (in Russian).

## Results

| Circuit elements | Number |
|---|---|
| Transistors, including the factory program (it is fixed during manufacture: a transistor stands for one, its absence for zero) | 14,703 |
| Transistors outside the program memory | 8,479 |
| Nets | 4,444 |
| Pads | 57 |
| Load capacitors | 310 |
| Resistors | 2 |

Main findings:

- The reconstructed circuit executes the factory program and arbitrary programs.
- [Eight differences](docs/instructions.md#отличия-от-модели-mame) (in Russian) from the processor model of the MAME emulator were found in the behaviour of the reconstructed circuit. They have not been checked on a real chip.
- The function of two [test pins](docs/factory-modes.md) (in Russian) was derived from the circuit. Simulation shows that the program can be read through them without opening the package. This has not been checked on a real chip.
- For each of the 8,479 transistors, [the effect of its removal](docs/verification.md#испытание-удалением-транзисторов) (in Russian) was determined: for 82% operation is disturbed, 14% have a redundant counterpart, and for 4% no effect was detected.

The results that could not be found in published work, and the degree to which they are confirmed, are given in [New results](docs/results.md) (in Russian).

## Verification

| Test | Volume | Discrepancies |
|---|---|---|
| Factory program, earlier versions of the circuit | 77.6 million instructions | 0 |
| Factory program, published version of the circuit | 1.1 million instructions | 0 |
| Random programs, earlier versions of the circuit | 504 programs, 864 thousand instructions | 0 |
| Random programs, published version of the circuit | 138 programs, 259 thousand instructions | 0 |
| [Program of the project](program/), published version of the circuit | 4.4 million instructions | 0 |
| Checksums of the program read from the die | CRC32 and SHA-1 | match the [known values](docs/verification.md#контрольная-сумма-программы) (in Russian) |
| Repeated inspection of random transistors on the photographs | 100 transistors | 0 |

The absence of discrepancies does not rule out errors. The inspection of 100 random transistors is compatible with up to 3% of wrong elements, that is, about 250. Two bits of the program were initially read incorrectly, and 65 million executed instructions did not reveal the error. The conditions and limits of every test are described in [Verification](docs/verification.md) (in Russian).

## Program in the memory of the model

The factory program is not included in the repository. The program of the game "Nu, pogodi!" is [identical](docs/origin.md#родственные-микросхемы) (in Russian), byte for byte, to that of Nintendo's Mickey Mouse. The die under study carries a modified version of it, known from the game "Razvedchiki kosmosa" («Разведчики космоса», Space Explorers). The rights in the original program belong to Nintendo.

The program of "Nu, pogodi!" had been extracted from the chip before the project began. In 2015 Igor Rychenkov recognised it from a photograph of an opened die and wrote an emulator of the game ([account of the work](https://sfrolov.livejournal.com/175067.html), in Russian). The checksums of the programs of "Nu, pogodi!" and "Razvedchiki kosmosa" are given in the [MAME source code](https://github.com/mamedev/mame/blob/master/src/mame/handheld/hh_sm510.cpp). More: [Earlier work](docs/origin.md#предшествующие-работы) (in Russian).

The memory of the model holds a [program](program/) written for the project from scratch. It reproduces the functions of the factory game: two games, high scores, a clock and an alarm. A program read from one's own chip can be opened on the page of the model: the file stays in the browser and is not transmitted anywhere.

The page offers three drawings of the display. The main one reproduces the display of the game "Elektronika IM-02"; the other two were created for the project. [Rights in the program, drawings and photographs](docs/rights.md) (in Russian).

## Contents of the repository

The descriptions inside the folders are in Russian.

| Section | Contents |
|---|---|
| [`netlist/`](netlist/) | the circuit as tables: transistors, nets, pads, capacitors |
| [`photos/`](photos/) | photographs of the die |
| [`web/`](web/) | the page of the model and the switch-level model of the circuit |
| [`program/`](program/) | the program for the chip and the assembler |
| [`lab/`](lab/) | reproducible tests |
| [`tools/`](tools/) | the programs used to reconstruct the circuit from the photographs |
| [`docs/`](docs/) | documentation |

Documentation:

- [Origin of the chip and earlier work](docs/origin.md) (in Russian)
- [Method of reconstruction](docs/how-it-was-read.md) (in Russian)
- [Layout of the die](docs/die.md) (in Russian)
- [Structure and operation of the chip](docs/how-it-works.md) (in Russian)
- [Instruction set](docs/instructions.md) (in Russian)
- [Test modes](docs/factory-modes.md) (in Russian)
- [Verification](docs/verification.md) (in Russian)
- [Errors and limitations](docs/limits.md) (in Russian)
- [New results](docs/results.md) (in Russian)
- [Open questions](docs/open-questions.md) (in Russian)
- [Technical log](docs/journal.md) (in Russian)

## Reproduction

[Node.js](https://nodejs.org) version 18 or newer is required.

```
git clone https://github.com/fedor655/kb1013vk1-2
cd kb1013vk1-2
node lab/exam.js 1 5              # five random programs, comparison of all registers
node lab/break.js 5307            # removal of transistor 5307 and analysis of the consequences
```

The page of the model also opens without a server: `web/index.html`. The full-resolution photographs are not loaded in this case.

Reports of errors and results of measurements on a real chip are welcome in [Issues](https://github.com/fedor655/kb1013vk1-2/issues).

## Authors and sources

- **[Lisin YT](https://www.youtube.com/@lisinyt)** — decapsulation and microphotography of the die, [video](https://www.youtube.com/watch?v=jzJBuuAwXrc) (in Russian). Co-author of the project.
- **[fedor655](https://github.com/fedor655)** — formulation of the task, project management.
- **Claude (Anthropic)** — recognition, circuit, switch-level model, tests, program, documentation.

The reference model of the processor is based on the sm510 core of the [MAME](https://github.com/mamedev/mame/tree/master/src/devices/cpu/sm510) emulator, written by hap. The author of the photographs and the authors of MAME bear no responsibility for errors of the reconstruction. [Full list](AUTHORS.md) (in Russian).

## Licences

Programs are under the [MIT](LICENSE) licence, the reference model of the processor under [BSD-3-Clause](LICENSES/BSD-3-Clause.txt), data and texts under [CC BY 4.0](LICENSES/CC-BY-4.0.txt). These licences do not cover the photographs of the die, the drawing of the IM-02 display, some details of the other two drawings (measured on a photograph by perepelin30, CC BY-SA 4.0) or trade marks. The applicable terms are given in [Rights and licences](docs/rights.md) (in Russian).
