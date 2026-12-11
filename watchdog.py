# START_MODULE_CONTRACT
#   PURPOSE: Сторож пульта: если пульт умер (heartbeat устарел), поставить игру на паузу щелчком по кнопке «II».
#   SCOPE: Только слежение за heartbeat и один идемпотентный щелчок по «II». Пробел не шлёт, решений о снятии паузы не принимает.
#   DEPENDS: M-CAPTURE (find_window, real_click)
#   LINKS: V-M-WATCHDOG
# END_MODULE_CONTRACT
#
# START_MODULE_MAP
#   main - цикл: каждые CHECK_EVERY секунд сверить heartbeat; устарел дольше STALE_AFTER — один real_click(hwnd, 23, 24)
# END_MODULE_MAP
"""Сторож пульта GemCraft: при пропаже heartbeat ставит игру на паузу.

Запускать отдельным процессом (Task Scheduler «GemCraftWatchdog»), независимо от пульта:
  pythonw watchdog.py

Пульт (panel.py) пишет waves/heartbeat каждый кадр. Если пульт умер — файл перестаёт
обновляться, сторож через STALE_AFTER секунд щёлкает «II» (идемпотентно) и развзводится
до возврата heartbeat. Пробел не шлём: он переключатель и опасен.
"""
import json, sys, time
from pathlib import Path

from capture import find_window, real_click

HERE = Path(__file__).parent
CFG = HERE / "digit_grab.json"

CHECK_EVERY = 2.0   # секунд между проверками
STALE_AFTER = 5.0   # heartbeat старше этого — пульт мёртв
PAUSE_X, PAUSE_Y = 23, 24  # кнопка «II» (SPEED_X[0], SPEED_Y в detectors.py)


def heartbeat_age():
    hb = HERE / "waves" / "heartbeat"
    try:
        if not hb.exists():
            return None  # пульт ещё ни разу не писал — не трогаем
        return time.time() - float(hb.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None


def log(text):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), "СТОРОЖ", text, flush=True)
    try:
        with open(HERE / "waves" / "watchdog.log", "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}\t{text}\n")
    except OSError:
        pass


def main():
    cfg = json.loads(CFG.read_text(encoding="utf-8")) if CFG.exists() else {}
    title = cfg.get("title", "GemCraft Chasing Shadows")
    hwnd = find_window(title)
    if hwnd is None:
        log(f"окно «{title}» не найдено — сторож ждёт, ничего не жмёт")
    armed = True  # можно щёлкнуть при следующем устаревании
    while True:
        try:
            age = heartbeat_age()
            if age is not None and age > STALE_AFTER:
                if hwnd is None:  # окно могло появиться позже
                    hwnd = find_window(title)
                if hwnd is not None and armed:
                    real_click(hwnd, PAUSE_X, PAUSE_Y)
                    log(f"heartbeat устарел ({age:.0f} с) — щелчок по «II», игра на паузе")
                    armed = False
            else:
                armed = True  # пульт жив (или ещё не писал) — перевзвод
        except Exception as e:
            log(f"ошибка цикла: {e}")
        time.sleep(CHECK_EVERY)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "once":
        # разовая проверка для самодиагностики: напечатать возраст heartbeat
        print(heartbeat_age())
    else:
        main()
