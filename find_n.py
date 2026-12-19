"""Apply the size rule: start at N = (d+1)*200000 and add 1,000,000 until the
serial processing time is at least 2 seconds. Writes the final input.csv and n.txt.

Usage:
    python3 find_n.py REG_NUMBER
"""
import sys
import time

from common import read_input
from generate import generate
from serial import process_serial

if __name__ == "__main__":
    reg = sys.argv[1]
    n = (int(reg[-1]) + 1) * 200000
    while True:
        generate(reg, n, "input.csv")
        d = read_input("input.csv")
        t0 = time.perf_counter()
        process_serial(d)
        t = time.perf_counter() - t0
        print("N=%d  serial processing time = %.3f s" % (n, t))
        if t >= 2.0:
            break
        n += 1000000
    with open("n.txt", "w") as f:
        f.write("%d\n" % n)
    print("Final N = %d (saved in n.txt, input.csv regenerated with seed %s)" % (n, reg))
