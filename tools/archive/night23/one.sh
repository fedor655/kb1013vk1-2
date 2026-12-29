# one.sh name : build, net maps, ROM as p-channel array, sizes, tied inputs -> a113p.json
N="D:/kb1013-work"; P="D:/kb1013vk1-2"; cd "$N/work"; export OPENBLAS_NUM_THREADS=1
python -I -X utf8 "$P/tools/egraph.py" "$N/work" "$P/chip/overrides_chip.json" build > ../out/build_$1.txt 2>&1 || { tail -5 ../out/build_$1.txt; exit 1; }
cp chip_netlist.json chip_netlist_$1.json; python -I -X utf8 "$P/tools/dbg/metrics.py" chip_netlist_$1.json
python -I -X utf8 "$P/tools/dbg/gmaps.py" . gnetM,gnetD,gcompM,gcompD > /dev/null
python -I -X utf8 "$P/tools/rom_pmos.py" chip_netlist_$1.json p_$1.json | tail -1 && python -I -X utf8 "$P/tools/wl.py" p_$1.json . pw_$1.json | tail -1
python -I -X utf8 ../t/patchnl.py pw_$1.json a113p.json R1=- $2 $3 $4 | tail -1
