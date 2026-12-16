# Курсовая работа по ВС АСОИУ

**Вариант № 16 · Ходина А. П. · группа ИУ5-51Б**

Проект: 16-разрядная система на кристалле (SoC) на языке Verilog:
процессорное ядро, гарвардская память, MMIO-периферия, собственный
кросс-ассемблер, аппаратный ускоритель `PUSH_LOGIC` и игра Sokoban.

Репозиторий: <https://github.com/SachaXoDev/Khodina_IU5-51B_VS_ASOIU_Coursework_2026>

---

## Что сделано

| Уровень | Задача | Реализация | Проверка |
|---|---|---|---|
| «3» | Бинарный поиск, задача № 16 | `asm/grade3_binary_search.asm` | `make sim_grade3` — 3/3 |
| «4» | Контроллер стиральной машины, задача № 23 | `asm/grade4_washing_machine.asm` | `make sim_grade4` — 3/3 |
| «5» | Sokoban, задача № 18, `PUSH_LOGIC` | `asm/grade5_sokoban.asm`, `rtl/push_logic.v` | `make sim_grade5` — 3/3 + endgame 4/4 |
| «5» | Интерактивная игра на RTL-модели | `sim/tb_interactive.v`, `sim/play_rtl.py` | `make play` |
| «5» | Графический мост cocotb + pygame | `sim/test_sokoban_gui.py` | `make play_gui` |

Дополнительно: `make play_emu` — резервная игра на Python-эмуляторе;
`docs/` — РПЗ, презентация, схемы, временные диаграммы.

---

## Требования

- macOS или Linux;
- `iverilog` и `vvp` (Icarus Verilog 13+);
- Python 3;
- `make`.

Проверка:

```bash
iverilog -V
python3 --version
```

На macOS Icarus ставится через Homebrew:

```bash
brew install icarus-verilog
```

---

## Сборка и запуск

Все команды выполняются из корня проекта:

```bash
cd "/Users/sachaxodina/VS_ASOIU_2026/Курсовая работа"
```

### 1. Собрать все прошивки

```bash
make assemble
```

Появятся `firmware/*.hex` и `firmware/*.lst`.

Проверка транслятора и RTL:

```bash
make verify_asm   # 26 контрольных кодов + сверка 5 образов прошивок
make lint         # iverilog -Wall по SoC и основным тестбенчам
```

### 2. Прогнать все тесты

```bash
make sim_all
```

Ожидаемый результат:

```text
BINARY SEARCH SUMMARY: 3/3 cases passed
WASHING MACHINE SUMMARY: 3/3 scenarios passed
SOKOBAN SUMMARY: 3/3 scenarios passed
SOKOBAN STATES SUMMARY: 4/4 scenarios passed
```

Отдельные задачи:

```bash
make sim_grade3   # бинарный поиск
make sim_grade4   # стиральная машина
make sim_grade5   # Sokoban, автоматический тест
```

### 3. Интерактивная игра на RTL-модели

```bash
make play
```

Запускается настоящая Verilog-модель (`vvp sim/tb_interactive.vvp`), а Python
выполняет только роль терминального моста: передаёт нажатия и рисует кадр.

Управление: `W/A/S/D` или стрелки, русская раскладка `ЦФЫВ`; выход — `Q` или
`Ctrl+C`; `R` — начать сначала.

При победе ящик на цели (`GAME_STATUS = 1`), при застревании ящика в углу
(`GAME_STATUS = 2`) выводится сообщение с выбором: `R` — начать сначала,
`Q` — выйти. Клавиша R также сбрасывает игру из любого состояния.

Стартовые позиции выбираются из 32 комбинаций по LFSR `MMIO[0xFF03]`:
игрок — клетки `11..18` (верхний ряд), ящик — `54..57` (ряд 5); они всегда
находятся в разных клетках. После сброса первый старт — игрок 12, ящик 54;
каждый R выбирает новую комбинацию.

