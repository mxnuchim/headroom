# Modelling choices, two sentences each

**Splitting by engine, not by row.** Cycles 100 and 101 of one engine are almost the same reading, so a row split lets the model memorise engines and look far better than it is. Holding out whole engines matches the real job, which is judging a machine the model has never seen.

**Five groups rather than one validation set.** With only 100 engines, one set of 20 would give a result that depends on which 20 you drew. Rotating five groups means every engine is judged once by a model that never saw it.

**Checking at random moments.** A planner asks "how long is left?" mid-life, not at every cycle up to failure. Five random moments per engine imitate that and stop long-lived engines from dominating the result.

**Limiting life to 125 cycles.** A healthy engine looks the same at 250 cycles left as at 150, so asking for the exact number teaches the model noise. The limit makes it learn when wear becomes visible, and the dashboard says "125 or more" instead of pretending to know.

**Rolling mean, spread and slope over 30 cycles.** One reading is noisy; the average shows the level, the slope shows how fast it is moving and the spread shows instability. All three use past cycles only, and a test proves it.

**Average life as the first baseline.** It is what you would do with a calendar and no sensors, so it shows what the sensors add. A model that cannot beat it is not worth deploying.

**Linear regression as the second baseline.** It is quick, stable and easy to explain, and it sets the bar for anything more complex. Its weakness is that wear accelerates near the end of life, which a straight-line fit cannot follow.

**Ridge penalty.** The mean, latest value and slope of one sensor overlap heavily, which makes plain regression weights unstable. Ridge shrinks them so they generalise better.

**Gradient boosting.** It handles curved relationships and combinations of sensors without hand-tuning, and it works well on a table of a few thousand to a few hundred thousand rows. It uses the same features as the linear model, so the gain comes from the model and nothing else.

**A small LSTM.** It reads the raw sequence, so it could find patterns the hand-made features miss. It is small and stops early because 100 engines is very little data for a neural network.

**Three seeds for the LSTM.** The same network trained twice gives different answers, so one run could be luck. I report each run and use their average.

**RMSE to choose, the C-MAPSS score to report.** The score grows exponentially, so one badly judged engine can outweigh ninety good ones and make the choice of model random. RMSE is steadier, and the score still shows the cost of being late.

**Conformal ranges.** They use the errors actually made on unseen engines, so they do not assume a bell curve. They assume future engines resemble these ones, which would have to be rechecked on real equipment.

**Acting on the low end of the range.** An estimate is late about half the time by design, and late is the expensive side. Booking on the low end spends a little life to buy a large drop in failures.

**Scaling by operating condition on FD002.** A sensor moves more when the duty changes than when the engine wears, so unscaled readings mostly show the duty. Scaling within each condition leaves the wear signal behind.

**Swapping in healthy readings to explain an estimate.** For each sensor, I replace its readings with healthy ones and see how far the estimate moves. It shows what the model relied on, not what caused the fault.
