"""Decode the two full-die photos once into raw memory-mappable .npy files.

Usage: python -I prep_full.py <nometal.jpg> <metal.jpg> <out_dir>
Writes out_dir/nm.npy and out_dir/m.npy (uint8, H x W x 3, BGR) so that tiles
can be read later without decoding the 50 MB JPEGs again (np.load(mmap_mode='r')).
"""
import sys, os, gc
import numpy as np
import cv2

nm_path, m_path, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
for src, name in ((nm_path, "nm.npy"), (m_path, "m.npy")):
    im = cv2.imread(src, cv2.IMREAD_COLOR)
    print(name, im.shape, flush=True)
    mm = np.lib.format.open_memmap(os.path.join(out, name), mode="w+", dtype=np.uint8, shape=im.shape)
    for y in range(0, im.shape[0], 1024):
        mm[y:y + 1024] = im[y:y + 1024]
    mm.flush(); del mm, im; gc.collect()
print("done")
