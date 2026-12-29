; Первая программа: робот поворачивается раз в секунду.
; Собрать: node asm.js robot.asm robot.bin    Запустить: кнопка «Открыть свой файл» на странице.

.part start page=15             ; кристалл всегда начинает со страницы 15
.org                            ; и с её первого места
        LAX  1
        ATBP                    ; включить экран

; Картинка собирается по четыре фигурки: девять групп для электрода H1, потом девять для H2.
left:   COUNT 0
        CALL zeros              ; группа 0 пустая
        LAX  2
        WR                      ; группа 1, бит 1: робот смотрит влево
        COUNT 6
        CALL zeros              ; группы 2-8 пустые
        TW                      ; всё это уходит на H1
        COUNT 8
        CALL zeros              ; на H2 пусто
w1:     TIS                     ; секунда прошла?  Нет — следующая команда пропускается
        TR   right
        TR   w1

right:  COUNT 8
        CALL zeros
        TW                      ; на H1 пусто
        COUNT 0
        CALL zeros
        LAX  4
        WR                      ; группа 1, бит 2 на H2: робот смотрит вправо
        COUNT 6
        CALL zeros
w2:     TIS
        TR   left
        TR   w2

.part zeros fast                ; выдать BL + 1 пустых групп
        LAX  0
z1:     WR
        DECB                    ; BL стал 15 — следующая команда пропускается
        TR   z1
        RTN
