# EXECUTION.md: Headroom (formerly Predicta)

Append only. Times are WAT.

- **2026-12-29 17:57** Counted units, cycles and constant sensors in the public files without saving them. Agreed scope: FD001 then FD002, offshore compressor framing, real compressor stage, GitHub and live demo.
- **2026-12-29 18:24** Created the project, `DECISIONS.md` (gap review) and a Python 3.12 environment. First NASA download timed out.
- **2026-12-29 18:27** At the owner's request, cleared rebuildable caches (npm, pnpm, uv, Go, Homebrew, old Puppeteer browsers, Docker build cache). Free space went from 1.5 GB to 14 GB. No personal files, app data, Android SDK or Docker volumes were touched.
- **2026-12-29 18:32** Loader, labels, features, unit split, metrics, models, ranges and cost rules written. 34 tests passed on synthetic data; 36 with the NASA files.
- **2026-12-29 18:34** Baselines saved. Tuned boosting and the LSTM on FD001 validation units.
- **2026-12-29 18:41** MetroPT-3 downloaded and the pre-set alarm rule run once, then two follow-up rules.
- **2026-12-29 18:43** API, dashboard, Docker, Compose, CI file and licence written.
- **2026-12-29 18:46** An API test exposed a rounding bug in the rolling features. Fixed, test added, linear and boosting runs repeated.
- **2026-12-29 18:52** Container checked: healthy, 133 MB of memory, valid and invalid requests behave as intended. Dashboard checked at 1440 and 390 px in light mode, and in dark mode.
- **2026-12-29 18:57** Last LSTM run on FD002 finished. Settings frozen (D-028, D-029).
- **2026-12-29 19:01** Ran the locked final test once on FD001 and FD002. A second run was refused, as intended. Tables, error analysis and charts written to `results/`.
- **2026-12-29 19:05** Wrote the README, a light-mode screenshot, the design's repository, test and milestone sections, the Render file and the social image. Breaks in the compressor recording are now shown as breaks in the chart. A new test ties the README's result tables to the result files. 65 tests passed; the rebuilt container was healthy and refused an empty request. Not done: git repository, GitHub run, public demo, LinkedIn post. Each waits for the owner.
- **2026-12-29 19:05** Refitted linear regression, gradient boosting (all five groups) and the LSTM (one group, one seed) on FD001 from scratch. Predictions were identical to the stored ones.
- **2026-12-29 19:13** Owner created the public GitHub repository. Added a README header, badges, flow diagram, test chart and document table, then made the first commit and push.
- **2026-12-29 19:16** Tests and the Docker check passed on GitHub. Set the repository description and topics. Replaced the flow diagram with an image.
- **2026-12-29 19:24** Renamed the GitHub repository to fix a typo and updated its links. Checked Vercel's limits against the service's installed size (387 MB of 500 MB).
- **2026-12-29 19:30** Renamed the product, package, command and container to Headroom. Rebuilt the model file; every fleet estimate and result was identical to before. New dashboard screenshot and sharing image. 65 tests passed and the container was healthy.
- **2026-12-29 19:41** Added the Vercel entry point, settings and two tests. 67 tests passed.
- **2026-12-29 19:53** Deployed to Vercel at https://headroom-flame.vercel.app. Health, estimates, bad requests and page files checked signed out; all 100 fleet estimates match the local service. Added the link to the README and status.
- **2026-12-29 21:07** Rebuilt the interface: introduction page, app with six screens, design tokens, self-hosted typeface. Added status changes, evidence, reading names and downloads to the service without changing existing answers. 33 service and saved-fact tests, 5 logic tests and 18 browser tests passed locally. An accessibility checker (axe) found no violations on seven pages at 390 px light and 1024 px dark. New README images.
- **2026-12-29 21:13** Published the new interface. GitHub tests and Docker check passed. All 18 browser tests also passed against the public site, and all 100 estimates match those from before the redesign. New sharing image set on GitHub.
- **2026-12-29 21:20** Rewrote the LinkedIn draft around Unit 40 and the new planner screen. The draft stays on the owner's Mac and is not posted.
