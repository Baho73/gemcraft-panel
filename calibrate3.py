# Калибровка по новым скриншотам: тренированный камень g87 -> рецепт 3070075 -> g106
import sys
sys.path.insert(0, r"D:\Python\gems")
from recipes_study import parse_blocks, RES, BASE, combine, power

# Скриншоты:
# g87 base: displayed=5.833e21, blood=155179.23 -> native=3.759e16
# g87 trained: displayed=7.001e25, blood=2948387.41 -> native=2.375e19
# g106 after 3M: displayed=1.745e27, blood=24585991.85 -> native=7.098e19

trained_nl = 7.001e25 / 2948387.41
trained_b = 2948387.41
print(f"Тренированный g87: native_leech={trained_nl:.4e} blood={trained_b:.2f}")

after_dl = 1.745e27
after_b = 24585991.85
after_nl = after_dl / after_b
print(f"После 3M g106: native_leech={after_nl:.4e} blood={after_b:.2f}")
print(f"Рост native leech: {after_nl/trained_nl:.4f}x")
print(f"Рост blood: {after_b/trained_b:.4f}x")
print(f"Рост displayed: {after_dl/7.001e25:.4f}x")

# Загрузим рецепт 3070075
text = (RES / "mgcomb-leech.txt").read_text(encoding="utf-8")
blocks_raw = [b for b in text.split("\n\n") if b.strip()]
for bi, btext in enumerate(blocks_raw):
    lines = [l.strip() for l in btext.splitlines() if l.strip() and not l.strip().startswith(('#','//'))]
    nodes = []
    for l in lines:
        if '+' in l:
            a,b = l.split('+'); nodes.append(('c', int(a), int(b)))
        else:
            nodes.append(('b', l))
    cache = {}
    def go(i):
        if i in cache: return cache[i]
        t = nodes[i]
        g = dict(BASE[t[1]]) if t[0]=='b' else combine(go(t[1]), go(t[2]))
        cache[i]=g; return g
    root = go(len(nodes)-1)
    if root['cost'] == 3070075:
        print(f"\nРецепт 3070075 блок {bi}: grade={root['grade']+1} leech={root['leech']:.4e} blood={root['blood']:.4e}")
        
        # Подставим тренированный камень
        stone = dict(color=BASE['m']['color'], spec=True, grade=87, cost=1, dmg=0.0, 
                     blood=trained_b, crit=0.0, leech=trained_nl)
        cache2 = {}; first_flag = [True]
        def go2(i):
            if i in cache2: return cache2[i]
            t = nodes[i]
            if t[0]=='b':
                g = stone if first_flag[0] else dict(BASE[t[1]])
                first_flag[0] = False
            else:
                g = combine(go2(t[1]), go2(t[2]))
            cache2[i]=g; return g
        res = go2(len(nodes)-1)
        pred_dl = res['leech']*res['blood']
        print(f"\nМодель предсказывает:")
        print(f"  grade={res['grade']+1} native_leech={res['leech']:.4e} blood={res['blood']:.2f}")
        print(f"  displayed={pred_dl:.4e}")
        print(f"Факт: displayed={after_dl:.4e}")
        print(f"Отношение модель/факт: {pred_dl/after_dl:.4f}")
        break
