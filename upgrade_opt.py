# Оптимизация апгрейда тренированного камня: правильная модель.
# Камень подставляется вместо первого базового m в дерево рецепта.
# Сравниваем: 1x большой рецепт vs N x малых последовательно.
import sys, math
sys.path.insert(0, r"D:\Python\gems")
from recipes_study import parse_blocks, RES, BASE, combine, power

def cc(v1,v2,hi,lo): return hi*max(v1,v2)+lo*min(v1,v2)

# Камни из скриншотов (displayed_leech, blood_mult)
stones = {
    87: (5.833e21, 155179.23),
    95: (4.931e23, 410225.93),
    103: (4.168e25, 1084460.42),
    105: (4.533e25, 1108095.56),
}

# Парсим все встроенные mana-рецепты как деревья
recipes = {}
for fname in ["mgcomb-exact.txt", "mgcomb.txt", "mgcomb-leech.txt"]:
    text = (RES / fname).read_text(encoding="utf-8")
    blocks_raw = [b for b in text.split("\n\n") if b.strip()]
    for bi, btext in enumerate(blocks_raw):
        lines = [l.strip() for l in btext.splitlines() if l.strip() and not l.strip().startswith(('#','//'))]
        nodes = []
        for l in lines:
            if '+' in l:
                a,b = l.split('+')
                nodes.append(('c', int(a), int(b)))
            else:
                nodes.append(('b', l))
        # eval чтобы получить cost
        cache = {}
        def go(i):
            if i in cache: return cache[i]
            t = nodes[i]
            g = dict(BASE[t[1]]) if t[0]=='b' else combine(go(t[1]), go(t[2]))
            cache[i]=g; return g
        root = go(len(nodes)-1)
        c = root['cost']
        if c not in recipes or power(root) > power(recipes[c][1]):
            recipes[c] = (nodes, root)

print(f"Загружено {len(recipes)} рецептов")

def apply_recipe(stone_grade, stone_nl, stone_b, nodes):
    """Подставить камень вместо первого базового m и пересчитать дерево."""
    stone = dict(color=BASE['m']['color'], spec=True, grade=stone_grade, cost=1,
                 dmg=0.0, blood=stone_b, crit=0.0, leech=stone_nl)
    cache = {}
    first_base = True
    def go(i):
        nonlocal first_base
        if i in cache: return cache[i]
        t = nodes[i]
        if t[0] == 'b':
            if first_base:
                g = stone
                first_base = False
            else:
                g = dict(BASE[t[1]])
        else:
            g = combine(go(t[1]), go(t[2]))
        cache[i] = g
        return g
    res = go(len(nodes)-1)
    return res['leech'] * res['blood'], res['grade']+1, res['leech'], res['blood']

# Для каждого камня: лучший одиночный рецепт и лучшая последовательность малых
for sg, (dl, bm) in stones.items():
    nl = dl / bm
    print(f"\n=== Камень g{sg}: displayed={dl:.4e} blood={bm:.2f} ===")
    
    # Одиночный рецепт: макс displayed leech
    best_single = (0, 0, 0)
    for c, (nodes, root) in sorted(recipes.items()):
        dl_res, gr, _, _ = apply_recipe(sg, nl, bm, nodes)
        if dl_res > best_single[0]:
            best_single = (dl_res, c, gr)
    print(f"  Лучший 1x: cost={best_single[1]} -> displayed={best_single[0]:.4e} g{best_single[2]} (x{best_single[0]/dl:.2f})")
    
    # Последовательность: 2x, 4x одинаковых малых рецептов
    for rc in [8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096]:
        if rc not in recipes: continue
        nodes = recipes[rc][0]
        cur_nl, cur_b, cur_g = nl, bm, sg
        total_cost = 0
        for step in range(10):
            dl_res, gr, new_nl, new_b = apply_recipe(cur_g, cur_nl, cur_b, nodes)
            cur_nl, cur_b, cur_g = new_nl, new_b, gr-1
            total_cost += rc
            if step+1 in [2, 4, 8]:
                ratio = dl_res / dl
                print(f"  {step+1}x{rc}: cost={total_cost} -> displayed={dl_res:.4e} g{gr} (x{ratio:.2f})")
                if dl_res > best_single[0]:
                    print(f"    *** ЛУЧШЕ одиночного! ***")
