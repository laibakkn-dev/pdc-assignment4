# CS-426 Assignment 4: Parallel Result Processing

Python 3.10+ on Ubuntu (or WSL Ubuntu). The parallel version uses the `fork` start method, so it will not run on native Windows. Open the folder in VS Code through WSL.

Optional packages: `pip install psutil matplotlib`

## Files

| File | Purpose |
|---|---|
| `common.py` | Grade table, input reader, accumulation loop, GPA rounding, ranking, output writer (shared by both versions) |
| `generate.py` | Generator for `input.csv` (seeded with your full Reg#) |
| `find_n.py` | Applies the size rule (N increases by 1,000,000 until serial time >= 2 s) |
| `serial.py` | Serial reference version |
| `parallel.py` | Parallel version (processes) |
| `benchmark.py` | 5 runs each for serial and 1, 2, 4, 8 workers: median, speedup, efficiency, serial fraction, charts; `--memory` for peak memory |
| `verify.sh` | `diff` of the three output files |

## Commands (replace 2620351 with YOUR full Reg#)

```bash
lscpu | grep -E "Model name|^CPU\(s\)"        # CPU model and cores for the report

python3 find_n.py 2620351                      # applies the size rule, writes input.csv and n.txt
# (or: python3 generate.py 2620351 --n 400000)

python3 serial.py --profile                    # cProfile: slowest steps of the serial version
python3 serial.py                              # writes out_serial/ and prints the serial time

python3 parallel.py --workers 4                # writes out_parallel/
./verify.sh out_serial out_parallel            # or: diff out_serial/gpa.csv out_parallel/gpa.csv ...

python3 benchmark.py                           # timing table (median of 5 runs), results.csv, charts
python3 benchmark.py --memory                  # peak memory for serial and 1/2/4/8 workers
/usr/bin/time -v python3 serial.py             # "Maximum resident set size" (optional cross-check)
```

`input.csv` is not committed; regenerate it with the commands above.

## Design in one paragraph

All arithmetic is whole-number (grade points in hundredths), so adding in any order gives the same total. GPA is rounded half-up with `(2*num + den) // (2*den)`. Each worker keeps private counters (no locks) and the parent combines them. Phase A splits the records, phase B splits the students (sum partials, compute the GPA, bucket by class), and phase C ranks one class per task. Records are kept in compact `array` objects (7 bytes per record) and shared with the workers through fork.
