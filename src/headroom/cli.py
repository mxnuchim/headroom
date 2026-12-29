"""Command line: headroom <step>. Run the steps in the order listed by --help."""

import argparse
import json


def main(argv=None) -> None:
    p = argparse.ArgumentParser(prog="headroom", description=__doc__)
    sub = p.add_subparsers(dest="step", required=True)
    sub.add_parser("baselines", help="1. average life and linear regression, FD001 validation")
    t = sub.add_parser("tune", help="2. choose settings for one model on FD001 validation units")
    t.add_argument("family", choices=["mean_life", "ridge", "boosting", "lstm"])
    r = sub.add_parser("fit", help="3. held-out predictions for one chosen model")
    r.add_argument("family", choices=["mean_life", "ridge", "boosting", "lstm"])
    r.add_argument("subset", choices=["FD001", "FD002"])
    r.add_argument("--conditions", type=int, default=1)
    r.add_argument("--without-age", action="store_true")
    sub.add_parser("validate", help="4. compare all models on validation units")
    sub.add_parser("cost", help="5. maintenance cost simulation")
    f = sub.add_parser("final-test", help="6. score the frozen models on NASA's test units, once")
    f.add_argument("--override", metavar="REASON", help="run again; the reason is recorded")
    sub.add_parser("report", help="7. write tables, error analysis and charts to results/")
    sub.add_parser("export", help="8. save the chosen model and demo fleet for the service")
    sub.add_parser("briefing", help="   redo only the facts the interface shows (part of export)")
    c = sub.add_parser("compressor", help="9. early warning on the real MetroPT-3 compressor")
    c.add_argument("--csv", default="data/raw/MetroPT3(AirCompressor).csv")
    a = p.parse_args(argv)

    if a.step == "report":
        from headroom.analysis import write_report

        return write_report()
    if a.step == "export":
        from headroom.serving import export

        return export()
    if a.step == "briefing":
        from headroom.serving import write_briefing

        return write_briefing()
    if a.step == "compressor":
        from headroom.compressor import run

        return print(json.dumps(run(a.csv), indent=2))

    from headroom import experiments as ex

    if a.step == "tune":
        ex.tune(a.family)
    elif a.step == "fit":
        params = dict(ex.tuned(a.family)["best"])
        if a.conditions > 1:
            params["conditions"] = a.conditions
        if a.without_age:
            params["use_age"] = False
        ex.cached(a.subset, a.family, params)
        print(a.family, a.subset, round(ex.validation_row(a.subset, a.family, params)["rmse"], 3))
    else:
        steps = {"baselines": ex.write_baselines, "validate": ex.write_validation,
                 "cost": ex.write_policy, "final-test": None}  # fmt: skip
        out = ex.final_test(a.override) if a.step == "final-test" else steps[a.step]()
        print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
