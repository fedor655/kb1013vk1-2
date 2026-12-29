; =====================================================================================================================
;  «ЛОВИ КРИСТАЛЛ» — своя игра и часы для советского микроконтроллера КБ1013ВК1-2
;
;  По четырём лентам катятся кристаллы.  Робот ставит дуршлаг под одну из лент.  Поймал — очко, уронил — кристалл
;  разбивается, и мышка уносит осколок.  Три промаха — конец.  Пока никто не играет, это часы, а чип почти всё время спит.
;
;  Собрать:  node asm.js lovi.asm rom.bin lovi.lst
;
;  Что полезно знать о процессоре
;  - Одна команда — один такт, 16384 такта в секунду.  LBL, COUNT, DTA и CEND идут два такта.
;  - A — накопитель, B — указатель на ячейку памяти (банк и цифра), C — перенос, R — выводы строк кнопок и пищалки.
;  - Биты R: 0 — пищалка, 2 — строка красных кнопок, 3 — строка серых.  Строка включена, когда её бит равен НУЛЮ: 10 — красные, 6 и 5 — серые, 2 — обе.
;    KTA читает, что нажато во включённых строках.  Красные: 1 — правая нижняя, 2 — правая верхняя, 4 — левая нижняя, 8 — левая верхняя.
;    Серые: 1 — «время», 2 — «игра Б», 4 — «игра А», 8 — «будильник».
;  - Проверок «если» нет.  Есть команды, которые пропускают следующую: TM — если бит равен 1, TA0 — если A = 0,
;    TAM — если A равен ячейке, ADX и ADDC — если сумма больше 15 (ADX 10 не пропускает никогда), TC — если C = 0,
;    TIS — если секунда ещё не прошла, INCB и EXCI — если цифра стала 8, DECB и EXCD — если стала 15, RTNS — всегда.
;    Восклицательный знак (ADX!) значит: здесь пропуска не бывает.
;  - EXC 0 меняет местами A и ячейку: так и пишут в память.
;  - Подпрограмма может быть только одна, вложенных нет.  Поэтому почти всё здесь — куски, которые ходят друг к другу по GO.
;  Слова .part, AT, GO, CALL, COUNT и пометки @ячейка — не команды процессора, а помощь ассемблера: см. начало asm.js.
;
;  Как идёт игра: круг (round, tail) крутится 72 раза в секунду, спрашивает кнопки и тянет звук.  Через slow кругов приходит удар (beat):
;  одна из лент делает шаг.  Что из этого вышло, решают spawn, fell, lost, scene1; звук выбирают tunes; картинку рисует draw.
; =====================================================================================================================

; ---------------------------------------------------------------------------------------------------- что можно настроить
; Темп — это сколько кругов ждать между ударами: меньше — быстрее.  Круг — 1/72 секунды, лента делает шаг раз в четыре удара.
SLOWA   = 14            ; начало игры А: шаг ленты раз в 0,9 с
SLOWB   = 11            ; начало игры Б
FAST    = 3             ; быстрее не бывает: шаг раз в 0,27 с
BREATH  = 3             ; передышка: сколько кругов прибавить после каждой сотни

; ---------------------------------------------------------------------------------------------------- карта памяти: банк.цифра
; Время.  Идёт всегда, и во время игры тоже.
.cell sec0  0.7         ; секунды, единицы
.cell sec1  0.C         ; секунды, десятки
.cell min0  0.B         ; минуты, единицы
.cell min1  0.A         ; минуты, десятки
.cell hour  0.9         ; часы 0-11, 0 показывается как 12
.cell pm    0.8         ; 0 — до полудня, 15 — после
; Что показать на трёх цифрах: часы или счёт.  11 — пустое место.
.cell D1    1.9
.cell D2    1.A
.cell D3    1.B
; Ленты.  Номер ленты — это бит её красной кнопки: 1 правая нижняя, 2 правая верхняя, 4 левая нижняя, 8 левая верхняя.
; Он же — адрес: G1, G2, G4, G8 — четыре верхних места ленты, бит 0 — самый верх.  E1, E2, E4, E8 — пятое место, у края.
.cell G1    2.1
.cell G2    2.2
.cell G4    2.4
.cell G8    2.8
.cell E1    6.1         ; банк 6 — это банк 4, если прийти в него из банка 2 командой SBM
.cell E2    6.2
.cell E4    6.4
.cell E8    6.8
.cell belt  2.9         ; чья очередь двигаться
.cell tray  2.A         ; где дуршлаг
.cell keys  2.B         ; красные кнопки, какими их видели в прошлый раз
; Сценка после промаха: f — бит 0 «разбился», бит 1 «осколки»; m — какой шаг у мышки: 1, 2, 4, 8.
.cell fR    2.0
.cell mR    6.0
.cell fL    2.3
.cell mL    6.3
.cell scene 6.6         ; сколько ударов осталось до конца сценки, 0 — идёт игра
.cell gap   6.7         ; через сколько ударов новый кристалл (на часах — через сколько секунд)
.cell cat   2.5         ; сколько секунд кот ещё посидит, 0 — его нет
; Картинки, которые считаются заранее.
.cell mode  3.0         ; бит 0 «игра А», бит 1 «игра Б», бит 3 «игра идёт»; 0 — часы
.cell clk   3.9         ; бит 0 «1» перед часами, бит 1 утро, бит 2 вечер, бит 3 двоеточие
.cell pet   3.A         ; кот: бит 0 виден, бит 1 лапа вверх, бит 2 лапа вниз
.cell marks 3.B         ; промахи для стекла, в половинках: 2, 4, 6 — один, два, три
; Звук.  Нота звучит len кругов, потом к её номеру прибавляется dir, и так до ноты 0.
.cell len   0.0         ; сколько кругов осталось этой ноте
.cell note  0.1         ; 0 тишина, 1 — 2048 Гц, 2 — 1638, 3 — 1365, 4 — 1092, 5 — 819, 6 — 683, 7 — 546
.cell dir   0.2         ; куда идти: 15 — к высоким, 1 — к низким
.cell nlen  0.3         ; сколько кругов звучат следующие ноты, без одного
; Остальное.
.cell cnt   1.0         ; сколько кругов до следующего удара
.cell miss  1.1         ; промахи в половинках
.cell slow  1.2         ; темп: сколько кругов в ударе
.cell rest  1.3         ; какая лента отдыхает в игре А
.cell rnd1  1.C         ; случайные числа
.cell rnd2  5.C
.cell hold  0.4         ; красную кнопку на часах держат: сколько ещё ждать до повтора
.cell held  0.5         ; 0 — красные отпущены, 1 — уже держат, 2 — нажали ещё в игре, на часах не считается
.cell seen  2.7         ; серые кнопки, какими их видели в прошлый раз, пока игра не идёт
.cell work  0.6         ; для разбора кнопок

