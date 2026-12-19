"""Generator for input.csv.

Usage:
    python3 generate.py REG_NUMBER [--n N] [--out input.csv]

REG_NUMBER is your full Reg# (digits only). It is used as the random seed,
and its last digit d gives the starting N = (d + 1) * 200000.
Use find_n.py to apply the "at least 2 seconds" size rule automatically.
"""
import argparse
import random
from array import array

from common import NUM_CLASSES, NUM_COURSES, course_credit


def generate(reg, n, out):
    if n % 5 != 0:
        raise SystemExit("N must be a multiple of 5 (each student has exactly 5 records)")
    random.seed(int(reg))
    s = n // 5

    sid = array("i")
    cls = array("b")
    course = array("b")
    marks = array("b")
    for st in range(1, s + 1):
        c = random.randint(1, NUM_CLASSES)
        for k in random.sample(range(1, NUM_COURSES + 1), 5):  # 5 different courses
            sid.append(st)
            cls.append(c)
            course.append(k)
            marks.append(random.randint(0, 100))

    order = array("i", range(n))
    random.shuffle(order)  # records in random order

    with open(out, "w") as f:
        f.write("student_id,class_id,course_code,credit_hours,marks\n")
        buf = []
        for i in order:
            k = course[i]
            buf.append("%d,%d,C%02d,%d,%d\n" % (sid[i], cls[i], k, course_credit(k), marks[i]))
            if len(buf) >= 100000:
                f.write("".join(buf))
                buf = []
        f.write("".join(buf))
    return s


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("reg", help="full Reg# (digits only), used as the random seed")
    ap.add_argument("--n", type=int, default=None, help="number of records (default (d+1)*200000)")
    ap.add_argument("--out", default="input.csv")
    a = ap.parse_args()
    d = int(a.reg[-1])
    n = a.n if a.n else (d + 1) * 200000
    s = generate(a.reg, n, a.out)
    print("Reg=%s  d=%d  N=%d  students=%d  -> %s" % (a.reg, d, n, s, a.out))
