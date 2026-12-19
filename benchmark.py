"""Timing + memory benchmark.

    python3 benchmark.py                 # 5 runs each: serial and 1, 2, 4, 8 workers
    python3 benchmark.py --memory        # one run each, peak memory via psutil
    python3 benchmark.py --runs 5 --input input.csv

Timing run: reads input.csv once, runs every configuration 5 times, checks in
memory that every parallel result equals the serial result, prints the median,
speedup, efficiency, Karp-Flatt serial fraction, and writes results.csv and
speedup.png / efficiency.png (if matplotlib is installed).
"""
import argparse
import statistics
import threading
import time

from common import read_input, results_equal
from parallel import process_parallel
from serial import process_serial

WORKERS = [1, 2, 4, 8]


def timing(d, runs):
    ref = None
    serial_times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        res = process_serial(d)
        serial_times.append(time.perf_counter() - t0)
        ref = ref or res
    ts = statistics.median(serial_times)
    rows = [("serial", 0, ts, 1.0, 1.0, "")]
    print("serial   runs: %s" % " ".join("%.3f" % x for x in serial_times))
    print("serial   median = %.3f s" % ts)
    for p in WORKERS:
        times = []
        for _ in range(runs):
            res, t = process_parallel(d, p)
            assert results_equal(ref, res), "parallel result differs from serial!"
            times.append(t)
        tp = statistics.median(times)
        sp = ts / tp
        eff = sp / p
        kf = ((1 / sp - 1 / p) / (1 - 1 / p)) if p > 1 else ""
        rows.append(("parallel", p, tp, sp, eff, kf))
        print("p=%d runs: %s" % (p, " ".join("%.3f" % x for x in times)))
        print("p=%d median = %.3f s   S = %.2f   E = %.2f   serial fraction (Karp-Flatt) = %s"
              % (p, tp, sp, eff, ("%.3f" % kf) if kf != "" else "-"))
    with open("results.csv", "w") as f:
        f.write("version,workers,median_time_s,speedup,efficiency,serial_fraction\n")
        for r in rows:
            f.write("%s,%s,%.4f,%.3f,%.3f,%s\n" % (r[0], r[1], r[2], r[3], r[4],
                                                    ("%.4f" % r[5]) if r[5] != "" else ""))
    print("saved results.csv")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        ps = [r[1] for r in rows[1:]]
        sps = [r[3] for r in rows[1:]]
        effs = [r[4] for r in rows[1:]]
        plt.figure()
        plt.plot(ps, sps, "o-", label="measured")
        plt.plot(ps, ps, "--", label="ideal (S = p)")
        plt.xlabel("workers p"); plt.ylabel("speedup S(p)"); plt.title("Speedup")
        plt.xticks(ps); plt.legend(); plt.grid(True)
        plt.savefig("speedup.png", dpi=150)
        plt.figure()
        plt.plot(ps, effs, "o-")
        plt.xlabel("workers p"); plt.ylabel("efficiency E(p) = S(p)/p"); plt.title("Efficiency")
        plt.xticks(ps); plt.ylim(0, 1.05); plt.grid(True)
        plt.savefig("efficiency.png", dpi=150)
        print("saved speedup.png and efficiency.png")
    except ImportError:
        print("matplotlib not installed: make the charts in LibreOffice Calc / Excel from results.csv")


def memory(d):
    import psutil
    me = psutil.Process()

    def run_with_sampling(fn):
        peak = {"rss": 0, "pss": 0, "maxproc": 0}
        stop = threading.Event()

        def sample():
            while not stop.is_set():
                procs = [me] + me.children(recursive=True)
                rss = pss = big = 0
                for pr in procs:
                    try:
                        r = pr.memory_info().rss
                        rss += r
                        big = max(big, r)
                        pss += pr.memory_full_info().pss
                    except (psutil.Error, AttributeError):
                        pass
                peak["rss"] = max(peak["rss"], rss)
                peak["pss"] = max(peak["pss"], pss)
                peak["maxproc"] = max(peak["maxproc"], big)
                time.sleep(0.02)

        th = threading.Thread(target=sample)
        th.start()
        fn()
        stop.set()
        th.join()
        return peak

    mb = 1024 * 1024
    base = me.memory_info().rss
    print("process after loading input: %.0f MB RSS" % (base / mb))
    pk = run_with_sampling(lambda: process_serial(d))
    print("serial     : peak RSS %.0f MB" % (pk["rss"] / mb))
    for p in WORKERS:
        pk = run_with_sampling(lambda: process_parallel(d, p))
        print("p=%d workers: sum of RSS %.0f MB | sum of PSS (shared pages counted once) %.0f MB"
              " | largest process x (p+1) = %.0f MB"
              % (p, pk["rss"] / mb, pk["pss"] / mb, pk["maxproc"] * (p + 1) / mb))
    print("Limit: 1024 MB. Report the PSS figure and the conservative RSS figure.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="input.csv")
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--memory", action="store_true")
    a = ap.parse_args()
    d = read_input(a.input)
    memory(d) if a.memory else timing(d, a.runs)
