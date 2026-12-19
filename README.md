# Engineering

Sahasra Rayarao's electrical engineering notebook: https://www.sahasrarayarao.com/engineering/

## Mark an idea as done
Open the [progress sheet](https://docs.google.com/spreadsheets/d/1e1aH-qq_ESuJkd9uaeWCQbaR0iv05I4WpANnTMfriVQ/edit), tick **Done**, and fill in what you measured and learned. The site reads the sheet live, so the idea moves from Ideas to Projects the next time the page loads. Anyone can see the sheet. Only people it is shared with can change it.

Don't change the ids in column A: the site uses them to match rows to pages.

## Change the words
- `src/ideas.txt`: the ideas
- `src/concepts.txt`: the concept pages and their sliders
- `src/world.txt`: things other people built, by interest and difficulty. They show up on "Built around the world" and on the matching idea and component pages. Credit the builder and link their page
- `src/notes.txt`: the technical terms, shown as hover notes and in the dictionary

Then run `python build.py` and commit. To add an idea, put it at the end of `src/ideas.txt` and add a row with the same id at the end of the sheet. The site sorts ideas by level, and the order in the file must match the rows in the sheet.

`learn/` and `projects/mystery-part-meter.html` are lab pages written by hand. `projects/template.html` is a blank one to copy.

## Components and wiring pictures

- `src/components.txt` holds one entry for each part. Run `python build.py` after a change.
- GitHub compiles the sample code of every component for the UNO when it changes. See the Actions tab, or `tools/sketches.py`.
- `tools/circuits.py` holds the wiring of every idea. After a change, run `pip install schemdraw` once, then `python tools/draw.py` and `python build.py`.
- `assets/explore.js` holds the "Play with it" models on the component pages.
- `assets/bench.js` makes the pictures touchable. `assets/sims.js` holds the "Try it" simulation of each idea.

Credits: part drawings from [wokwi-elements](https://github.com/wokwi/wokwi-elements) (MIT, see `tools/LICENSE-wokwi-elements.txt`). Schematics drawn with [schemdraw](https://github.com/cdelker/schemdraw) (MIT).
