---
name: figures
description: >-
  This user's rules for every figure: matplotlib plots, paper figures, TikZ diagrams, and
  experiment results (which they want shown as plots by default, not tables). Use it whenever
  you create, edit, restyle, regenerate, resize or send any plot, chart, figure or diagram for
  this user, even for a quick "plot this" or "make the legend one row", and before choosing any
  colours. Use it instead of the bundled dataviz skill: this user rejected dataviz's palette,
  validator and design rules.
---

# Figures

These rules come from the user's corrections across many projects. They judge figures
strictly, and nearly every rule below is something they had to ask for more than once. Treat
them as defaults: when the user asks for something different, their request wins. Don't load
or follow the dataviz skill alongside this one.

Paths to the bundled scripts are relative to this skill's base directory (shown when the
skill loads).

## Setting up a project

When a project gets its first figure:
1. Find the paper's document class and its text and column widths (see "Size" below).
2. Search for the project's own colour scheme (see "Colour"). Each project gets a new one.
3. Create shared style files that every figure loads: a matplotlib `.mplstyle` and palette
   module, and for TikZ a `style.tex`. Keep every copy of them identical.
4. Point every script's output at `~/work/<project>/`, not at the repo.

## How to work

### Ask before deciding
- For a paper figure, or anything the user will present, ask for its layout before drawing.
  Use AskUserQuestion with one question per figure and 2–3 ASCII mockup previews that say what
  each panel holds and where. The user usually has a picture in mind and often answers in free
  text; follow that answer literally. If they ask to try two layouts, draft and show both.
- Ask about content choices you would otherwise guess: which data or subset, how a metric is
  defined, which way it points (ask whenever a requested metric clashes with "lower is better"),
  what the figure should claim. Offer concrete options backed by the actual numbers. How the
  plot is coded is your call; state it in the plan instead of asking.
- Read requests literally, and don't ask about anything the wording already settles.

### Editing
- Change only what was asked. If an instruction seems to need another change (drawing one mark
  "behind" another does not mean making it thicker), say so and ask.
- Carry the requested change to every sibling figure (the other figures from the same script
  or set) in the same turn, or name the ones where it doesn't obviously fit, so the user never
  has to ask twice. Together with the previous rule: the same change everywhere it fits, and
  nothing else.
- "Regenerate" or "update the plots" means re-render from the existing data. Don't rerun
  experiments or regenerate datasets unless the code that produces them changed or the user
  asks.
- Keep paper figures on the latest data and code. When the results or the plotting code are
  newer than the figures, refresh the figures and every number quoted in the text together,
  without asking (it is read-only analysis), and report what changed.
- When a figure changes, update every caption and sentence that describes it in the same turn.

### Show, don't describe
- Present experiment results as plots by default, not tables, unless the user asks for a table.
- Show every figure you make or change in the chat by reading it with the Read tool, so the
  user sees it without opening files. Render a PNG preview into a scratch folder (not the
  output folder), e.g. `pdftoppm -png -r 150 -singlefile fig.pdf <scratch>/fig`, and read that
  PNG (or read the PDF itself).

## Colour

Each project gets its own colour scheme, searched from scratch. Don't reuse another project's
palette or a library default.

1. Shortlist candidates in which every colour stays distinguishable in greyscale (clearly
   different lightness, because papers get printed and photocopied) and which are colour-blind
   friendly. Check each candidate with the bundled script, passing only the colours that appear
   together:
   ```bash
   python3 scripts/palette_check.py '#1D1F6B' '#8E2C5A' '#D0702B' '#5CC9B8' '#E6D56A' \
       --names ours reaction worse factory baseline --sheet <scratch>/palette.png
   ```
   It prints each colour's lightness and its contrast on white, then the closest pair under
   normal vision, in greyscale, and under simulated protanopia, deuteranopia and tritanopia, and
   it fails any pair closer than the thresholds (CIEDE2000 15 for normal vision, 8 for each
   simulation, 10 in L* for greyscale). The numbers need only the standard library; the swatch
   sheet needs matplotlib, so run `--sheet` with a project venv's python and read the sheet.
2. Render a handful of passing candidates (3–6) on the project's real figures, show them, and
   let the user pick.
3. Put the chosen colours in the project's shared style files and use them for every figure in
   that project.

Within a project:
- Each hue keeps one meaning in every figure and diagram. The baseline gets its own colour, not
  grey. Red means worse.
- Colours shouldn't look washed out: translucent fills around 60% opacity rather than 30%.
- Grey is fine in moderation for a few neutral elements, but not as the default. For new fills
  and boxes, prefer a light tint of a colour.
- A colour used for text needs 4.5:1 contrast on white; otherwise use a darker shade of it.
  `palette_check.py` flags colours that are too light for text.

## Text
- All text is black, in a single shade: labels, ticks, legends, notes. Never grey or muted
  text. The one exception: numbers that annotate a particular series (its values, its summary)
  may take that series' colour.
- Use the paper's default font in paper figures.
- Sizes:
  - Plots read on screen (analysis, reports): large, about 17 pt titles, 13 pt panel titles,
    12 pt axis labels and 11 pt ticks.
  - Paper figures: sized for printing at their final width, about 7.5 pt labels and 6.5 pt
    ticks and legends, and nothing below 5.5 pt unless the user asks for smaller to make
    something fit.
- No captions or explanatory sentences inside a figure, only labels; the caption belongs in
  LaTeX. No footnotes that only qualify an edge case, since they confuse readers. Schematic
  figures shouldn't carry exact numbers or conditions.

## Axes, ticks and legends
- Put legends on one row whenever they fit. Measure the legend's width rather than capping the
  number of columns, and use compact handles for marker-only entries. A set of figures that
  shows the same series shares one legend. List baselines before the user's own methods.
