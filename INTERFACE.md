# INTERFACE.md: Headroom (formerly Predicta)

Append only.

## 2026-12-29 18:50 WAT: first dashboard

- **User and job.** A maintenance planner deciding which units go into the next shutdown. The fleet list is a chart, not a table of numbers, because the question is whether a unit's likely range reaches past a date.
- **Signature element.** One strip per unit: bar = likely range, dot = estimate, thin lines = shutdowns, dashed line = the notice a job needs. A bar left of the dashed line means book now.
- **Layout.** Fleet left, chosen unit right and sticky. Under 1000 px, one column with the chosen unit first. Under 480 px, sensor trends stack.
- **Type.** "Avenir Next", "Segoe UI", system-ui. Body 16 px, title 26, unit heading 24, main number 48, chart labels 12 to 13. Tabular figures in rows and tables.
- **Colour tokens.** Light: page #eef2f1, surface #ffffff, line #d8dfdd, ink #14211f, second ink #55625f, series #257de0, brand #12312f. Dark: page #111615, surface #191f1e, line #323b39, ink #eef3f1, second ink #a3b0ad, series #338ced, brand #0b1f1d.
- **Status.** Book now #dc3c3d triangle, plan ahead #fbb315 diamond, keep running #0aac23 circle. Always shape plus words, never colour alone. Blue is only for data.
- **Spacing and shape.** 8 px steps, 24 px panels, 10 px panel corners, 6 px controls, touch targets 44 px.
- **Charts.** 2 px lines, 5 px dots with a 2 px surface ring, 1 px solid grid, 1.5 px dashed reference lines with their number. Pointer readout on every chart; estimates also available as a table.
- **Motion.** None.
- **Words.** "Cycles left", "likely range", "notice needed", "readings behind this estimate". Never model names, "RUL", "prediction interval" or "confidence". A test enforces this.
- **Report charts.** Blue #257de0 first, orange #f47230 second, near-black for truth, title states the content, white background.
- **Command line.** `predicta <step>`, steps numbered in `--help` in the order to run them.

## 2026-12-29 19:05 WAT: images for sharing

- **README screenshot.** Light mode, 1360 x 940 at double scale, unit 34 selected.
- **Social image.** 1280 x 640, brand #12312f, headline 56 px, the dashboard running off the right edge.

## 2026-12-29 19:16 WAT: README flow diagram

- **File.** `docs/images/flow.svg`, 1000 x 210, page colour background so it reads on light and dark GitHub. Likely range in light blue, "Book now" in brand green.

## 2026-12-29 19:30 WAT: Headroom

- **Name.** "Headroom", capital H, no logo mark. Command line is `headroom <step>`.
- **Tagline.** "Know how long you've got before the next shutdown." The sharing image shortens it to "Know how long you've got."
- **Unchanged.** Colours, type, layout and the wording rules above.

## 2026-12-29 21:07 WAT: product interface (replaces the single dashboard above)

- **Idea.** The headroom chart: every unit as a likely range, shortest first, against a dashed line for the notice a job needs. Used on the introduction, Overview and Planner.
- **Tokens.** All in `static/css/tokens.css`. Petrol #0f2b29 for structure, mint #b8f0d8 only on petrol, blue for estimates.
- **Status colours.** Book red #c8323a, plan amber #cc8400, run blue #2a7fb8 (dark: #e0525c, #c5921d, #3f93d0). Blue replaced green because red and green looked alike to colour-blind readers. Always with a shape and words.
- **Type.** Archivo variable, self-hosted (OFL). Width 112% for headings and large numbers. Body 16 px, smallest text 12 px (phone menu only).
- **Shape.** Corners 6 px on controls, 10 px on panels. Shadows only on hover and overlays. Targets at least 44 px.
- **Motion.** 140 ms feedback, 220 ms changes, 700 ms chart entrance. All off under reduced motion.
- **Layout.** 232 px menu; labelled 96 px rail from 761 to 1100 px; bottom menu on phones, where table rows become cards.
- **Charts.** Mouse, touch and arrow keys all read values. On touch, the first tap names a unit and the second opens it. Units and time frame are stated in each panel's note.
- **Words.** Same rules as before, checked by a test over every page and script.
- **Class names.** `book`, `plan` and `run` are status names only. Do not use them for layout.
