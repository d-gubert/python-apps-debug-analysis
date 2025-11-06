#!/usr/bin/env python3
import argparse, re, math
from datetime import datetime

DUR_RE = re.compile(r"took\s+(\d+)ms")

def parse_durations(path):
    durs = []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            m = DUR_RE.search(line)
            if m:
                durs.append(int(m.group(1)))
    return durs

def percentile(values, p):
    """Nearest-rank percentile (p in [0,100])"""
    if not values:
        return None
    if p <= 0: return min(values)
    if p >= 100: return max(values)
    values_sorted = sorted(values)
    k = math.ceil(p/100.0 * len(values_sorted))
    return values_sorted[k-1]

def main():
    ap = argparse.ArgumentParser(description="Analyze Grafana-exported request logs")
    ap.add_argument("file", help="Path to log file")
    ap.add_argument("--pcts", default="50,90,95,99",
                    help="Comma-separated percentiles (e.g., 50,90,95,99)")
    ap.add_argument("--plot", help="Optional path to save a PNG chart (e.g., out.png)")
    args = ap.parse_args()

    durs = parse_durations(args.file)
    total = len(durs)
    print(f"Total requests: {total}")
    if total == 0:
        return

    pcts = [float(x) for x in args.pcts.split(",") if x.strip()]
    for p in pcts:
        print(f"P{int(p)}: {percentile(durs, p)} ms")

    if args.plot:
        try:
            import matplotlib.pyplot as plt
            # Simple scatter over index (not time-aware, but quick)
            plt.figure()
            plt.plot(range(len(durs)), durs, marker='.', linestyle='none')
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

