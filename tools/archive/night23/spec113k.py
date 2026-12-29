import json, sys; sys.path.insert(0, "../t"); from pj import joins
M = "M"; n = "23 Dec: "
J = joins([(M,5985,1047,M,6034,1045),(M,4880,1109,M,4920,1115),(M,5985,4113,M,6036,4113),(M,7492,6495,M,7492,6540)], n + "one metal line, broken at a gate or by dirt (judged on the photo)")
json.dump(dict(joins=J, drop_transistors=[[6452, 3920.5, 0.4, n + "twin of the key (6452.5,3921)"]]), open("../out/spec113k.json", "w", encoding="utf-8"), ensure_ascii=False); print(len(J), "joins")