; ---------------------------------------------------------------------------------------------------- подпрограммы, страница 16
; Вызов отсюда стоит один байт, поэтому здесь самые нужные.

.part out fast
; Одна группа экрана.  В A — сумма ПОГАШЕННЫХ фигурок (бит 0 — 1, бит 1 — 2, бит 2 — 4, бит 3 — 8): так картинка собирается короче.
; WS пишет бит 3 единицей, WR — нулём.  Возвращает A = 0, готовый для следующей группы.
        COMA
        ADX  8
        TR   ou1
        WS
        LAX  0
        RTN
ou1:    WR
        LAX  0
        RTN

.part turn fast
; Следующая лента по кругу: 1, 2, 4, 8, снова 1.  Берёт номер из ячейки B, отдаёт в A.
        LDA  0
        ADD
        TA0
        RTN
        LAX  1
        RTN

.part bump fast
; Прибавить один к десятичной цифре счёта.  Пустое место (11) считается нулём.  Если было 9 — станет 0, и следующая команда пропустится.
        LAX  11
        TAM
        TR   bu1
        LAX  0
        EXC  0
bu1:    LAX  6
; Вход incm: то же для цифры с любым краем, в A лежит 15 минус самая большая цифра.
incm:   SC
        ADDC
        TR   bu2
        LAX  0
        EXC  0
        RTNS
bu2:    LAX  1
        ADD
        EXC  0
        RTN

.part roll fast
; Сдвинуть ленту на одно место.  B — на ячейке G этой ленты, C = 1 — наверх ложится новый кристалл.
; Если кристалл упал с края, следующая команда пропустится.
        LDA  0
        ADDC                    ; удвоить — значит сдвинуть; нижний уходит в перенос
        SKIP
        EXC  0
        SBM                     ; край ленты
        LAX  0
        TC
        LAX  1
        EXC  0
        TA0
        RTNS
        RTN

.part zero fast
; Стереть ячейки от B вниз до цифры 0.
        LAX  0
        EXCD 0
        TR   zero
        RTN

.part wait fast
; Горка для точных задержек: wN тратит N + 2 такта вместе с вызовом.
w9:     SKIP
        SKIP
        SKIP
w6:     SKIP
        SKIP
w4:     SKIP
w3:     SKIP
w2:     SKIP
w1:     SKIP
w0:     RTN

; ---------------------------------------------------------------------------------------------------- включение и пробуждение

.part power page=15
.org
; Сюда кристалл приходит после включения.  В памяти мусор: всё стереть, включить стекло, начать секунду с нуля и зажечь все фигурки.
        RMF                     ; несколько тихих команд после сброса
        RC
        LBL  0.0
        RMF
        SKIP
        SKIP
        SKIP
        SKIP
        LBL  0.C                ; пять банков памяти по тринадцать ячеек
        CALL zero
        LBL  1.C
        CALL zero
        LBL  2.C
        CALL zero
        LBL  3.C
        CALL zero
        LBL  4.C
        CALL zero
        LAX  8
        AT   belt
        EXC  0
        LAX  8
        AT   tray
        EXC  0
        LAX  1
        ATBP                    ; сброс этот регистр не трогает, в нём что угодно.  Бит 0 включает стекло, бит 3 гасит
        IDIV
        TIS                     ; IDIV сам поднимает признак секунды: снять
        SKIP
        GO   lamps

