# both.sh name : inverted and normal build, metrics, tied inputs, short simulation
N="D:/kb1013-work"; P="D:/kb1013vk1-2"; cd "$N/work"
export OPENBLAS_NUM_THREADS=1
python -I -X utf8 "$P/tools/egraph.py" "$N/work" "$P/chip/overrides_inv.json" build > ../out/build_$1_inv.txt 2>&1 || { tail -5 ../out/build_$1_inv.txt; exit 1; }
cp chip_netlist.json chip_netlist_$1_inv.json
python -I -X utf8 "$P/tools/egraph.py" "$N/work" "$P/chip/overrides_chip.json" build > ../out/build_$1.txt 2>&1; cp chip_netlist.json chip_netlist_$1.json
python -I -X utf8 "$P/tools/dbg/metrics.py" chip_netlist_$1.json
python -I -X utf8 "$P/tools/dbg/gmaps.py" . gnetM,gnetD > /dev/null; python -I -X utf8 "$P/tools/wl.py" chip_netlist_$1_inv.json . a113wl.json chip_netlist_$1.json
python -I -X utf8 ../t/patchnl.py a113wl.json a113inv.json $2 $3 $4 $5 | tail -1
