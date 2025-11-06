#!/usr/bin/env python3
import argparse, re, math, csv
from collections import defaultdict
from datetime import datetime, timezone

# Example line:
# 2025-11-05T04:06:08.103Z ... took 1965ms
LINE_RE = re.compile(r"(?P<ts>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+Z).*?took\s+(?P<ms>\d+)ms")

def parse(path):
    durs, tss = [], []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            m = LINE_RE.search(line)
            if not m: 
                continue
            ts = datetime.fromisoformat(m.group("ts").replace("Z", "+00:00"))
            ms = int(m.group("ms"))
            durs.append(ms)
            tss.append(ts)
    return durs, tss

def percentile(values, p):
    if not values: return None
    if p <= 0: return min(values)
    if p >= 100: return max(values)
    v = sorted(values)
    k = math.ceil(p/100.0 * len(v))
    return v[k-1]

def floor_to_bin(ts, bin_seconds):
    # return UTC-aware datetime at bin start
    epoch = int(ts.timestamp())
    floored = epoch - (epoch % bin_seconds)
    return datetime.fromtimestamp(floored, tz=timezone.utc)

def build_bins(durations, timestamps, bin_seconds, pcts):
    bins = defaultdict(list)
    for ms, ts in zip(durations, timestamps):
        bins[floor_to_bin(ts, bin_seconds)].append(ms)
    # build sorted rows
    rows = []
    for bstart in sorted(bins.keys()):
        vals = bins[bstart]
        row = {"window_start": bstart.isoformat(), "count": len(vals)}
        for p in pcts:
            row[f"P{int(p)}_ms"] = percentile(vals, p)
        rows.append(row)
    return rows

def main():
    ap = argparse.ArgumentParser(description="Analyze Grafana-exported request logs")
    ap.add_argument("file", help="Path to log file")
    ap.add_argument("--pcts", default="50,90,95,99",
                    help="Comma-separated percentiles to compute, e.g. 50,90,95,99")
    ap.add_argument("--bin", default="2m",
                    help="Time bin size, e.g. 30s, 2m, 5m (default 2m)")
    ap.add_argument("--csv", help="Path to write percentiles timeseries CSV")
    ap.add_argument("--plot", help="Optional PNG path to plot percentile time series")
    args = ap.parse_args()

    # parse bin size
    bin_arg = args.bin.strip().lower()
    if bin_arg.endswith("ms"):
        bin_seconds = max(1, int(bin_arg[:-2]) / 1000.0)
    elif bin_arg.endswith("s"):
        bin_seconds = max(1, int(bin_arg[:-1]))
    elif bin_arg.endswith("m"):
        bin_seconds = max(1, int(bin_arg[:-1]) * 60)
    elif bin_arg.endswith("h"):
        bin_seconds = max(1, int(bin_arg[:-1]) * 3600)
    else:
        # default assume seconds
        bin_seconds = max(1, int(bin_arg))

    pcts = [float(x) for x in args.pcts.split(",") if x.strip()]

    print(f"Bin size: {bin_seconds}")
    print(f"percentiles: {[int(p) for p in pcts]}")

    durations, timestamps = parse(args.file)
    total = len(durations)
    print(f"Total requests: {total}")
    if total == 0:
        return

    start = min(timestamps)
    end = max(timestamps)
    elapsed_s = (end - start).total_seconds()
    rate = total / elapsed_s if elapsed_s > 0 else 0
    print(f"Time span: {start} → {end} ({elapsed_s:.1f}s)")
    print(f"Overall rate: {rate:.3f} req/s")

    # overall percentiles (for context)
    for p in pcts:
        print(f"Overall P{int(p)}: {percentile(durations, p)} ms")

    # --- NEW: per-bin percentile time series
    rows = build_bins(durations, timestamps, int(bin_seconds), pcts)

    # print a concise preview to console
    headers = ["window_start", "count"] + [f"P{int(p)}_ms" for p in pcts]
    print("\nPer-bin percentiles (first 10 rows):")
    print(",".join(headers))
    for r in rows[:10]:
        print(",".join(str(r[h]) for h in headers))

    # save CSV if requested
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=headers)
            w.writeheader()
            for r in rows:
                w.writerow(r)
        print(f"Wrote CSV: {args.csv}")

    # optional plot
    if args.plot:
        try:
            import matplotlib.pyplot as plt
            import matplotlib.dates as mdates
            import matplotlib.ticker as mticker

            xs = [datetime.fromisoformat(r["window_start"]) for r in rows]

            plt.figure(figsize=(15,8))

            for p in pcts:
                ys = [r[f"P{int(p)}_ms"] for r in rows]
                plt.plot(xs, ys, label=f"P{int(p)}")

            # Format time axis as HH:MM
            plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
            plt.gcf().autofmt_xdate()  # Auto-rotate labels nicely

            plt.gca().yaxis.set_major_locator(mticker.MaxNLocator(nbins=15))  # about 15 ticks
            plt.gca().xaxis.set_major_locator(mdates.HourLocator(interval=1))

            plt.axhline(10000, color='yellow', linewidth=1.2, linestyle='--', alpha=0.7, label="External timeout")
            plt.axhline(30000, color='red', linewidth=1.2, linestyle='--', alpha=0.7, label="Apps-Engine timeout")

            plt.xlabel("Time (bin start)")
            plt.ylabel("Latency (ms)")
            plt.title(f"Per-bin percentiles (bin={args.bin})")
            plt.legend()
            plt.grid(True, which="both", linestyle="--", alpha=0.3)


            plt.savefig(args.plot, dpi=140)
            print(f"Chart saved to {args.plot}")
        except Exception as e:
            print(f"Could not create chart: {e}")

if __name__ == "__main__":
    main()

