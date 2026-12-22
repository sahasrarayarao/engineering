---
name: check-board
description: Read a photo of Sahasra's fan breadboard and turn the wrong steps red on the live page. Use when someone sends a photo of the build, or says "check my board" or "is this wiring right".
---

# Check a board photo

1. Look at the photo closely. Crop and enlarge it around the chip, both edges and the UNO pins. Count columns from the printed numbers on both sides of each wire. Report what is there, not what should be there.
2. Write one line. Start with the time now, then one part for each thing seen, split by `|`:

   `2026-12-22 18:05 | red j27 ^+ | red + a34 | blue a27 pin5 | black a32 motor | chip 27 | cap 5V | unseen uno`

   - A wire is its color and its two ends. Ends: a hole (`a27`), `+` or `-` (lines nearest the UNO), `^+` or `^-` (far lines), `pin5`, `GND`, `motor`, `loose`, `hidden`.
   - Add `?` to an end you are not sure of (`a28?`). It shows yellow, not red. Never guess without it.
   - `unseen` lists parts not in the photo: `near`, `far`, `uno`, `motor`. Without it, a wire you leave out counts as missing.
   - `wrongchip SN74HC595N` in place of `chip` when the chip doesn't say L293D. If you can't read the chip in the photo, say so and ask: the kit has a lookalike.
   - `chip` is the lowest column its legs are in. `cap` is the setting nearest the UNO: `5V`, `OFF` or `3.3V`. Leave out what you can't see.
   - If the photo can't be read, write `2026-12-22 18:05 | unclear`.
3. Test it: `node .claude/skills/check-board/try.js "the line"` prints the steps that will turn red.
4. Put the line in the Google Sheet "Sahasra Engineering Progress", tab Settings, cell B4 (A4 says `Board check`). Change nothing else.
5. Tell the user each mistake in plain words: where the wire is, where it goes, and to switch the power off first.

The right wiring is `board` in `src/guides/motor.json`. The chip works either way round. The page needs `#live` at the end of its address once in each browser.