.part lamps
; Все 72 фигурки разом: сразу видно, целы ли стекло и схема.  Погаснут сами, когда кончится секунда.  Так бывает после включения и по кнопке «будильник».
lamps:  COUNT 8
        LAX  15
la1:    WS
        DECB
        TR   la1
        TW
        GO   idle

.part wake page=0
.org
; Сюда кристалл приходит после сна.  Регистры пусты, память цела.  Разбудила или секунда, или кнопка.
        TIS
        TR   wk1
        GO   idle
wk1:    GO   tick

; ---------------------------------------------------------------------------------------------------- часы

.part tick
; Прошла секунда: сдвинуть время.
tick:   AT   sec0
        LAX  6
        CALL incm
        TR   tk1
        LBL  sec1
        LAX  10
        CALL incm
        TR   tk1
        AT   min0
        LAX  6
        CALL incm
        TR   tk1
        DECB!
        LAX  10       @min1
        CALL incm
        TR   tk1
        DECB!
        LAX  4        @hour
        CALL incm
        TR   tk1
        DECB!
        LDA  0        @pm
        COMA                    ; утро сменяется вечером, вечер утром
        EXC  0
tk1:    AT   mode
        LDA  0
        TA0
        TR   tk2
        GO   show               ; идут часы
tk2:    TM   3
        TR   tk3
        GO   catsec             ; идёт игра
; Игра кончилась: раз в секунду мигают промахи (6 — видны все три, 9 — ни одного).
tk3:    AT   marks
        LDA  0
        COMA
        EXC  0
        GO   draw

.part show
; Пока идут часы, робот каждую секунду поворачивается к следующей ленте, а все ленты делают шаг.
; Раз в семь секунд сверху ложится кристалл — на ту ленту, у которой робот окажется ровно через пять секунд.  Поэтому он никогда не промахивается.
show:   AT   tray
        CALL turn
        EXC  0
sh1:    AT   belt
        CALL turn
        EXC  0
        LDA  0
        EXBLA
        RC            @G1|G2|G4|G8
        CALL roll
        SKIP
        AT   belt
        TM   3                  ; четвёртая лента последняя
        TR   sh1
        LBL  gap
        LDA  0
        ADX  15
        TR   sh2
        EXC  0
        GO   face
sh2:    LAX  6
        EXC  0
        AT   tray
        CALL turn
        EXBLA
        SM   0        @G1|G2|G4|G8
        GO   face

.part face
; Время -> цифры и знаки стекла.
face:   AT   hour
        LDA  1
        ADX  6        @D1
        TR   fa1
        TR   fa3                ; 10 и 11 часов: впереди «1», дальше 0 или 1
fa1:    ADX  10                 ; вернуть, что было
        TA0
        TR   fa2
        LAX  2                  ; 0 часов пишется как 12
        TR   fa3
fa2:    EXC  1                  ; от 1 до 9
        LAX  2        @hour
        TR   fa4
fa3:    EXC  1
        LAX  3        @hour
fa4:    DECB!                   ; в A складываются знаки: «1» — 1, утро — 2, вечер — 4, двоеточие — 8
        TM   0        @pm
        TR   fa5
        ADX! 2
fa5:    AT   sec0
        TM   0
        ADX! 8                  ; двоеточие горит в чётные секунды
        AT   clk
        EXC  0
        AT   min1
        LDA  1
        EXC  1        @D2
        INCB!
        LDA  1        @min0
        EXC  1        @D3
        GO   draw

; ---------------------------------------------------------------------------------------------------- картинка на стекле
; Экран — это два ряда по девять групп, в группе четыре фигурки.  Группы вдвигаются по одной.  Сначала ряд H1, команда TW выставляет его на
; стекло, потом ряд H2.  Всё вместе занимает 275 тактов, 1/60 секунды: жидкие кристаллы не успевают этого заметить.
; Проверка TM пропускает сложение, если фигурка горит: в A копятся погашенные.

.part draw hi
draw:   LAX  0
        AT   fR                 ; H1, группа 0: справа разбился, мышка 2, 3, 1
        TM   0
        ADX! 1
        SBM
        TM   1        @mR
        ADX! 2
        TM   2
        ADX! 4
        TM   0
        ADX! 8
        CALL out
        AT   tray               ; группа 1: дуршлаг слева внизу, робот влево, вечер, дуршлаг справа внизу
        TM   2
        ADX! 1
        TM   0
        ADX! 8
        TM   3
        TR   dr1
        TR   dr2
dr1:    TM   2
        ADX! 2
dr2:    AT   clk
        TM   2
        ADX! 4
        CALL out
        LBL  E4                 ; группа 2: слева внизу край, мышка 4, «игра А», осколки слева
        TM   0
        ADX! 1
        DECB!
        TM   3        @mL
        ADX! 2
        RBM
        TM   1        @fL
        ADX! 8
        AT   mode
        TM   0
        ADX! 4
        CALL out
        LBL  G8                 ; группа 3: слева вверху 2 и 3, слева внизу 1 и 2
        TM   1
        ADX! 1
        TM   2
        ADX! 2
        LBL  G4
        TM   0
        ADX! 4
        TM   1
        ADX! 8
        CALL out
        GO   draw2

