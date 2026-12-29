# finish.sh : protocols of the exams -> words, live page, progress page, phone copy
N="D:/kb1013-work"; P="D:/kb1013vk1-2"; export OPENBLAS_NUM_THREADS=1; set -e
cp "$N"/out/lock9_s85[1-3].txt "$N"/out/scr9_s36[1-3].txt "$P/chip/exam_t114j/"; python -I -X utf8 "$N/t/words.py" > "$N/out/words.txt"; cut -c1-420 "$N/out/words.txt"
cd "$P"; python -I -X utf8 "$N/t/hist2.py" | tail -2; python -I -X utf8 "$N/t/hist3.py" "$N/out/page_words.json"; python -I -X utf8 tools/progress/progress.py live "$N/out/snap_t114j.npz" --net chip/sim_t114j.json --build t114j --ok 96 --good 96
python -I -X utf8 tools/progress/progress.py export --work "$N/work_page" | tail -3; python -I -X utf8 tools/progress/progress.py copy "$N/out/phone_copy" | tail -1; python -I -X utf8 live/pack.py
