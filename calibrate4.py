# Калибровка по рецепту 8 на тренированном g87
import sys
sys.path.insert(0, r"D:\Python\gems")
from recipes_study import parse_blocks, RES, BASE, combine, power

# До: g87, displayed=1.400e23, blood=3724278.57
before_nl = 1.400e23 / 3724278.57
before_b = 3724278.57
# После: g89, displayed=5.133e23, blood=4940807.99
after_nl = 5.133e23 / 4940807.99
after_b = 4940807.99

print(f"До: native={before_nl:.4e} blood={before_b:.2f}")
print(f"После: native={after_nl:.4e} blood={after_b:.2f}")
print(f"Рост native: {after_nl/before_nl:.4f}x  blood: {after_b/before_b:.4f}x  displayed: {5.133e23/1.400e23:.4f}x")

# Рецепт 8 из mgcomb-exact
text = (RES / "mgcomb-exact.txt").read_text(encoding="utf-8")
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
    if root['cost'] == 8:
        print(f"\nРецепт 8 блок {bi}: grade={root['grade']+1} leech={root['leech']:.4e} blood={root['blood']:.4e}")
        
        # Модель 1: подстановка камня в первый базовый m
        stone = dict(color=BASE['m']['color'], spec=True, grade=87, cost=1, dmg=0.0,
                     blood=before_b, crit=0.0, leech=before_nl)
        cache2 = {}; ff = [True]
        def go2(i):
            if i in cache2: return cache2[i]
            t = nodes[i]
            if t[0]=='b':
                g = stone if ff[0] else dict(BASE[t[1]])
                ff[0] = False
            else:
                g = combine(go2(t[1]), go2(t[2]))
            cache2[i]=g; return g
        res = go2(len(nodes)-1)
        print(f"Модель подстановки: grade={res['grade']+1} nl={res['leech']:.4e} b={res['blood']:.2f} dl={res['leech']*res['blood']:.4e}")
        print(f"  vs факт dl={5.133e23:.4e} ratio={res['leech']*res['blood']/5.133e23:.4f}")
        
        # Модель 2: простой combine(stone, recipe_root)
        res2 = combine(stone, root)
        print(f"Модель combine: grade={res2['grade']+1} nl={res2['leech']:.4e} b={res2['blood']:.2f} dl={res2['leech']*res2['blood']:.4e}")
        print(f"  vs факт ratio={res2['leech']*res2['blood']/5.133e23:.4f}")
        break
