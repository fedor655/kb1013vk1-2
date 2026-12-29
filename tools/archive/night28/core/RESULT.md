# The simulator core: the same chip, 2.4 times as fast

Files: `core.wasm`, `src/core.rs` (the new core), `same.js` (proof that nothing changed), `speed.js` (the timing), `frozen/` (what the two scripts read: driver, netlists and exam tools as they were on 29 December, so that the proof can be repeated), `lab/`, `work/` (drafts and tools, not needed).

## Result

`node speed.js 10` on 29 December, 10 rounds of 2000 cycles after 20 000 cycles, microseconds of the processor per cycle (the real chip: 61.0), other programs were running on the computer:

| | best | median | worst | faster, median of the rounds | memory | looks at islands per cycle |
|---|---|---|---|---|---|---|
| old core | 47.0 | 55.0 | 156.5 | 1.00 | 43.5 MB | 1203.9 |
| new core | 23.0 | 23.5 | 31.5 | 2.39 | 5.9 MB | 291.5 |

The goal of twice as fast is reached. Three times as fast is not reached in the median; in bad minutes of the computer (little cache left) the new core is up to five times as fast.

Work per cycle without the noise of the computer (operations and jumps of the machine code, counted by instrumenting the wasm, 1000 cycles of the game):

| | old | new |
|---|---|---|
| wasm operations | 350 100 | 185 100 |
| badly predicted jumps (model) | 3 360 | 1 950 |
| questions to islands (`asked`) | 1 200 | 290 |
| large tables | up to 45 MB | none |

Costs of the change: `core.wasm` has 114 KB instead of 28 KB. Cutting the chip into islands (once, at the first `settle`) takes about 41 ms instead of 10 ms. Breaking a transistor of the program memory takes about 3.4 ms instead of 0.04 ms, anywhere else 0.02 ms as before (up to 7 ms in the RAM).

## What was changed

1. **Questions that cannot matter are not asked.** If nothing in an island is on its way and nothing fights there, a transistor that stops conducting changes nothing, and one that starts to conduct changes something only if its two ends are going to different levels. Two bytes tell that. Of 791 useless questions per cycle 785 are not asked any more; not one useful question was lost (checked over 36 000 quarters by asking all of them anyway).
2. **Inverters are carried out directly** (234 of 435 changes per cycle are outputs of inverters).
3. **Tables only for small islands** (up to 12 bits, a direct table of at most 4096 answers each, filled in when a question comes up).
4. **Larger islands are worked out anew every time, all nets at once.** The nets are numbered along the chains of transistors; the levels of the two supplies run along all chains together by one addition (the carry) and a few shifts; links beside the chains are stars. About 370 operations for an island of up to 64 nets, 2 000 to 3 000 for the program memory with 257 nets. Fights: elimination that touches only what is not zero, the last 1024 fights are remembered.
5. **The 63 word lines of the program memory travel as one change with a mask** (126 of 435 changes per cycle).
6. **The order inside a moment** (the first of two simultaneous changes wins) no longer comes from the order of the questions: every change gets a rank when it sets out and takes its place in the list of its moment by that rank. So islands can be looked at in any order, or not at all.
7. Hard cases go the old way: fights that end within 1e-7 of the middle, charges that are equal to about 1e-4, islands in which somebody forces a wire from outside. The old walk through the island (`compute`) is still there and is the reference.

`asked()` now counts the looks at islands (without the outputs of inverters), `computed()` the full walks (new questions of small islands, hard cases, forced islands). `max_bits()` is still there and does nothing: there are no growing tables left. `vals()` must be called before the array of `toggles()` is read, as before.

A program with more than 7000 ones in its masks used to write over the memory of the old core (`arr(nt + 7000)`); the new one counts the cells first. `withProgram()` of `chip.js` can make such programs.

## What was checked

`same.js` runs the old and the new core side by side and compares the values of all 4 444 wires, the counters of all toggles, the segments and the sound. All runs ended with "the same" (`proof.txt`):

- a: 60 276 cycles of the game, compared after every quarter of a cycle; g: five netlists; b 2, 3, 4: 100 000, 100 000 and 60 000 cycles with buttons;
- c: random programs 601 to 606, also through the pads; d: 64 large, 64 arbitrary and 64 parts of transistors cut out and mended while running; e: 20 starts with random levels; f: forced wires.

Then the open repository with the new core: 138 random programs (259 460 commands), 827 853 commands of the factory's game and 270 978 of its hidden game with all registers compared at every command, the read-out of the program memory, the divider, 260 sleeps, the parts at the pads: no difference. The binary is reproduced bit for bit from `core.rs` by rustc 1.96.1.

## Tried and thrown away

- Remembering whole questions of the medium islands: 16 / 64 / 256 / 1024 places per island give 19 / 38 / 66 / 85 % hits. Too few hits for the memory they need.
- Remembering the surroundings of a change instead of the whole island: 21 to 42 % hits.
- Remembering questions of the program memory: 256 to 4096 places give 34 to 90 % hits.
- Working out only the surroundings of a change, net by net (first draft, 1.0 to 1.2 times), masks of conducting neighbours with a flood fill (second draft): many badly predicted jumps.
- One mask instead of several pairs for inputs that open several transistors at once: exactly as fast, more code.
- Replaying the clock tree from a recording, state numbers for all islands: not built. The counts showed that the changes of the wires themselves (435 per cycle) and their 1 650 uses are now the larger part of the work.

## Weak points

- Which of two changes in the same moment wins is a rule of the model, in the old core as well as in the new one; the real chip does not know it.
- Breaking a transistor of the program memory costs a few milliseconds.
