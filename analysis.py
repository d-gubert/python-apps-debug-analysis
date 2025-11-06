#!/usr/bin/env python3
import argparse, re, math
from datetime import datetime

# Regex to extract both duration and timestamp
DUR_RE = re.compile(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+)Z.*took\s+(\d+)ms")

def parse_durations_and_times(path):
    durations = []
    timestamps = []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            m = DUR_RE.search(line)
            if m:
                ts = datetime.fromisoformat(m.group(1))
                ms = int(m.group(2))
                timestamps.append(ts)
                durations.append(ms)
    return durations, timestamps

def percentile(values, p):
    """Nearest-rank percentile (p in [0,100])"""
    if not values:
        return None
    if p <= 0: return min(values)
    if p >= 100: return max(values)
    k = math.ceil(p/100.0 * len(values))
    return values[k-1]

def main():
    ap = argparse.ArgumentParser(description="Analyze Grafana-exported request logs")
    ap.add_argument("file", help="Path to log file")
    ap.add_argument("--pcts", default="50,90,95,99",
                    help="Comma-separated percentiles (e.g., 50,90,95,99)")
    ap.add_argument("--plot", help="Optional path to save a PNG chart (e.g., out.png)")
    args = ap.parse_args()

    durations, timestamps = parse_durations_and_times(args.file)
    total = len(durations)
    print(f"Total requests: {total}")
    if total == 0:
        return

    # --- NEW: compute rate of requests (req/s)
    if len(timestamps) > 1:
        start = min(timestamps)
        end = max(timestamps)
        elapsed_s = (end - start).total_seconds()
        rate = total / elapsed_s if elapsed_s > 0 else 0
        print(f"Time span: {start} → {end} ({elapsed_s:.1f}s)")
        print(f"Overall rate: {rate:.3f} req/s")
    else:
        print("Insufficient timestamps to compute rate")

    # --- Percentiles
    sorted_durations = sorted(durations)
    pcts = [float(x) for x in args.pcts.split(",") if x.strip()]
    for p in pcts:
        print(f"P{int(p)}: {percentile(sorted_durations, p)} ms")

    # --- Optional plot
    if args.plot:
        try:
            import matplotlib.pyplot as plt
            plt.figure()
            plt.plot(range(len(durations)), durations, marker='.', linestyle='none')
            plt.xlabel("Request index (in file order)")
            plt.ylabel("Execution time (ms)")
            plt.title("Request execution times")
            plt.tight_layout()
            plt.savefig(args.plot, dpi=150)
            print(f"Chart saved to {args.plot}")
        except Exception as e:
            print(f"Could not create chart: {e}")

if __name__ == "__main__":
    main()

