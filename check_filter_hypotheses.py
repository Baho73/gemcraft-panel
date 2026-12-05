import sys, math
sys.path.insert(0, r"D:\Python\gems")
from read_mgcomb_table import read_combine_table

t = read_combine_table(r"D:\Python\gems\gemforce-tables\table_mgcappr", max_cost=32768)
print("Loaded", len(t), "costs")
for c in [1024, 4096, 8192, 16384, 32768]:
    if c not in t: continue
    b = t[c]["best"]
    g_opt = math.log2(c) * 0.95
    ratio = b["leech"] / b["blood"] if b["blood"] > 0 else 0
    gr = b["grade"] + 1
    pl = t[c]["plen"]
    print("cost %d: grade=%d (opt~%.1f), leech/blood=%.2f, pool=%d" % (c, gr, g_opt, ratio, pl))
