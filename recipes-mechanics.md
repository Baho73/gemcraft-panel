# Механика роста эффективности мана-камней GemCraft CS — что говорят форумы и gemforce

## Ключевые источники
- [gemforce README](https://github.com/gemforce-team/gemforce#readme) — официальное описание модели и программ.
- [gem_stats.h](https://github.com/gemforce-team/gemforce/blob/master/include/gem_stats.h) — точные коэффициенты комбинирования.
- [gem-recipes README](https://github.com/gemforce-team/gem-recipes#readme) — naming convention, Growth = log(Power)/log(value).
- [wGemCombiner explained (pastebin)](https://pastebin.com/Sg2Wwg2C) — стратегия апгрейдов от автора рецептов.
- [Armor Games: strange gem combining effects](https://armorgames.com/community/thread/12498727/) — подтверждение формулы high*max+low*min.
- [Black Gems wiki](https://gemcraft.fandom.com/wiki/Black_Gems) — bloodbound растёт от хитов, множит leech.

## Формула комбинирования (подтверждена gemforce и форумами)
Combined.Stat = c1 * max(Gem1.Stat, Gem2.Stat) + c2 * min(Gem1.Stat, Gem2.Stat)
Коэффициенты зависят от разницы грейдов (Δg):
- Δg=0: leech .88/.50, blood .78/.31
- Δg=1: leech .89/.44, blood .79/.29
- Δg≥2: leech .90/.38, blood .80/.27

**Mana power = leech × bloodbound** (отображаемый leech в игре уже включает blood).
Bloodbound растёт от числа хитов (не убийств), пороги: 0, 30, 50, 82, ... хитов.
При комбинировании blood тоже смешивается по той же формуле — поэтому камень с большим blood даёт больший результат.

## Почему рецепты лучше чем 'U'
Из gemforce README: «At the core everything is based on the fact that the growth of `2g+g` is usually higher than the one of `2g`.»
Мультипликативное свойство: данный combine метод всегда умножает статы на число, зависящее только от метода, не от базовых статов. Поэтому один найденный рецепт можно применять многократно с тем же множителем.

## Стратегия апгрейдов (от автора wGemCombiner)
«Start with the biggest spec you can reasonably do (1024s managem). After the 1st manacycle rebuild everything with the highest spec. Then start doing high combines while you have mana, then smaller and smaller ones: 4096 x6 - 256 - 32 - 16 - 8 - 4...»
Это убирает проблему времени рецептов — всегда используешь лучший доступный.

## Что это значит для оптимизатора
1. Апгрейд = комбинирование существующего камня (высокий grade, большой leech и blood) с рецептом (низкий grade).
2. При Δg≥2 применяется leech .90/.38, blood .80/.27 — т.е. результат ≈ 0.9*max(leech) + 0.38*min(leech), аналогично blood.
3. Если камень намного сильнее рецепта, результат ≈ 0.9*stone_leech + 0.38*recipe_leech ≈ 0.9*stone_leech (рецепт почти не добавляет).
4. Чтобы рецепт давал прирост, его leech должен быть сопоставим с камнем — иначе выигрыш мал.
5. **Большой рецепт выигрывает у двух малых**, потому что один большой имеет более высокий grade и leech, ближе к камню → больший вклад через min-член.
6. Bloodbound камня после стояния в ячейке растёт → ещё больше перевешивает рецепт → большой рецепт ещё выгоднее.

## Вывод
Мой предыдущий анализ (произведение Power двух камней) был неверен. Реальная механика — аддитивная смесь max/min, а не произведение. Оптимизатор должен моделировать именно combine(stone, recipe) с учётом текущего grade/leech/blood камня.
