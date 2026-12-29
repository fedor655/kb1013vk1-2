p = r"D:/kb1013vk1-2/tools/extract.py"
s = open(p, encoding="utf-8").read()
old = "                if pc[yy, xx] != 0: break      # only through the dark oxide frame\n"
new = ("                # only through the dark oxide frame and its pale rim (class 5: between the\n"
       "                # frame and a narrow stripe the colour is neither diffusion nor field)\n"
       "                if pc[yy, xx] not in (0, 5): break\n")
assert old in s
s = s.replace(old, new, 1)
open(p, "w", encoding="utf-8").write(s); print("patched")
