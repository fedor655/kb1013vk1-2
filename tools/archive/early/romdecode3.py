import sys, numpy as np
b = np.load(sys.argv[1]).astype(np.int32)
JS = [j for j in range(30) if j != 16]
B = np.zeros((63, 29), np.int32)
for g in range(8):
    for k, j in enumerate(JS): B[:, k] |= b[:, 30 * g + j] << g
print("k  j  RTN0/1  zeros  TRS  TR  SSR  CEND(5E)")
for k, j in enumerate(JS):
    col = B[:, k]
    print(f"{k:2d} {j:2d}  {int(((col==0x6e)|(col==0x6f)).sum()):3d}    {int((col==0).sum()):3d}   {int((col>=0xc0).sum()):3d}  {int(((col>=0x80)&(col<0xc0)).sum()):3d}  {int(((col>=0x70)&(col<0x80)).sum()):3d}  {int((col==0x5e).sum())}")
