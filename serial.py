"""Serial (reference) version: one process, one thread.

Usage:
    python3 serial.py [--input input.csv] [--outdir out_serial] [--profile]
"""
import argparse
import cProfile
import pstats
import time

from common import NUM_CLASSES, accumulate, gpa_hundredths, rank_class, read_input, write_outputs


def process_serial(d):
    """The timed processing phase. Returns (S, gpa, ranks, dist)."""
    s = d.s
    num = [0] * (s + 1)
    den = [0] * (s + 1)
    dist = [0] * (40 * 9)

    # Step 1: one pass over all records (grade, points, grade counters)
    accumulate(d.sid, d.course, d.cr, d.marks, num, den, dist)

    # Step 2: GPA of each student (needs all 5 of the student's records)
    gpa = [0] * (s + 1)
    for st in range(1, s + 1):
        gpa[st] = gpa_hundredths(num[st], den[st])

    # Step 3: group students by class, then rank inside each class
    by_class = [[] for _ in range(NUM_CLASSES + 1)]
    class_of = d.class_of
    for st in range(1, s + 1):
        by_class[class_of[st]].append(st)
    k = s + 1
    ranks = {c: rank_class(by_class[c], gpa, k) for c in range(1, NUM_CLASSES + 1)}
    return s, gpa, ranks, dist


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="input.csv")
    ap.add_argument("--outdir", default="out_serial")
    ap.add_argument("--profile", action="store_true", help="print cProfile of the processing phase")
    a = ap.parse_args()

    d = read_input(a.input)           # NOT timed
    if a.profile:
        pr = cProfile.Profile()
        pr.enable()
        res = process_serial(d)
        pr.disable()
        pstats.Stats(pr).sort_stats("cumulative").print_stats(12)
    else:
        t0 = time.perf_counter()      # timer starts after input is in memory
        res = process_serial(d)
        t = time.perf_counter() - t0  # timer stops before writing files
        print("N=%d  serial processing time: %.3f s" % (d.n, t))
    write_outputs(a.outdir, *res)
