# КЛЮЧЕВОЕ ОТКРЫТИЕ: при комбинировании камня с рецептом игра НЕ использует native leech/blood напрямую.
# Подбор показал hi≈32 для leech и hi≈2.64 для blood — это значит что рецепт 1024 вносит
# вклад как будто его leech=32*stone_leech, а не 32.
# 
# Гипотеза: игра при combine использует DISPLAYED leech (=native*blood) как "leech" компонента,
# а blood_mult отдельно. Т.е. combine работает с displayed значениями!
# Проверим: displayed_leech камня g87 = 5.833e21, рецепт 1024 displayed = 84.53
# Но тогда max=5.833e21, min=84.53 -> результат ≈ 0.9*5.833e21 = 5.25e21, не 4.931e23.
#
# Другая гипотеза: рецепт применяется как UPGRADE (U), а не combine двух камней.
# При U камень получает +grade и статы растут по формуле апгрейда, а не смеси.
# Но Иван сказал "комбайнер делает рецепт" — это именно combine.
#
# Третья гипотеза: WGC строит рецепт из базовых m, но при применении к камню
# он КОМБИНИРУЕТ камень с каждым промежуточным камнем рецепта последовательно,
# а не один раз с финальным камнем рецепта. Это меняет всё!
# Рецепт 1024 = дерево из ~1024 базовых m; комбайнер выполняет ~1023 операций combine,
# каждая из которых смешивает текущий камень с очередным узлом дерева.
#
# Проверим эту гипотезу: симулируем последовательное применение дерева рецепта к камню.

import sys
sys.path.insert(0, r"D:\Python\gems")
from recipes_study import parse_blocks, RES, power, BASE, combine

def cc(v1, v2, hi, lo):
    return hi * max(v1, v2) + lo * min(v1, v2)

stones = {
    87: (5.833e21, 155179.23),
    95: (4.931e23, 410225.93),
    103: (4.168e25, 1084460.42),
    105: (4.533e25, 1108095.56),
}

# Парсим рецепт 1024 как дерево операций
text = (RES / "mgcomb-exact.txt").read_text(encoding="utf-8")
blocks_raw = [b for b in text.split("\n\n") if b.strip()]
# блок с cost=1024 — найдём какой
for bi, btext in enumerate(blocks_raw):
    lines = [l.strip() for l in btext.splitlines() if l.strip() and not l.strip().startswith(('#','//'))]
    gems = []
    for l in lines:
        if '+' in l:
            a,b = l.split('+')
            gems.append(('c', int(a), int(b)))
        else:
            gems.append(('b', l))
    # eval
    cache = {}
    def go(i):
        if i in cache: return cache[i]
        t = gems[i]
        if t[0]=='b': g = dict(BASE[t[1]])
        else: g = combine(go(t[1]), go(t[2]))
        cache[i]=g; return g
    root = go(len(gems)-1)
    if root['cost'] == 1024:
        print(f"Рецепт 1024 в блоке {bi}, {len(gems)} узлов")
        recipe_nodes = gems
        recipe_gems = [go(i) for i in range(len(gems))]
        break

# Симуляция: камень g87 последовательно комбинируется с каждым узлом рецепта?
# Нет — комбайнер строит рецепт ОТДЕЛЬНО, потом combine(stone, recipe_root).
# Но может быть он делает иначе: подставляет камень вместо одного из базовых?
# Попробуем: заменить первый базовый m в рецепте на камень g87 и пересчитать дерево.
print("\nГипотеза: камень заменяет первый базовый m в дереве рецепта:")
s87_nl = stones[87][0]/stones[87][1]
s87_b = stones[87][1]
stone_gem = dict(color=BASE['m']['color'], spec=True, grade=87, cost=1, dmg=0.0, blood=s87_b, crit=0.0, leech=s87_nl)

cache2 = {}
def go2(i):
    if i in cache2: return cache2[i]
    t = recipe_nodes[i]
    if t[0]=='b':
        # первый базовый m заменяем на камень
        if i == 0:
            g = stone_gem
        else:
            g = dict(BASE[t[1]])
    else:
        g = combine(go2(t[1]), go2(t[2]))
    cache2[i]=g; return g
res = go2(len(recipe_nodes)-1)
dl = res['leech']*res['blood']
print(f"  displayed_leech预测: {dl:.4e}")
print(f"  факт g95: {stones[95][0]:.4e}")
print(f"  отношение: {dl/stones[95][0]:.4f}")
print(f"  grade рез: {res['grade']+1}")