.part draw2 hi
draw2:  AT   clk                ; группа 4: «1», утро, колокольчик вверху, лапа с колокольчиком внизу
        TM   0
        ADX! 1
        TM   1
        ADX! 2
        AT   pet
        TM   1
        ADX! 4
        TM   2
        ADX! 8
        CALL out
        COMCN                   ; группы 5, 6, 7: цифры.  Вид цифр знает сам процессор, у ряда H1 своя таблица
        AT   D1
        LDA  0
        DTW
        INCB!
        LDA  0        @D2
        DTW
        INCB!
        LDA  0        @D3
        DTW
        COMCN
        LAX  0
        LBL  G1                 ; группа 8: справа внизу 3 и 1, справа вверху 4 и 3
        TM   2
        ADX! 1
        TM   0
        ADX! 2
        INCB!
        TM   3        @G2
        ADX! 4
        TM   2
        ADX! 8
        CALL out
        TW                      ; ряд H1 готов
        AT   fR                 ; H2, группа 0: осколки справа, «игра Б», мышка 4, справа внизу край
        TM   1
        ADX! 1
        SBM
        TM   3        @mR
        ADX! 4
        INCB!
        TM   0        @E1
        ADX! 8
        AT   mode
        TM   1
        ADX! 2
        CALL out
        GO   draw3

.part draw3 hi
draw3:  LBL  mL                 ; группа 1: мышка 1, дуршлаг слева вверху, робот вправо, дуршлаг справа вверху
        TM   0
        ADX! 1
        AT   tray
        TM   3
        ADX! 2
        TM   1
        ADX! 8
        TM   1
        TR   dr3
        TR   dr4
dr3:    TM   0
        ADX! 4
dr4:    CALL out
        LBL  G4                 ; группа 2: слева внизу 4, мышка 3 и 2, слева разбился
        TM   3
        ADX! 1
        SBM
        DECB!
        TM   2        @mL
        ADX! 2
        TM   1
        ADX! 4
        RBM
        TM   0        @fL
        ADX! 8
        CALL out
        LBL  G4                 ; группа 3: слева вверху 1, 4, край, слева внизу 3
        TM   2
        ADX! 8
        LBL  G8
        TM   0
        ADX! 1
        TM   3
        ADX! 2
        SBM
        TM   0        @E8
        ADX! 4
        CALL out
        AT   pet                ; группа 4: промахи 3 и 2, лапа вверх, кот
        TM   1
        ADX! 4
        TM   0
        ADX! 8
        AT   marks
        TM   2
        ADX! 2
        TM   2                  ; третий виден, когда стоят оба бита: 6 или 7
        TR   dr5
        TM   1
dr5:    ADX! 1
        CALL out
        GO   draw4

.part draw4 hi
draw4:  SMF                     ; группы 5, 6, 7: снова цифры.  Бит 0 при каждой свой: двоеточие, первый промах, справа вверху 1
        AT   clk
        TM   3
        RMF
        AT   D1
        LDA  0
        DTW
        SMF
        AT   marks
        TM   2
        TR   dr6
        TR   dr7
dr6:    TM   1
        RMF
dr7:    AT   D2
        LDA  0
        DTW
        SMF
        LBL  G2
        TM   0
        RMF
        AT   D3
        LDA  0
        DTW
        LAX  0
        LBL  G1                 ; группа 8: справа внизу 4 и 2, справа вверху край и 2
        TM   3
        ADX! 1
        TM   1
        ADX! 2
        INCB!
        TM   1        @G2
        ADX! 8
        SBM
        TM   0        @E2
        ADX! 4
        CALL out
        AT   mode               ; картинка готова.  Кто просил — игра или часы?
        TM   3
        TR   dr8
        GO   drawn
dr8:    GO   idle

; ---------------------------------------------------------------------------------------------------- сон и кнопки, пока игра не идёт

.part idle
; Уснуть, если ни одна кнопка не нажата.  Обе строки кнопок включены сразу, поэтому разбудит любая.
idle:   LAX  2
        ATR
        SKIP
        SKIP
        KTA
        TA0
        TR   id2
        LBL  held
        LDA  0
        TA0
        TR   id3
id1:    LBL  seen               ; всё отпущено: следующее нажатие будет новым
        LAX  0
        EXC  0
        CEND
id2:    GO   down
id3:    CALL pause              ; красную кнопку только что отпустили; подождём, не дребезг ли это
        KTA
        TA0
        TR   id2
        LBL  held
        LAX  0
        EXC  0
        TR   id1

.part down
; Что-то нажато.  Серая кнопка действует один раз, в тот миг, когда её нажали.  Красная нужна только часам: первый раз она действует сразу,
; потом почти через полсекунды, потом семь-восемь раз в секунду.  За серыми и красными следим порознь, поэтому они друг другу не мешают.
down:   LAX  6
        ATR
        LBL  seen
        KTA
        TAM
        TR   dn1
        LAX  10
        ATR
        LBL  work
        KTA
        EXC  0
        LDA  0        @work
        LBL  held
        TA0
        TR   dn2
        LAX  0                  ; красные отпущены
        EXC  0
