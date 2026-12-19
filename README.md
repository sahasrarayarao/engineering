# Engineering

Sahasra Rayarao's electrical engineering notebook: https://www.sahasrarayarao.com/engineering/

## Mark an idea as done
Open the [progress sheet](https://docs.google.com/spreadsheets/d/1e1aH-qq_ESuJkd9uaeWCQbaR0iv05I4WpANnTMfriVQ/edit), tick **Done**, and fill in what you measured and learned. The site reads the sheet live, so the idea moves from Ideas to Projects the next time the page loads. Anyone can see the sheet. Only people it is shared with can change it.

Don't change the ids in column A: the site uses them to match rows to pages.

## Change the words
- `src/ideas.txt`: the ideas, simplest first
- `src/concepts.txt`: the concept pages and their sliders
- `src/notes.txt`: the technical terms, shown as hover notes and in the dictionary

Then run `python build.py` and commit. To add an idea, also add a row to the sheet with the same id, in the same position.

`learn/` and `projects/mystery-part-meter.html` are lab pages written by hand. `projects/template.html` is a blank one to copy.

## Components and wiring pictures

- `src/components.txt` holds one entry for each part. Run `python build.py` after a change.
- `tools/circuits.py` holds the wiring of every idea. After a change, run `pip install schemdraw` once, then `python tools/draw.py` and `python build.py`.
- `assets/explore.js` holds the "Play with it" models on the component pages.
- `assets/bench.js` makes the pictures touchable. `assets/sims.js` holds the "Try it" simulation of each idea.

Credits: part drawings from [wokwi-elements](https://github.com/wokwi/wokwi-elements) (MIT, see `tools/LICENSE-wokwi-elements.txt`). Schematics drawn with [schemdraw](https://github.com/cdelker/schemdraw) (MIT).
