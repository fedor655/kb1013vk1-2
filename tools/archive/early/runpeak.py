"""runpeak.py script.py args... : run a python script in-process as __main__ and print at the end the peak
working set (RAM) and the peak private commit (what the page file has to cover) of this process"""
import sys, runpy, time
import psutil
t0 = time.time()
script = sys.argv[1]; sys.argv = sys.argv[1:]
try:
    runpy.run_path(script, run_name="__main__")
finally:
    m = psutil.Process().memory_info()
    print(f"PEAK working set {m.peak_wset / 2**20:.0f} MB, peak commit {m.peak_pagefile / 2**20:.0f} MB, "
          f"{time.time() - t0:.0f} s", flush=True)
