"""looks.py repo_folder : the drawings for the 72 electrodes of the glass -> web/data/art.js (the toy) and web/data/looks.js (the list of all drawings)
  toy     the glass of the game "Elektronika IM-02" after a photograph       live/art/build_art.py -> live/data/art.js
  wolf    the first drawing of this project, own figures, signs in letters   live/art/old_dp
  robot   the drawing for the game "Catch the crystal", own figures          tools/public/art"""
import sys, os, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(os.path.dirname(HERE)); sys.path[:0] = [HERE, os.path.join(P, "live"), os.path.join(P, "tools")]
def art(p): t = open(p, encoding="utf-8").read(); return json.loads(t[t.index("{"):].strip().rstrip(";"))
def main(repo):
    import names, glass; out = os.path.join(repo, "web", "data"); shutil.copy(os.path.join(P, "live", "data", "art.js"), os.path.join(out, "art.js")); js = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    wolf = dict(names.SEG); wolf["H1.o4.1"] = "«ДП»: до полудня"; wolf["H1.o1.2"] = "«ПП»: после полудня"; W = art(os.path.join(P, "live", "art", "old_dp", "art.js")); B = art(os.path.join(HERE, "art", "art.js"))
    for a in (W, B): assert len(a["seg"]) == 72, len(a["seg"])
    p = os.path.join(out, "looks.js"); open(p, "w", encoding="utf-8", newline="\n").write('window.LOOKS=[{id:"toy",art:window.ART,names:window.NAMES.seg},\n{id:"wolf",art:' + js(W) + ",names:" + js(wolf) + '},\n{id:"robot",art:' + js(B) + ",names:" + js(glass.seg(names.SEG)) + "}];\n"); print("looks.js", os.path.getsize(p) // 1024, "KB, inks", sorted({c for a in (W, B) for c, _ in a["print"]}))
if __name__ == "__main__": main(sys.argv[1])