### 3.1 Графический вариант (cocotb + pygame)

Второй вариант моста из задания: окно pygame, клавиатура и карта, которую
читает Python из RAM RTL-модели. Процессор по-прежнему исполняет `vvp`.

Первый запуск (создаёт `.venv-gui` и ставит `cocotb` + `pygame-ce`):

```bash
make setup_gui
```

Затем:

```bash
make play_gui
```

Откроется окно 10×10; управление `W/A/S/D` или стрелками, выход — `Q` или
закрытие окна.

![Графический мост cocotb + pygame](docs/sokoban_gui.png) Скрипт `sim/test_sokoban_gui.py` не эмулирует процессор: он
только подаёт `ext_key_data`/`ext_key_strobe` и читает `u_memory.ram`.

### 4. Резервный Python-эмулятор

```bash
make play_emu
```

---

## Структура проекта

```text
rtl/         — синтезируемые модули Verilog
toolchain/   — двухпроходный ассемблер и дизассемблер
asm/         — исходные программы на ассемблере процессора
firmware/    — .hex и .lst, данные для RAM
sim/         — тестбенчи, интерактивные скрипты, VCD
docs/        — РПЗ, презентация, схемы, демонстрация
Makefile     — сборка, тесты и запуск
```

Ключевые файлы:

- `rtl/soc_top.v` — верхний уровень SoC;
- `rtl/cpu_core.v` — процессорное ядро и FSM;
- `rtl/push_logic.v` — аппаратный ускоритель Sokoban;
- `rtl/mmio.v` — UART, клавиатура, LEDs, таймер;
- `toolchain/assembler.py` — ассемблер;
- `sim/tb_interactive.v` — мост «терминал ↔ RTL»;
- `sim/play_rtl.py` — запуск интерактивной игры.

---

## Документы

- `docs/ISA_MANUAL.md` — спецификация ISA процессора, синхронизированная с RTL и РПЗ;
- `docs/Ходина_ИУ5_51Б_РПЗ_ВС_АСОИУ_Вариант16.docx` / `.pdf` — РПЗ;
- `docs/Демонстрация_работы_Вариант16.pdf` — примеры «до → этапы → после»;
- `docs/Презентация_защита_Вариант16.pptx` / `.pdf` — презентация к защите;
- `docs/Печать_титул_задание_календарный_план.pdf` — листы для печати;
- `docs/architecture_variant2.png` — схема архитектуры;
- `docs/waveform_binary_search.png`, `docs/waveform_sokoban_input.png` — временные диаграммы.

---

## Проверки, которые можно повторить

```bash
make verify_asm
make lint
make sim_grade3 | tee grade3.log
make sim_grade4 | tee grade4.log
make sim_grade5 | tee grade5.log
make sim_all    | tee all_tests.log
```

Тестбенчи печатают пошаговый протокол: для поиска — `LOW/HIGH/MID/A[MID]`,
для стиральной машины — этап/LED/таймер, для Sokoban — клавиша/позиция/
счётчик/победа.

---

## Волновые диаграммы

После `make sim_all` создаются VCD-файлы:

- `sim/waveform_binary_search.vcd`
- `sim/waveform_washing_machine.vcd`
- `sim/waveform_sokoban.vcd`

Открыть в GTKWave:

```bash
gtkwave sim/waveform_binary_search.vcd
```

Если GTKWave нет (например, Apple Silicon), подойдёт Surfer — он читает те же VCD:

```bash
brew install surfer
surfer sim/waveform_binary_search.vcd
```

Готовые PNG-диаграммы лежат в `docs/waveform_binary_search.png` и
`docs/waveform_sokoban_input.png`, они же вставлены в РПЗ.

---

## Ограничения

- ядро многотактное, без конвейера и кэша;
- ресурсы LUT/FF и Fmax в РПЗ — оценка, полный синтез в рамках работы не
  выполнялся;
- автоматические тесты покрывают по три сценария на задачу, а не все
  возможные игровые ситуации.