dn0:    CALL pause
        CALL pause
        GO   wake               ; по дороге заглянуть, не прошла ли секунда
dn1:    EXC  0        @seen     ; серую нажали или отпустили
        GO   press
dn2:    LDA  0        @held
        TA0
        TR   dn3
        LAX  1                  ; красную только что нажали
        EXC  0
        DECB!
        LAX  12       @hold
        TR   dn6
dn3:    TM   1        @held
        TR   dn4
        TR   dn0                ; её держат ещё с игры: ждём, пока отпустят, иначе собьются часы
dn4:    DECB!
        LDA  0        @hold
        ADX  15
        TR   dn5
        EXC  0
        TR   dn0
dn5:    LAX  3
dn6:    EXC  0        @hold
        GO   red

.part pause
; Подпрограмма: подождать 1/60 секунды.
pause:  COUNT 7
        LAX  0
pa1:    ADX  1
        TR   pa1
        DECB
        TR   pa1
        RTN

.part press
; Серые кнопки переменились, что теперь нажато — в ячейке seen.
press:  TM   2        @seen
        TR   pr1
        GO   startA
pr1:    TM   1
        TR   pr2
        GO   startB
pr2:    TM   3
        TR   pr3
        GO   lamps              ; «будильник»: проверка стекла
pr3:    TM   0
        TR   pr4
        AT   mode
        LDA  0
        TA0
        TR   pr5
pr4:    GO   idle
pr5:    GO   clock              ; на стекле счёт: «время» возвращает часы

.part red
; Красная кнопка, что нажато — в ячейке work.  На часах правая верхняя прибавляет минуту, левая верхняя — час.
red:    AT   mode
        LDA  0
        TA0
        TR   rd2                ; на стекле счёт
        LBL  work
        TM   1
        TR   rd1
        GO   setmin
rd1:    TM   3
        TR   rd2
        GO   sethour
rd2:    GO   idle

.part setmin
; Правая верхняя кнопка: минута вперёд, секунды с нуля.  Часы при этом не трогаем: так удобнее ставить.
setmin: AT   sec0
        LAX  0
        EXC  0
        LBL  sec1
        LAX  0
        EXC  0
        IDIV
        TIS
        SKIP
        AT   min0
        LAX  6
        CALL incm
        TR   se1
        DECB!
        LAX  10       @min1
        CALL incm
        SKIP
se1:    GO   face

.part sethour
; Левая верхняя: час вперёд.
sethour: AT  hour
        LAX  4
        CALL incm
        TR   se2
        DECB!
        LDA  0        @pm
        COMA
        EXC  0
se2:    GO   face

.part clock
; С игры на часы: убрать кристаллы, промахи, кота и слово «игра».
clock:  LBL  2.8
        CALL zero
        LBL  4.8
        CALL zero
        AT   mode
        LAX  0
        EXC  0
        AT   pet
        LAX  0
        EXC  0
        AT   marks
        LAX  0
        EXC  0
        AT   belt
        LAX  8
        EXC  0
        LBL  held               ; если красную кнопку ещё держат, часы она не тронет
        LAX  2
        EXC  0
        GO   face

; ---------------------------------------------------------------------------------------------------- игра

.part start
; Новая игра.  Дуршлаг остаётся там, где робот стоял; отдыхать начинает лента, на которую он посмотрел бы следующей.
startA: LAX  SLOWA              ; игра А
        LBL  slow
        EXC  0
        LAX  9
        TR   go1
startB: LAX  SLOWB              ; игра Б: сразу быстрее, и работают все ленты
        LBL  slow
        EXC  0
        LAX  10
go1:    AT   mode
        EXC  0
        LBL  2.8                ; ленты, кот, осколки и ячейка seen: если серую кнопку нажмут под самый конец игры, это будет новое нажатие
        CALL zero
        LBL  4.8                ; края лент, мышки, сценка
        CALL zero
        LBL  miss
        LAX  0
        EXC  0
        AT   tray
        CALL turn
        LBL  rest
        EXC  0
        AT   D1
        LAX  11
        EXCI! 0
        LAX  11       @D2
        EXCI! 0
        LAX  0        @D3
        EXC  0
        AT   clk
        LAX  0
        EXC  0
        AT   keys
        LAX  0
        EXC  0
        LBL  scene              ; первый удар долгий, как в сценке: пусть доиграет музыка
        LAX  1
        EXC  0
        LAX  10
        ATR
        GO   hello

.part round hi
; Круг игры, около 230 тактов.  Сначала отрезок звука или такой же отрезок тишины, потом проверки (кусок tail).
round:  AT   len
        LDA  0
        ADX  15
        TR   ro2                ; нота кончилась или звука нет
        EXC  0
        INCB!
ro1:    LAX  10       @note
        TM   2
        TR   ro4
        GO   low
ro4:    GO   high
ro2:    INCB!
        LDA  0        @note
        TA0
        TR   ro3
ro5:    LAX  10                 ; тишина: 15 раз по 13 тактов
        ATR
        COUNT 14
