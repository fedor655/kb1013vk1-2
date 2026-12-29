#!/bin/sh
# sweep929.sh <netlist> pattern... : cosim with each c929 pattern, then opfunc over the decoder box
S="D:/kb1013-work"
nl=$1; shift
for p in "$@"; do
  OPENBLAS_NUM_THREADS=1 python -I $S/dbg/cosim2.py $nl cycles=2000 rom=B ir=1 c929=$p forcepl=1 dcap=50 capg=0.25 addr=byteuni:1 snap=sw_$p.npz > sw_$p.txt 2>&1
  r=$(grep -o "ROM byte ok [0-9]*" sw_$p.txt); i=$(grep -o "OUT = byte on [0-9]* cycles, X = NOT byte on [0-9]*" sw_$p.txt)
  OPENBLAS_NUM_THREADS=1 python -I $S/dbg/opfunc.py sw_$p.npz $nl key=p box=2400,3300,7000,4760 show=80 > swf_$p.txt 2>&1
  f=$(grep "distinct functions" swf_$p.txt); ph=$(grep "sub-phase" swf_$p.txt | awk '{print $3}' | tr '\n' ' ')
  echo "c929=$p | $r | $i | $f | per sp: $ph"
  rm -f sw_$p.npz
done
