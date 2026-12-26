SHELVED FORECAST RESEARCH
=========================
The 30-year synthetic roster/cap forecast and experimental retention and
replacement mechanisms are shelved. The schedule backtest demonstrated exact
slot math for 5,673 unchanged holdout contracts ($0 pricing error), but the
schedule-linked experiment still lost to last-observed on 2032-2036. Usage
MAE was 3.65 pp vs 2.73 pp and club-room MAE $28.64M vs $25.68M. Compound
usage error was 7.75 pp vs 5.52 pp. This period had already been inspected and
no independent compatible latest-build holdout was available.

Historical source is retained here without changing the simulation algorithms:
research_forecast.py is the prior experimental entry point; research_config.json
its original configuration; backtest.py and schedule_forecast.py its historical
backtests; research_tests.py the forecast-specific tests. Shared calculator
and replay tests remain in the parent test_model.py. The synthetic routines
remain dormant in parent model.py to preserve shared source and avoid a rewrite.
The forecast is absent from the maintained CLI and configuration.

Existing evidence stays in Model Outputs/Local/backtest, schedule_backtest and
comparison, including score_medians.csv, survival_summary.csv and the
historical sweeps. No generated outputs were duplicated or deleted.

Only reopen this investigation with a fresh independent same-build comparison
against last-observed and training-average benchmarks. Historical reproduction
is possible from the parent folder using Python 3.10+ and the same archived
inputs. The historical invocations are:

    python -B "Shelved Forecast Research/research_forecast.py" schedule-backtest --output research-rerun
    python -B "Shelved Forecast Research/research_tests.py"

Neither historical workflow was rerun during shelving. Fixed-roster comparison
remains the maintained way to investigate price sensitivity.