ro6:    CALL w9
        DECB
        TR   ro6
        LAX  6                  ; включить строку серых кнопок
        ATR
        GO   tail
ro3:    INCB!                   ; следующая нота
        ADD           @dir
        DECB!
        EXC  0        @note
        RM   3                  ; 8 и 0 — конец звука
        LDA  0
        TA0
        TR   ro7
        TR   ro5
ro7:    INCB!
        INCB!
        LDA  0        @nlen
        AT   len
        EXC  0
        INCB!
        TR   ro1

.part tail hi
; Проверки в конце круга: серые кнопки, секунда, красные кнопки, не пора ли бить.  Тон в это время молчит, поэтому они стоят вплотную.
tail:   KTA                     ; после тона в R стоит 5, после тишины 6: обе включают серые кнопки
        TA0
        TR   ta1
ta0:    LAX  10
        ATR                     ; теперь красные
        TIS
        TR   ta2
drawn:  KTA                     ; сюда же приходят, когда картинка готова
        AT   keys
        TAM
        TR   ta3
same:   AT   cnt
        LDA  0
        ADX  15
        TR   ta4
        EXC  0
        GO   round
ta1:    GO   grey
ta2:    GO   tick
ta3:    RC                      ; C = 0: если кнопку просто отпустили, рисовать нечего
        GO   choose
ta4:    GO   beat

.part grey hi
; Нажата серая кнопка.  Во время игры работает только «время».
grey:   LBL  work
        EXC  0
        TM   0
        TR   gr1
        GO   clock
gr1:    GO   ta0

.part choose
; Красные кнопки изменились, в A — новое состояние.  Дуршлаг идёт к нажатой кнопке.  Если их несколько, та, где он уже стоит, не в счёт:
; так побеждает последняя.
choose: EXC  0        @keys
        LDA  0
        LBL  work
        EXC  0
ch1:    TM   3
        TR   ch2
        RM   3
        LAX  8
        TR   ch5
ch2:    TM   2
        TR   ch3
        RM   2
        LAX  4
        TR   ch5
ch3:    TM   1
        TR   ch4
        RM   1
        LAX  2
        TR   ch5
ch4:    TM   0
        TR   ch7
        RM   0
        LAX  1
ch5:    AT   tray
        TAM
        TR   ch6
        LBL  work
        TR   ch1
ch6:    EXC  0                  ; новое место: сразу показать
        TC
        TR   ch9
        AT   cnt                ; картинка посреди удара занимает почти полтора круга: один вычесть, чтобы не сбить ритм
        LDA  0
        ADX  15
        TR   ch9
        EXC  0
ch9:    GO   draw
ch7:    TC                      ; нового места нет
        TR   ch8
        GO   same
ch8:    GO   draw

.part beat
; Удар.  Приходит очередь следующей ленты, и её кристаллы сдвигаются на шаг.  Ленты ходят по кругу: отсюда ритм.
beat:   AT   belt
        CALL turn
        EXC  0
        LBL  scene
        LDA  0
        TA0
        TR   be5
        INCB!
        LDA  0        @gap
        ADX  15
        TR   be4
        EXC  0
be1:    RC                      ; сверху ничего
be2:    AT   belt
        LDA  0
        EXBLA
        CALL roll     @G1|G2|G4|G8
        TR   be3
        GO   fell
be3:    LDA  0        @E1|E2|E4|E8          ; остался ли на ленте кто-нибудь
        TA0
        TR   be6
        RBM
        LDA  0        @G1|G2|G4|G8
        TA0
        TR   be6
        GO   finish             ; лента пуста: тишина
be4:    GO   spawn
be5:    GO   scene1
be6:    GO   click

.part spawn
; Пора нового кристалла.  В игре А одна лента отдыхает: её очередь пропускаем.
spawn:  AT   mode
        TM   0
        TR   sp1
        AT   belt
        LDA  0
        LBL  rest
        TAM
        TR   sp1
        GO   be1
sp1:    CALL rand               ; когда следующий: случайно 0-3 удара да ещё 2 (игра Б) или 3 (игра А)
        LBL  gap
        EXC  0
        RM   3
        RM   2
        LBL  slow               ; первые тридцать очков просторнее: ещё 3, 2, 1
        LDA  0
        ADX  5
        LAX  0
        LBL  gap
        ADD
        ADX! 2
        AT   mode
        TM   1
        ADX! 1
        LBL  gap
        EXC  0
        SC                      ; C = 1: положить кристалл наверх
        GO   be2

.part rand
; Подпрограмма: случайное число 0-15 в A.  Складываются два прошлых числа и время в шестнадцатых долях секунды,
; поэтому всё зависит от того, в какой миг нажимали кнопки.
rand:   LBL  rnd1
        DTA
        ADD
        SBM
        ADD           @rnd2
        EXC  0
        RBM
        EXC  0        @rnd1
        SBM
        LDA  0        @rnd2
        RTN

