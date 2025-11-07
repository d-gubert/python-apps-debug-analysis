# Grafana Request Log Analyzer

`analysis.py` parses Grafana-exported application logs and reports latency percentiles over time. It extracts the `took <N>ms` durations from each log line, aggregates them into user-defined time bins, and produces tabular and graphical summaries to help you spot performance regressions quickly.

<img width="2100" height="1120" alt="report" src="https://github.com/user-attachments/assets/9f4a3144-2a26-4eb6-9442-166466bf828e" />

## Project Layout
- `analysis.py` – command-line tool for parsing logs and computing latency percentiles
- `Logs-*.txt` – example raw log export (large; truncated in repo)

## Requirements
- Python 3.8 or newer
- Optional: `matplotlib` (only needed when using `--plot`)

Install the optional dependency with:

```bash
python3 -m pip install matplotlib
```

Or for Debian based installs:

```bash
sudo apt install python3-matplotlib
```

## Usage
Run the analyzer by pointing it at a Grafana log export that includes lines such as:

```
1762315568200  2025-11-05T04:06:08.200Z ... Request uip80m2pna for method api:incoming:post took 1965ms
```

Basic invocation:

```bash
python analysis.py Logs-2025-11-06\ 08_43_00.txt
```

Or:

```bash
./analysis.py Logs-2025-11-06\ 08_43_00.txt
```

Common flags:
- `--bin` – size of the aggregation window. Accepts values like `30s`, `2m`, `5m`, `1h` (default: `2m`).
- `--pcts` – comma-separated percentiles to calculate (default: `50,90,95,99`).
- `--csv` – path to write the per-bin percentile table as CSV.
- `--plot` – path to write a PNG chart of the requested percentiles over time (requires `matplotlib`).

### Example workflow

```bash
python analysis.py \
  "Logs-2025-11-06 08_43_00.txt" \
  --bin 5m \
  --pcts 50,90,95,99 \
  --out-csv report.csv \
  --plot report.png
```

This command prints overall statistics, previews the first ten aggregated rows, saves a full CSV to `report.csv`, and emits a latency percentile chart to `report.png`.

## Output Details
- Console: total requests parsed, wall-clock span, overall percentiles, and a preview of the first ten time bins.
- CSV (`--csv`): timestamped rows that include the request count and percentile columns (`P50_ms`, `P90_ms`, etc.).
- Plot (`--plot`): time-series line chart with latency percentiles plotted against the start of each bin.

## Tips
- Ensure the log file uses UTC timestamps ending with `Z`; other formats will be ignored.
- Invalid lines are skipped silently, so verify the `Total requests` count matches expectations.
- Choose smaller bins (`--bin 30s`) to highlight short spikes, or larger bins to smooth noise.

## Troubleshooting
- **No data parsed** – verify that the log lines include `took <duration>ms` and ISO8601 timestamps.
- **Matplotlib import error** – install it via `python -m pip install matplotlib` or omit `--plot`.

The included sample `report.csv` and `report.png` were generated from the provided Grafana export using the steps above.
