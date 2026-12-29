# LEARNINGS.md: Headroom (formerly Predicta)

Append only.

## 2026-12-29 18:50 WAT

- **NASA's readme swaps the FD004 counts.** It says 248 train and 249 test; the files hold 249 and 248. Count units in the files.
- **The NASA link answers 403 to header-only requests** but serves a normal download. Test links with a real request. The server also timed out once; `curl --retry` fixed it.
- **scikit-learn 1.10, NumPy 2.6 and SciPy 1.18 need Python 3.12.** The Mac had 3.11, so uv manages 3.12 for this project.
- **Rounding noise changed predictions.** Rolling totals gave slightly different results for the same 30 readings depending on how much older history came before. For a flat sensor that flipped a tree split, and the service disagreed with validation by 0.3 cycles. Features are now rounded to six decimals, with a test that the same window always gives the same features.
- **Uncapped scores mean little.** 1% of checks produced over 90% of the score in an early check. Choose on capped RMSE.
- **Operating conditions hurt gradient boosting more than linear regression.** Correcting for them matters most for the stronger model. An early check on the linear model alone suggested the effect was small, which was wrong for boosting.
- **A fixed healthy baseline fails on a real compressor.** The MetroPT-3 machine drifted from its February pattern within weeks, so the alarm was on 80% of the time. It "warned" of every failure and was useless. Always report time in alarm and compare with alarms at random times.
- **First test run took 86 s, then 11 s.** The first one loads PyTorch and compiles files; it is not a slow test.

## 2026-12-29 19:05 WAT

- **The LSTM copes better when operating conditions are left uncorrected.** On FD002 validation it scored 16.2 against 18.5 for gradient boosting. After correction, gradient boosting led 14.7 to 15.5. Good preparation of the data mattered more than the kind of model.
- **Acting on the best guess can cost more than a calendar rule.** At a 10x failure cost it came to 12.8 against 7.9, because 17 units failed. The low end of the range came to 5.6. Judge a model by the decision it drives.
- **Use `uv run python` in this project.** Plain `python3` fails because pyenv has no 3.12.
- **Hugging Face Docker Spaces now need a paid plan.** Render still runs Docker free, with a sleep after 15 idle minutes.
- **Headless Chrome follows the Mac's dark mode.** Add `--blink-settings=preferredColorScheme=1` for a light screenshot.

## 2026-12-29 19:16 WAT

- **GitHub puts zoom buttons over the bottom right of Mermaid diagrams.** They hid the last box, so the README uses an SVG instead.

## 2026-12-29 19:30 WAT

- **Renaming the package breaks the saved model.** The model file stores the package name, so run `headroom export` after a rename and compare estimates before and after.

## 2026-12-29 19:53 WAT

- **Vercel ran the project with only a root `app.py`.** It installed from `uv.lock` and deployed in 33 seconds. It asks for a passkey before a first deployment, so the owner must be present.

## 2026-12-29 21:07 WAT

- **A layout class called `plan` broke every "Plan ahead" label.** Status names are reserved as class names; the planner grid is now `whatif`.
- **`max-height` on a bar chart hides real differences.** Bars of 19 and 20 drew the same. Set heights from the data in pixels.
- **Another project's job can slow service start-up past a minute on this Mac.** Browser tests accept `HEADROOM_URL` to use a running service, and `HEADROOM_CHROME` to use an installed browser.
- **zsh does not split a command kept in a variable.** Write the command out or use a function.
- **`uv add --group ui` still reinstalls the project.** Use `uv run --no-sync` afterwards to keep the training packages.
