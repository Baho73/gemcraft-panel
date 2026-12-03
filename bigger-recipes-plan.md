# Поиск рецептов >6.45M — итог по таблицам и плану

Дата: 3 декабря 2026. Задача: найти combine-рецепты больше 6454089 до cost 1e40, слотов ≤36.

## Что сделано

1. Переписал `recipe-opt` на Rust с Pareto-пулом по (leech, blood), |Δgrade|≤2, 2D-компрессией как в gemforce.
2. Проверил масштабируемость: DP до 2048 = 283 секунды. Экстраполяция на 6.45M ~89 лет. **Нереально в лоб.**
3. Скачал публичные таблицы [gemforce-tables](https://github.com/gemforce-team/gemforce-tables):
   - `table_mgcappr` (combine appr): до **32768**
   - `table_mgcomb.d` (combine, 7 частей, 321MB): до **524288**
   - `table_mgcexact.d`: до 2048
   - `table_mgsexact` (spec): 35MB
4. Прочитал полную combine-таблицу до 524288, сверил Growth — совпадает с моделью.

## Ключевой факт

**Публичные таблицы идут максимум до 524288.** Рецепты 3M / 6.45M / 8.4M авторы строили на **приватных полных таблицах**, которые не выложены. Публично доступны только готовые рецепты (`gem-recipes/gccs/managem-combine/mc*.txt`), но не таблицы для их воспроизводства или расширения.

Лучший рецепт в публичной таблице (до 524288): cost 32755–32768, Growth ≈ 0.644245. Это **ниже** 6454089 (0.647338) — потому что таблица обрывается раньше.

## Пути дальше

### А. Запросить приватные таблицы у автора (выбран)
12345ieee (Andrea Stacchiotti) в README gemforce писал: «if someone wishes I can make them available». Контакты:
- GitHub issues: https://github.com/gemforce-team/gemforce/issues
- Armor Games / Steam: 12345ieee

Запрос: полные таблицы `table_mgcomb` / `table_mgcappr` за пределами 524288, чтобы строить рецепты >6.45M самостоятельно через `mgquery-alone`.

### Б. Строить DP инкрементально от 524288
Сохранять пул на диск, продолжать фоном. Сложность O(N²·K²), от 524288 до 6.45M — ~12× по N, ~144× по времени относительно уже пройденного. Авторы оставляли сервер на пол-рождества чтобы дойти до 1024 spec. Для combine до 6M+ — недели/месяцы фона.

### В. Остановиться на 6454089
Выигрыш от больших рецептов мал: тренд Growth насыщается (~0.6474 на 12–20M, +0.06…0.09% к 3M). Затраты огромны. Практически 6454089 уже даёт +3% компаундом при цене камня 1e37.

## Рекомендация

Написать 12345ieee запрос на полные таблицы. Если откажет или не ответит — остановиться на 6454089, выигрыш от дальнейшего поиска не оправдывает затраты.

## Файлы

- `recipe-opt/src/main.rs` — Rust Pareto-DP (работает, но медленный для больших N).
- `read_mgcomb_table.py` — чтение GFON-таблиц combine.
- `gemforce-tables/table_mgcomb_full` — склеенная публичная таблица до 524288 (321MB).
- `gemforce-tables/table_mgcappr` — appr до 32768.
- `recipes-upstream/mc6454089.txt`, `mc8388608.txt` — готовые рецепты авторов.

## Источники

- [gemforce-tables repo](https://github.com/gemforce-team/gemforce-tables)
- [gemforce README](https://github.com/gemforce-team/gemforce#readme) — предложение поделиться таблицами
- [Steam discussion](https://steamcommunity.com/app/296490/discussions/0/451848855005729494/) — «you get the table from gemforce-tables repo, then launch gemforce targeting that table and wait»
- [AG thread](https://armorgames.com/community/thread/12345200/another-beaten-endurance?page=3) — автор оставлял сервер на пол-рождества для spec до 1024
