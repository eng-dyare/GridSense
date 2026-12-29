# GridSense

**When is a slow CPU benchmark worth investigating?** A run that looks ordinary across a cluster can be unusually slow for its own hardware. GridSense tests how much the choice of comparison group changes the alerts.

[Read the study](GridSense-Report.pdf) · [See the results for all six methods](results/summary.csv) · [Get the source data](https://doi.org/10.5281/zenodo.3686952)

## What changed when the machine had a history?

The experiment uses 22,270 recorded benchmark times from 505 CloudLab machines. Each machine appears in both workloads. The test adds a known delay to a copy of each held-out measurement, then checks which copies trigger an alert.

At **+2% on EP**, a rule using the machine's last five times flagged **10,397 of 11,135** copies. A threshold per hardware family flagged **9,852**. That gain of 545 flags appeared across all five test folds, although the history rule also flagged seven more unchanged runs. On CG the history rule flagged 35 fewer delayed copies. I would keep the family threshold as the first comparison for a new workload.

| Detector | EP unchanged | EP +2% | EP +10% | CG unchanged | CG +2% | CG +10% |
|:--|--:|--:|--:|--:|--:|--:|
| Shared rule | 0.99% | 44.48% | 47.20% | 0.79% | 46.36% | 47.64% |
| Group rules | 1.03% | 88.48% | 99.97% | 0.85% | 74.62% | 87.97% |
| Shared forest | 0.98% | 54.74% | 78.60% | 1.01% | 27.55% | 43.49% |
| Group forests | 1.03% | 88.48% | 99.97% | 0.85% | 74.59% | 87.97% |
| Scaled rule | 0.91% | 95.68% | 99.97% | 0.99% | 1.51% | 51.59% |
| History rule | 1.10% | 93.37% | 99.97% | 0.97% | 74.31% | 87.98% |

Each cell gives the percentage of runs flagged. The delays are synthetic. The original records have no confirmed fault labels, so the unchanged column measures alert volume. These results cannot establish real incident detection accuracy or false alarm rates.

## Reproduce the study

Use Python 3.11 in a virtual environment. On Windows, substitute `py -3.11` in the first command and `.venv\Scripts\Activate.ps1` in the second.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python prepare.py
python experiment.py
python verify.py
python explore.py
```

Open `Explore.html` locally. Choose **CG / c220g1 / 10%**. The family rule flags 329 of 1,665 copies, even though its overall CG rate is nearly 88%. Switch to c220g5 and the same approach flags every copy.

- `prepare.py` reads a local `cpu.tar.gz` or downloads the 15 MB Zenodo file. It checks the archive digest, then writes `runs.csv`. Skip this step if using the offline bundle with the prepared file.
- `day1.py` is an optional introduction. Try changing the two-second threshold for EP.
- `experiment.py` regenerates the summary, detailed scores and per-run flags. `verify.py` checks the history window, machine assignments and all 2,016 detailed rows against individual predictions.
- `results/scores.csv` includes hardware and fold subtotals. Filter to one level before adding counts. `pct` uses every run. `new_pct` only counts newly flagged copies among runs that were quiet before the delay.
- `explore.py` builds a standalone viewer from the latest scores. It needs no server.

## Experimental design

The source is NAS Parallel Benchmarks v3.3.1, EP class W and CG class A, with one thread, socket 0 and `dvfs=no`. Each workload contains 11,135 measurements from c220g1, c220g5 and xl170 machines.

1. Shuffle machine IDs within hardware families (seed 42). Rotate five folds so each machine is tested once per workload. Fit on three folds, calibrate on one and evaluate on one. The comparison is across machines, with no calendar-time split.
2. Compare a single runtime threshold and a single Isolation Forest with their per-family equivalents. Each forest uses 150 trees and seed 42 plus the test fold. Scores at or below the training median runtime are set to zero to focus on slow runs.
3. The scaled rule divides each time by the family training median before applying a common cutoff. The history rule uses a separate cutoff per family and divides by the median of that machine's preceding five original measurements. Until five exist it uses the family training median. This method has access to prior observations of the test machine.
4. Flag scores strictly above the higher empirical 99th percentile on calibration machines. Inject 0.5%, 1%, 2%, 5%, 10% and 20% delays independently into test copies. Each copy uses unchanged history. A persistent slowdown could move the baseline itself.
5. Pool by run. Machines with more observations contribute more. Workload and hardware effects may also reflect site or software differences. The extra rules were explored on this dataset. A fresh evaluation with operator-labelled incidents would be needed before deployment.

## Sources and credits

- Dmitry Duplyakin, [Benchmarking data collected on CloudLab, v6](https://doi.org/10.5281/zenodo.3686952) (2020). [CloudLab hardware guide](https://docs.cloudlab.us/hardware.html).
- Kacper Kozik, [Anomaly Detection in Grid Compute Nodes](https://zenodo.org/records/13902526) (2024), the CERN openlab project that inspired the question.

Independent portfolio study by Dyare Nihad Omer. AI assistance was used for implementation, analysis, testing and writing. This study uses CloudLab data and has no affiliation with CERN.