.part fell
; Кристалл скатился с края.  Есть ли под ним дуршлаг?
fell:   AT   belt
        LDA  0
        INCB!
        TAM           @tray
        TR   fe5
        AT   D3                 ; поймал: очко
        CALL bump
        TR   fe4
        LBL  rest               ; десяток: отдыхает другая лента, темп выше
        CALL turn
        EXC  0
        LBL  slow
        LAX  FAST
        TAM
        TR   fe1
        TR   fe2
fe1:    LDA  0
        ADX  15
        SKIP
        EXC  0
fe2:    AT   D2
        CALL bump
        TR   fe4
        LBL  slow               ; сотня: передышка
        LDA  0
        ADX! BREATH
        EXC  0
        AT   D1
        CALL bump
        TR   fe6
        LAX  11                 ; было 999: счёт с начала
        EXCI! 0
        LAX  11       @D2
        EXC  0
        GO   forgive
fe6:    LAX  2                  ; 200 и 500 очков: промахи прощены
        TAM
        TR   fe3
        GO   forgive
fe3:    LAX  5
        TAM
        TR   fe4
        GO   forgive
fe4:    GO   catch
fe5:    GO   lost

.part forgive
; Прощение: промахов больше нет.
forgive: LBL miss
        LAX  0
        EXC  0
        GO   bonus

.part lost
; Мимо.  Кристалл разбивается, ленты пустеют, сейчас прибежит мышка.
lost:   AT   pet
        TM   0
        TR   lo1
        LAX  1                  ; кот видел: считается половинка
        TR   lo2
lo1:    LAX  2
lo2:    LBL  miss
        ADD
        EXC  0
        LBL  2.8
        CALL zero               ; ленты и кот
        LBL  4.8
        CALL zero               ; края лент и мышки
        AT   belt
        LDA  0
        ADX  12
        TR   lo3
        LBL  fL
        TR   lo4
lo3:    AT   fR
lo4:    LAX  3        @fR|fL
        EXC  0
        LBL  scene
        LAX  6
        EXCI! 0
        LAX  2        @gap
        EXC  0
        LBL  miss
        LAX  10
        RC
        ADDC
        TR   lo5
        LAX  6                  ; третий промах; больше шести половинок не бывает
        EXC  0        @miss
        GO   over
lo5:    GO   drop

.part scene1
; Сценка после промаха, удар за ударом: 5 — осколки лежат; 4, 3, 2, 1 — мышка бежит; 0 — всё убрано.
scene1: ADX  15       @scene
        SKIP
        EXC  0
        LAX  5
        TAM
        TR   sc1
        AT   cnt                ; осколки ещё лежат: картинка та же, и звук прерывать незачем
        LAX  15
        EXC  0
        GO   drawn
sc1:    LBL  mR
        CALL scamp
        LBL  mL
        CALL scamp
        LBL  scene
        LDA  0
        TA0
        TR   sc3
        LBL  miss               ; мышка убежала
        LAX  10
        RC
        ADDC
        TR   sc2
        AT   mode               ; промах был третий: игра окончена
        RM   3
        AT   marks
        LAX  6
        EXC  0
        GO   draw
sc2:    GO   finish
sc3:    GO   patter

.part scamp
; Подпрограмма: мышка делает шаг.  B — на ячейке m; в банке 2 под той же цифрой — ячейка f этой стороны.
scamp:  LDA  0        @mR|mL
        ADD
        EXC  0
        ADX  8                  ; в A прежний шаг; если это был последний, убрать осколки
        TR   mo1
        RBM
        LAX  0        @fR|fL
        EXC  0
        RTN
mo1:    RBM
        TM   0        @fR|fL
        RTN
        RM   0                  ; осколки улеглись, появляется мышка
        SBM
        SM   0        @mR|mL
        RTN

.part catsec
; Кошка.  Сидит восемь секунд.  Пока её нет, каждую секунду жребий: один к тридцати двум.
catsec: LBL  cat
        LDA  0
        TA0
        TR   ca2
        CALL rand
        TA0
        TR   ca1
        CALL rand
        ADX  8
        TR   ca1
        LBL  cat
        LAX  8
        EXC  0
ca1:    GO   drawn
ca2:    ADX  15
        SKIP
        EXC  0
        TR   ca1

.part finish
; Конец удара: сколько кругов ждать следующего; мигание промахов и кота; кнопки; картинка.
finish: LBL  scene
        LDA  0
        TA0
        TR   fi1
        LBL  slow
        LDA  0
        TR   fi2
fi1:    LAX  15                 ; сценка всегда идёт одинаково
fi2:    AT   cnt
        EXC  0
        AT   belt
        LDA  0
        ADX  12
        TR   fi3
        LAX  3                  ; очередь левых лент: лапа вверх, половинка промаха видна
        AT   pet
        EXC  0
        LAX  1
        TR   fi4
fi3:    LAX  5                  ; очередь правых: лапа вниз, половинка погасла
        AT   pet
        EXC  0
        LAX  0
fi4:    LBL  miss
        ADD
        AT   marks
        EXC  0
        LBL  cat
        LDA  0
        TA0
        TR   fi5
        AT   pet                ; кота нет, в A как раз 0
        EXC  0
fi5:    SC                      ; C = 1: рисовать, даже если кнопки те же
        KTA
        AT   keys
        TAM
        TR   fi6
        GO   draw
