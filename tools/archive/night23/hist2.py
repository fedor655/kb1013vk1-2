"""hist2.py : the last two days into the store of the progress page: builds, corrections with plain words, looks, working time (starts from store_backup_1223 every time)"""
import json, os, glob, collections, sys, shutil, re, datetime as dt
P = "D:/kb1013vk1-2/"; N = "D:/kb1013-work/"; sys.path.insert(0, P + "tools/progress"); import progress as G
S0, S = P + "progress/store_backup_1223", P + "progress/store"
for f in ("builds.json", "weak.json", "edits.json", "etext.json", "views.json", "views_meta.json", "seg.json", "miles.json", "blocks.json", "plan.json", "now.json"): shutil.copy(os.path.join(S0, f), S)
iso = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"); mt = os.path.getmtime
# ---- builds
B = G.rd("builds.json"); BT = {}
for f in sorted(glob.glob(N + "work/chip_netlist_t11*.json"), key=mt):
    n = os.path.basename(f)[13:-5]
    if n.endswith("_inv"): continue
    m = G.save_weak(n, json.load(open(P + f"chip/chip_netlist_{n}_prom.json" if n in ("t114i", "t114j") else f))); BT[n] = iso(mt(f)); B.append(dict(t=BT[n], name=n, **m)); print(n, BT[n], m)
B.sort(key=lambda b: b["t"]); G.wr("builds.json", B); order = sorted(BT, key=BT.get); after = lambda t: next((n for n in order if BT[n] >= t), order[-1])
# ---- corrections: when and in which packet
K = G.KEYS; key = G.key; cur = json.load(open(P + "chip/overrides_chip.json", encoding="utf-8")); E = G.rd("edits.json"); have = {key(e["kind"], e["raw"]): e for e in E if not e.get("gone")}; spec = {}
for f in sorted(glob.glob(N + "out/spec11*.json"), key=mt):
    d = json.load(open(f, encoding="utf-8"))
    for k in K:
        for e in d.get(k, []): spec.setdefault(key(k, e), iso(mt(f)))
snap = []                                                    # copies of the corrections made on the way: (time, set of keys)
for d in ("t112c", "t112d", "t113i", "t113r", "t113w", "t113x", "t113z", "t114c", "t114i", "t114j"):
    o = json.load(open(P + f"chip/backup_{d}/overrides_chip.json", encoding="utf-8")); snap.append((BT[d], {key(k, e) for k in K for e in o.get(k, [])}))
snap.append((BT["t114j"], {key(k, e) for k in K for e in cur.get(k, [])}))
def born(q):
    if q in spec: return spec[q]
    return next(t for t, s in snap if q in s)
