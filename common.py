"""Shared code for the Examination Branch result processor (CS-426 Assignment 4).

Everything that both the serial and the parallel version need lives here, so
the two versions use exactly the same rules:

* grade table (whole-number "hundredths" grade points, no floating point)
* reading input.csv into compact arrays
* the per-record accumulation loop
* GPA rounding (half-up, integer arithmetic)
* ranking inside a class (ties share a rank, next rank skipped)
* writing gpa.csv, ranks.csv, distribution.csv
"""
import os
from array import array
from collections import namedtuple

GRADES = ["A", "A-", "B+", "B", "B-", "C+", "C", "C-", "F"]
# grade points in hundredths: 4.00 -> 400, 3.67 -> 367 ...
GP100 = [400, 367, 333, 300, 267, 233, 200, 167, 0]
NUM_GRADES = 9
NUM_COURSES = 40
NUM_CLASSES = 20


def _grade_index(m):
    if m >= 85:
        return 0
    if m >= 80:
        return 1
    if m >= 75:
        return 2
    if m >= 70:
        return 3
    if m >= 65:
        return 4
    if m >= 60:
        return 5
    if m >= 55:
        return 6
    if m >= 50:
        return 7
    return 8


# lookup tables indexed by marks 0..100 (avoids if/else in the hot loop)
GIDX = [_grade_index(m) for m in range(101)]
GP_OF_MARK = [GP100[GIDX[m]] for m in range(101)]

Data = namedtuple("Data", "n s sid course cr marks class_of")


def course_credit(k):
    """Course Ck has (k mod 4) + 1 credit hours."""
    return (k % 4) + 1


def read_input(path):
    """Read input.csv fully into memory using compact typed arrays.

    7 bytes per record (4 + 1 + 1 + 1) instead of ~100+ bytes for tuples,
    which keeps peak memory far below the 1 GB limit.
    """
    sid = array("i")
    cls = array("b")
    course = array("b")
    cr = array("b")
    marks = array("b")
    with open(path, "r") as f:
        next(f)  # header
        for line in f:
            a, b, c, d, e = line.split(",")
            sid.append(int(a))
            cls.append(int(b))
            course.append(int(c[1:]) - 1)  # C01 -> 0 ... C40 -> 39
            cr.append(int(d))
            marks.append(int(e))
    s = max(sid)
    class_of = array("b", [0]) * (s + 1)
    for st, c in zip(sid, cls):
        class_of[st] = c
    del cls
    return Data(len(sid), s, sid, course, cr, marks, class_of)


def accumulate(sid, course, cr, marks, num, den, dist):
    """Hot loop: the only per-record work.

    num[s]  += grade_points(hundredths) * credit_hours
    den[s]  += credit_hours
    dist[c*9+g] += 1
    All integers, so the result does not depend on the order of addition.
    """
    gp = GP_OF_MARK
    gi = GIDX
    for s, c, r, m in zip(sid, course, cr, marks):
        num[s] += gp[m] * r
        den[s] += r
        dist[c * 9 + gi[m]] += 1


def gpa_hundredths(n, d):
    """Round-half-up of n/d to a whole number, using integers only.

    n/d is the GPA in hundredths (e.g. 300.17 -> 300 means GPA 3.00).
    """
    return (2 * n + d) // (2 * d)


def rank_class(sids, gpa, k):
    """Return [(student_id, gpa, rank)] sorted by rank then student_id.

    Highest GPA = rank 1. Equal GPAs share a rank and the next rank is
    skipped (3.90, 3.75, 3.75, 3.60 -> 1, 2, 2, 4).
    k must be larger than any student id (it packs the sort key into one int).
    """
    ordered = sorted(sids, key=lambda s: (1000 - gpa[s]) * k + s)
    rows = []
    prev = -1
    rank = 0
    for pos, s in enumerate(ordered, 1):
        g = gpa[s]
        if g != prev:
            rank = pos
            prev = g
        rows.append((s, g, rank))
    return rows


def fmt_gpa(g):
    return "%d.%02d" % (g // 100, g % 100)


def write_outputs(outdir, s, gpa, ranks, dist):
    """Write gpa.csv, ranks.csv and distribution.csv (not part of the timing)."""
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "gpa.csv"), "w") as f:
        f.write("student_id,gpa\n")
        f.write("".join("%d,%s\n" % (st, fmt_gpa(gpa[st])) for st in range(1, s + 1)))
    with open(os.path.join(outdir, "ranks.csv"), "w") as f:
        f.write("class_id,student_id,gpa,rank\n")
        for cid in range(1, NUM_CLASSES + 1):
            f.write("".join("%d,%d,%s,%d\n" % (cid, st, fmt_gpa(g), rk)
                            for st, g, rk in ranks[cid]))
    with open(os.path.join(outdir, "distribution.csv"), "w") as f:
        f.write("course_code,grade,count\n")
        for c in range(NUM_COURSES):
            for g in range(NUM_GRADES):
                f.write("C%02d,%s,%d\n" % (c + 1, GRADES[g], dist[c * 9 + g]))


def results_equal(a, b):
    """Compare two (s, gpa, ranks, dist) results in memory."""
    return a[0] == b[0] and list(a[1]) == list(b[1]) and a[2] == b[2] and list(a[3]) == list(b[3])