fi6:    GO   choose

; ---------------------------------------------------------------------------------------------------- звук

.part tune
; Подпрограмма: начать звук, все ноты которого длиной A кругов.  Возвращает B на ячейке dir: дальше надо записать, куда идти, и первую ноту.
tune:   AT   len
        EXC  0
        LDA  0
        ADX  15
        SKIP
        LBL  nlen
        EXCD! 0
        RTN           @dir

.part tunes
; Какой звук начать.  A = длина нот, CALL tune, потом куда идти (dir) и с какой ноты (note).  После этого — в конец удара.
click:  AT   len                ; шаг ленты: верхние — «тик», нижние — «так»
        LDA  0
        TA0
        TR   tu9                ; что-то ещё звучит, не перебивать
        INCB!
        LDA  0        @note
        ADX  14
        TR   tu0                ; 0 — тишина, 1 — последняя нота, и она только что кончилась
        TR   tu9                ; дальше будут ещё ноты
tu0:    LAX  1
        CALL tune
        AT   belt
        TM   1
        TR   tu1
        TR   tu2
tu1:    TM   3
        TR   tu3
tu2:    LBL  dir
        LAX  13
        EXCD! 0
        LAX  3
        TR   tu8
tu3:    LBL  dir
        LAX  12
        EXCD! 0
        LAX  4
        TR   tu8
patter: LBL  note               ; мышкины лапки
        LDA  0
        TA0
        TR   tu9
        LAX  1
        CALL tune
        LAX  15
        EXCD! 0
        LAX  1
        TR   tu8
drop:   LAX  9                  ; разбился: вниз, вниз, вниз
        CALL tune
        LAX  1
        EXCD! 0
        LAX  5
        TR   tu8
over:   LAX  15                 ; конец игры: с большей высоты, по ноте на удар
        CALL tune
        LAX  1
        EXCD! 0
        LAX  3
tu8:    EXC  0        @note
tu9:    GO   finish

.part tunes2
; Ещё три звука, устроены так же.
catch:  LBL  slow               ; поймал: два высоких.  В самом быстром темпе короче, чтобы уложиться до следующего удара
        LAX  FAST
        TAM
        TR   tu4
        LAX  2
        TR   tu5
tu4:    LAX  3
tu5:    CALL tune
        LAX  15
        EXCD! 0
        LAX  2
        EXCD! 0       @note
        LAX  1
        EXC  0        @len
        GO   finish
bonus:  LBL  slow               ; промахи прощены: пять нот вверх, по ноте на удар
        LDA  0
        CALL tune
        LAX  15
        EXCD! 0
        LAX  5
        EXC  0        @note
        GO   finish
hello:  LAX  3                  ; начало игры: четыре ноты вверх
        CALL tune
        LAX  15
        EXCD! 0
        LAX  4
        EXC  0        @note
        GO   finish

.part high hi
; Отрезок тона.  Тон делает сама программа: COMA переворачивает A (10 и 5), ATR отдаёт его в R, а на младшем бите R висит пищалка.
; Каждый отрезок кончается на 5: строка серых кнопок уже включена, проверять можно сразу.
high:   TM   1        @note
        TR   hi5
        TM   0
        TR   hi3
        COUNT 10                ; нота 3: переворот каждые 6 тактов, 1365 Гц
hi1:    COMA
        ATR
        CALL w2
        COMA
        ATR
        CALL w2
        COMA
        ATR
        CALL w0
        DECB
        TR   hi1
        GO   tail
hi3:    COUNT 12                ; нота 2: каждые 5 тактов, 1638 Гц
hi4:    COMA
        ATR
        CALL w1
        COMA
        ATR
        CALL w1
        COMA
        ATR
        SKIP
        DECB
        TR   hi4
        GO   tail
hi5:    COUNT 14                ; нота 1: каждые 4 такта, 2048 Гц
hi6:    COMA
        ATR
        CALL w0
        COMA
        ATR
        CALL w0
        COMA
        ATR
        DECB
        TR   hi6
        GO   tail

.part low hi
; То же для низких нот 4-7.
low:    TM   1        @note
        TR   lw5
        TM   0
        TR   lw3
        COUNT 12                ; нота 7: каждые 15 тактов, 546 Гц
lw1:    COMA
        ATR
        CALL w9
        DECB
        TR   lw1
        GO   tail
lw3:    COUNT 14                ; нота 6: каждые 12 тактов, 683 Гц
lw4:    COMA
        ATR
        CALL w6
        DECB
        TR   lw4
        GO   tail
lw5:    TM   0
        TR   lw7
        COUNT 8                 ; нота 5: каждые 10 тактов, 819 Гц
lw6:    COMA
        ATR
        CALL w6
        COMA
        ATR
        CALL w4
        DECB
        TR   lw6
        COMA
        ATR
        GO   tail
lw7:    COUNT 11                ; нота 4: через 7 и 8 тактов, 1092 Гц
lw8:    COMA
        ATR
        CALL w3
        COMA
        ATR
        CALL w2
        DECB
        TR   lw8
        COMA
        ATR
        GO   tail