- Linear axes: put ticks where the data is, at intervals that label the region the reader
  cares about (every 20%, say), never sparse ticks like 0/100/200/300 around a sliver of data.
- Log axes: ticks at powers of ten. Use 1-2-5 steps instead when the data, or a heavily
  concentrated part of it, lies within a single order of magnitude.
- Choose units that make tick labels clean: normalise rather than print `5e-05`.
- Long categorical tick labels: a smaller size and a slight tilt (about 25°) to save height.
  Put the meaning of a structured label (a tuple, say) in the axis label.
- Ranges:
  - No wasted whitespace: end an axis just above the data, or give panels that get compared one
    fixed shared range.
  - Don't let a few far-off values stretch an axis. Clip them at the edge and write each value
    there, on a background so that nothing strikes through it.
  - Prefer a linear axis when log "makes everything look the same"; use log when values span
    orders of magnitude.

## Marks
- Marks never overlap. Give each series a fixed slot within each group, in legend order, and
  widen the figure rather than let marks collide. `scripts/overlaps.py` finds collisions (see
  the checklist below).
- When markers have a border, make it a darker shade of the marker's own colour, or black;
  never white.
- Box plots: the median marker fits inside the box, whiskers get caps, and fliers stay small.
  Separate groups with thin dotted lines rather than alternating background shading.
- Comparisons with a baseline must say which way is better. A change against the baseline is
  (ours − baseline) / baseline, so −40% means 40% faster; "% of baseline" is a different
  quantity, so don't mix the two. Write improvement factors as without ÷ with, so they read
  ≥ 1×.
- A geometric-mean summary across many cases is welcome, past a separator at the end. Give it
  room and a readable font; the user calls it an important metric.
- Subgroup distributions: normalise to the whole population, not each group to itself, so small
  groups don't look as big as dominant ones. Use a log axis when groups differ by orders of
  magnitude, and add a per-bin rate plot when the conditional rate is the point.
- When panels are grouped in boxes, give the box a visible border (about 1.6 pt, not a
  hairline) and keep titles clear of the panels.
- A figure that doesn't teach anything should go: suggest removing it rather than polishing it.

## Size: design at the final size, then measure
- Draw a paper figure at its final width with fonts sized for printing at 100%, and include it
  at its natural size. Scaling it in LaTeX (`width=\linewidth` on a figure drawn wider) shrinks
  every label with it. Take the width from the document: `article` with 0.85 in margins has a
  6.8 in text width; for any other class, print `\the\textwidth` and `\the\columnwidth` in a
  test compile.
- Measure instead of estimating. Check the PDF's width with `pdfinfo`, typeset the figure at
  natural size on a test page with the paper's class, check for overfull boxes, and measure the
  float's height before quoting any size.
- Use the space. Squeeze padding and gaps, fill `\linewidth`, and shorten labels rather than
  exceed the width. One row of subfigures should take at most 50–60% of a page, and a float
  with its caption must fit under `\topfraction` (about 0.7 of the text height), or LaTeX
  pushes it to a page of its own or to the end.
- Side-by-side panels: the same height, each at its exact share of the width minus the gap,
  with identical margins so axes and x labels line up. Scale a row of subfigures to one height
  automatically (with a macro) instead of hand-tuning each part's width.

## Files and delivery
- Write figures, data and logs under `~/work/<project>/` (a separate large drive), not in the
  repo, and never commit generated figures, data or LaTeX snippets.
- Overwrite outputs in place: no `_v2` copies, backups or side folders, and delete a figure's
  old file when it is renamed or replaced.
- Store plots as PDF only and leave no PNGs in output folders; chat previews live in scratch.
- matplotlib: every script loads the project's shared `.mplstyle` and palette module instead of
  setting rcParams inline. Don't convert plots to PGF or TikZ unless asked.
- TikZ: each figure is a bare `tikzpicture` in `figures/<name>.tex`, included with
  `\input{figures/<name>}` inside the figure environment, with no `\documentclass` or
  standalone wrapper. The shared `style.tex` holds only colours, TikZ styles, macros and the
  TikZ libraries they need: no packages and no fonts. Keep no compiled PDFs of TikZ figures in
  `figures/`.
- LaTeX: `\includegraphics{figures/<name>.pdf}` with the folder in the path, and
  `\begin{figure}` without placement options such as `[t]`. Paste figure blocks into the chat
  as code rather than writing them to `.tex` files.
- Sending files: use the exact filenames the paper uses, with no version suffixes. The user
  copies files into Overleaf by hand, so send a single file only when nothing else changed since
  the last send, and say when it depends on something sent earlier (new macros in `style.tex`,
  say). Otherwise send everything again, in the same layout as last time.
- When running experiments that feed figures, record every metric a figure might plausibly use.
  Storing a column is cheap; a rerun is not.
- This machine has pdfLaTeX and latexmk, but no XeLaTeX or LuaLaTeX.

## Check before showing
Before showing or sending a figure:
1. Read the rendered figure and look at it the way a reader will.
2. Run the overlap check on the matplotlib figure and fix whatever it reports:
   ```python
   import sys; sys.path.insert(0, "<this skill's base directory>/scripts")
   from overlaps import find_overlaps
   print("\n".join(find_overlaps(fig)) or "no overlaps")
   ```
   It reports colliding text (using rotated outlines, so tilted tick labels that don't touch
   pass), text that sticks out of the figure, and touching markers of different series.
3. Check that `pdfinfo` reports the intended width.
4. Go through the rules above, especially black text, one-row legends, ticks, ranges and marker
   borders.
5. Check that captions, axis labels, legend wording and the numbers in the text match the figure
   and use the paper's terms.
6. Check that the same change landed on every sibling figure.
