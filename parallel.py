"""Parallel version (Python processes, fork start method).

Usage:
    python3 parallel.py --workers 4 [--input input.csv] [--outdir out_parallel]

Design (three phases, each ends with a barrier because the next one needs
all results of the previous one):

  Phase A  split the RECORDS into p equal chunks. Each worker keeps its own
           private counters (num, den, grade distribution) and copies its
           partial student sums into its own slice of a shared array.
           -> no locks, no shared counters being fought over.
  Phase B  split the STUDENTS into p ranges. Each worker adds the p partial
           sums of its students (integers, so the order does not matter),
           computes the GPA (half-up, integer arithmetic) and buckets its
           students by class.
  Phase C  one task per class (20 tasks): ranking needs every GPA of the
           class, so it can only start after phase B.

Records are shared with the workers through fork (copy-on-write), so no
record data is pickled. Pool start-up, the shared arrays, the small messages
between phases and the pool shutdown are all inside the timed region.
Needs Linux / WSL (fork).
"""
import argparse
import multiprocessing as mp
import time
from multiprocessing import RawArray

from common import (NUM_CLASSES, accumulate, gpa_hundredths, rank_class,
                    read_input, write_outputs)

G = {}  # data inherited by the worker processes through fork


def _phase_a(args):
    w, lo, hi = args
    d = G["data"]
    s1 = d.s + 1
    num = [0] * s1
    den = [0] * s1
    dist = [0] * 360
    accumulate(d.sid[lo:hi], d.course[lo:hi], d.cr[lo:hi], d.marks[lo:hi], num, den, dist)
    off = w * s1
    G["num_parts"][off:off + s1] = num
    G["den_parts"][off:off + s1] = den
    return dist


def _phase_b(args):
    lo, hi, p = args  # student index range [lo, hi)
    d = G["data"]
    s1 = d.s + 1
    np_, dp_ = G["num_parts"], G["den_parts"]
    sn = map(sum, zip(*[np_[k * s1 + lo:k * s1 + hi] for k in range(p)]))
    sd = map(sum, zip(*[dp_[k * s1 + lo:k * s1 + hi] for k in range(p)]))
    G["gpa"][lo:hi] = [gpa_hundredths(n, dd) for n, dd in zip(sn, sd)]
    by_class = [[] for _ in range(NUM_CLASSES + 1)]
    for st, c in zip(range(lo, hi), d.class_of[lo:hi]):
        by_class[c].append(st)
    return by_class


def _phase_c(args):
    cid, sids = args
    gpa = G["gpa"]
    return cid, rank_class(sids, gpa, G["data"].s + 1)


def process_parallel(d, p):
    """Timed processing phase with p worker processes. Returns (result, seconds)."""
    s = d.s
    s1 = s + 1
    t0 = time.perf_counter()

    G["data"] = d
    G["num_parts"] = RawArray("i", p * s1)
    G["den_parts"] = RawArray("i", p * s1)
    G["gpa"] = RawArray("i", s1)
    pool = mp.get_context("fork").Pool(p)  # workers inherit G via fork

    # Phase A: record chunks
    bounds = [d.n * i // p for i in range(p + 1)]
    parts = pool.map(_phase_a, [(w, bounds[w], bounds[w + 1]) for w in range(p)], chunksize=1)
    dist = [sum(x) for x in zip(*parts)]

    # Phase B: student ranges over indices 1..s
    sb = [1 + s * i // p for i in range(p + 1)]
    buckets = pool.map(_phase_b, [(sb[w], sb[w + 1], p) for w in range(p)], chunksize=1)
    by_class = [[] for _ in range(NUM_CLASSES + 1)]
    for bc in buckets:
        for c in range(1, NUM_CLASSES + 1):
            by_class[c].extend(bc[c])

    # Phase C: one ranking task per class
    done = pool.map(_phase_c, [(c, by_class[c]) for c in range(1, NUM_CLASSES + 1)], chunksize=1)
    ranks = dict(done)
    gpa = list(G["gpa"])

    pool.close()
    pool.join()
    t = time.perf_counter() - t0
    return (s, gpa, ranks, dist), t


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, required=True)
    ap.add_argument("--input", default="input.csv")
    ap.add_argument("--outdir", default="out_parallel")
    a = ap.parse_args()

    d = read_input(a.input)  # NOT timed
    res, t = process_parallel(d, a.workers)
    print("N=%d  workers=%d  parallel processing time: %.3f s" % (d.n, a.workers, t))
    write_outputs(a.outdir, *res)