R = [                                                        # plain words: kind, pattern in my own note -> what, why
 ("joins", r"line B goes|ghost", "Вернул тактовую линию B на место", "Соринка закрыла провод, и 3 декабря я соединил его не с той дорожкой. След снятого металла на втором фото показал, куда он идёт на самом деле."),
 ("joins", r"display strobe", "Дал сигнал ячейкам экрана", "62 затвора в ячейках экрана ждали сигнала записи, а дорожка к ним была порвана под тактовой линией."),
 ("joins", r"ground line of the output|top edge|right edge|right side pads", "Восстановил линию у края кристалла", "Здесь металл повреждён или не закрыт защитным слоем. Он другого цвета, и скрипт его не узнал."),
 ("joins", r"one VDD line|supply area|supply contact and its region|= supply|VDD pad|VDD row|guard ring line", "Подвёл питание", "Область питания распалась на куски, и часть ячеек оставалась без напряжения."),
 ("joins", r"output pad|bond pad|one pad", "Соединил два ключа через площадку вывода", "Верхний и нижний транзистор вывода сходятся только на самой площадке, куда приварена проволочка. Металл площадок скрипт не видел."),
 ("joins", r"L-shaped", "Подключил Г-образные ключи экрана", "Эти ключи подают напряжение на общий провод экрана. Скрипт не связал их контакты с дорожками."),
 ("joins", r"reset \(ACL\)|TEST line", "Довёл входную линию до схемы", "Дорожка входа ныряет под металл, и скрипт терял её на этом месте."),
 ("joins", r"metal line|same metal|bare metal|two pieces touch|turns up here|judged on the photo\)?$|gate bar|speck of dirt \(the mirror cell on t|across its gate|one line under", "Соединил разорванную металлическую дорожку", "На фото это один провод. Скрипт рвал его на поворотах, у затворов, под грязью и там, где металл порозовел."),
 ("joins", r"contact", "Подключил контакт к дорожке в кремнии", "Контакт — это колодец от металла к кремнию. Скрипт увидел колодец, но не заметил, что дорожка под ним продолжается."),
 ("joins", r".", "Соединил дорожку в кремнии", "Дорожка одна, но скрипт порвал её на тени, соринке или под металлом."),
 ("side_ties", r".", "Привязал вывод транзистора к его дорожке", "Дорожка лежит вплотную к окошку затвора, а скрипт соединил вывод с обрывком или с соседней линией."),
 ("add_transistors", r"row of series gates", "Вписал ряд одинаковых окошек", "Вдоль дорожки стоит ряд одинаковых окошек. Сначала я принял их за транзисторы, потом понял, что это конденсаторы: они держат заряд."),
 ("add_transistors", r"long gate between|key of the display cells|L-shaped gate", "Добавил мощный выходной ключ", "Длинный затвор между двумя широкими дорожками. Такие ключи качают выводы экрана, скрипт искал только короткие."),
 ("add_transistors", r"RAM|decoder", "Добавил транзистор выбора ячеек памяти", "Без него нужный столбец или строка оперативной памяти не выбирались."),
 ("add_transistors", r"read again|added again|entered again|drain =|terminals moved|pre-driver|clock buffer|pull-up", "Перечитал транзистор по фото", "Скрипт перепутал направление, тип или вывод. Я записал этот транзистор заново."),
 ("add_transistors", r"reset \(ACL\)|slow inverter|divider stage", "Добавил транзистор служебной логики", "Без него не работали сброс, генератор тактов или делитель времени."),
 ("add_transistors", r".", "Добавил пропущенный транзистор", "На фото видно окошко затвора с характерными выступами по краям дорожки, а скрипт его не заметил."),
 ("drop_transistors", r"ROM bottom", "Убрал ложные транзисторы под памятью программы", "Дорожки здесь просто проходят под линией, затворов нет."),
 ("drop_transistors", r"again|beside the real|own line|crossing line|wrong side|short strip between", "Снял транзистор, чтобы записать его заново", "У скрипта он вышел с неверным направлением или выводом. Рядом стоит правильная запись."),
 ("drop_transistors", r".", "Убрал лишний транзистор", "Скрипт принял за затвор контакт, промежуток между контактами или край соседнего окошка."),
 ("cross", r".", "Разделил пересечение проводов", "Металл просто проходит над дорожкой. Скрипт принял светлое пятно за контакт и замкнул два провода."),
 ("gatewin", r".", "Контакт оказался затвором", "Скрипт принял окошко затвора за контакт и замкнул транзистор."),
 ("caps", r"display regis", "Транзистор оказался конденсатором", "Широкие окошки под линиями данных экрана ничего не переключают. Они держат заряд, пока ячейка запоминает бит."),
 ("caps", r".", "Транзистор оказался конденсатором", "Окошко лежит внутри одной дорожки и не доходит до её краёв. Такое место ток не переключает, а держит заряд."),
 ("retype", r".", "Исправил тип транзистора", "По цвету дорожек видно, что тип другой: открывается единицей, а не нулём."),
 ("drop_pieces", r".", "Убрал ложный кусок провода", "Блик, грязь или защитное кольцо у края склеивали соседние провода."),
 ("sub_cuts", r".", "Разрезал ложное соединение", "На карте слиплись два разных провода: светлая кромка или соринка перекинула мостик."),
 ("cut_edges", r".", "Разрезал ложное соединение", "На карте слиплись два разных провода: светлая кромка или соринка перекинула мостик."),
 ("metal_links", r".", "Соединил разорванную металлическую дорожку", "На фото это один провод."),
]
def words(k, n): return next((w, y) for kk, p, w, y in R if kk == k and re.search(p, n or " "))
now = {key(k, e): (k, e) for k in K for e in cur.get(k, [])}; g = max(e["g"] for e in E); i = max(e["id"] for e in E); X = G.rd("etext.json"); GR = {}; add = []
for q, (k, e) in now.items():
    if q in have: continue
    t = born(q); b = after(t); w = words(k, G.note(e)); gk = (w[0], w[1][:40], b[:4])
    if gk not in GR: g += 1; GR[gk] = g; X[str(g)] = list(w)
    i += 1; x, y, x2, y2 = G.geo(k, e); add.append(dict(id=i, t=t, kind=k, g=GR[gk], build=b, x=x, y=y, x2=x2, y2=y2, note=G.note(e), raw=e))
ng = 0
for q, e in have.items():
    if q not in now: e["gone"] = next(t for t, s in snap if q not in s); ng += 1
add.sort(key=lambda e: e["t"]); G.wr("edits.json", E + add); G.wr("etext.json", X); print("corrections", len(add), "groups", len(GR), "withdrawn", ng, "total", len(E) + len(add)); c = collections.Counter((X[str(e["g"])][0], e["kind"]) for e in add); [print(f"{v:5d} {a} [{b}]") for (a, b), v in c.most_common()]
# ---- looks and working time
L = json.load(open(N + "out/looks_new.json")); V = G.rd("views.json"); last = V[-1]["t"]; new = [v for v in L["looks"] if v["t"] > last]; vm = G.rd("views_meta.json", {}); vm["opened"] = vm.get("opened", 0) + len(new); new = [v for v in new if v["r"]]; vm["placed"] = vm.get("placed", 0) + len(new); G.wr("views.json", V + new); G.wr("views_meta.json", vm)
SG = G.rd("seg.json"); end = max("2026-12-22T17:45:44Z", SG[-1][1]); SG += [[max(a, end), b] for a, b in L["seg"] if b > end]; G.wr("seg.json", SG); print("looks", len(new), "of", vm, "segments", len(SG), "hours", round(sum((G.T(b) - G.T(a)).total_seconds() for a, b in SG) / 3600, 1))
