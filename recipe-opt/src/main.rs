// Поиск больших мана-рецептов (>4M) с ограничением 36 слотов.
// Правильная механика: камень подставляется вместо первого базового m в дерево.
// Слоты: пиковое число одновременных камней при обходе дерева (post-order).
use std::collections::{HashMap, HashSet};

const MANA: u8 = 1 | 4 | 8;
const MAX_SLOTS: usize = 36;

#[derive(Clone, Copy, Debug)]
struct Gem { grade: u32, cost: u32, blood: f64, leech: f64 }
impl Gem {
    fn base_m() -> Self { Gem { grade: 0, cost: 1, blood: 1.0, leech: 1.0 } }
    fn power(&self) -> f64 { self.leech * self.blood }
    fn growth(&self) -> f64 { if self.cost <= 1 { 0.0 } else { self.power().ln() / (self.cost as f64).ln() } }
}
fn cc(v1: f64, v2: f64, hi: f64, lo: f64) -> f64 { hi*v1.max(v2) + lo*v1.min(v2) }
fn combine(a: &Gem, b: &Gem) -> Gem {
    let (g1,g2) = if (b.cost,b.grade) < (a.cost,a.grade) { (b,a) } else { (a,b) };
    let dg = (g1.grade as i64 - g2.grade as i64).abs();
    let (grade,kb,kl) = if dg==0 {(g1.grade+1,(0.78,0.31),(0.88,0.50))}
        else if dg==1 {(g1.grade.max(g2.grade),(0.79,0.29),(0.89,0.44))}
        else {(g1.grade.max(g2.grade),(0.80,0.27),(0.90,0.38))};
    Gem { grade, cost: g1.cost+g2.cost, blood: cc(g1.blood,g2.blood,kb.0,kb.1), leech: cc(g1.leech,g2.leech,kl.0,kl.1) }
}

// Дерево рецепта: узлы = либо базовый m, либо combine(left,right)
#[derive(Clone)]
enum Node { Base, Comb(usize, usize) }

// Вычислить пиковое число слотов для дерева (post-order evaluation)
fn peak_slots(nodes: &[Node]) -> usize {
    let n = nodes.len();
    // Для каждого узла: сколько камней должно существовать одновременно на пике его вычисления
    // Post-order: вычисляем left, потом right, потом combine. Пик = max(peak_left, 1+peak_right, slots_after_left+slots_right_before_combine)
    // Упрощённо: для дерева без переиспользования пик = высота стека + 1
    // Точный расчёт как в WGC: рекурсивно
    fn rec(nodes: &[Node], i: usize) -> (usize, usize) { // (peak, final_count=1)
        match &nodes[i] {
            Node::Base => (1, 1),
            Node::Comb(l, r) => {
                let (pl, _) = rec(nodes, *l);
                let (pr, _) = rec(nodes, *r);
                // после вычисления left имеем 1 камень; вычисляя right нужно pr слотов плюс 1 для left
                let peak = pl.max(1 + pr);
                (peak, 1)
            }
        }
    }
    rec(nodes, n-1).0
}

fn main() {
    let t0 = std::time::Instant::now();
    // Малый пул до 512 (быстро)
    let sb: u32 = 512;
    let topk: usize = 12;
    let mut pool: HashMap<u32, Vec<Gem>> = HashMap::new();
    pool.insert(1, vec![Gem::base_m()]);
    for cost in 2..=sb {
        let mut cands = Vec::new(); let mut seen = HashSet::new();
        for c1 in 1..=(cost/2) {
            let c2 = cost-c1;
            if let (Some(p1),Some(p2)) = (pool.get(&c1), pool.get(&c2)) {
                for g1 in p1 { for g2 in p2 {
                    let g = combine(g1,g2);
                    let k = (g.grade,(g.leech*1e6).round() as u64,(g.blood*1e6).round() as u64);
                    if seen.insert(k) { cands.push(g); }
                }}
            }
        }
        if !cands.is_empty() {
            cands.sort_by(|a,b| b.power().partial_cmp(&a.power()).unwrap());
            cands.truncate(topk);
            pool.insert(cost, cands);
        }
    }
    println!("пул <= {} за {:?}", sb, t0.elapsed());

    // Встроенные большие рецепты (точные параметры из Python-модели)
    // Для поиска новых >4M комбинируем два известных больших или большой+малый
    let known: [(u32, f64, u32); 6] = [
        (724411, 6.1235e3, 17), (1048576, 7.7711e3, 18), (1451480, 9.6515e3, 18),
        (2097152, 1.2223e4, 19), (3070075, 1.5744e4, 19), (4194304, 1.9223e4, 19),
    ];
    println!("\nВстроенные:");
    for &(c,p,g) in &known {
        println!("  cost={:>8} Power={:.4e} Growth={:.6} g{}", c, p, p.ln()/(c as f64).ln(), g+1);
    }

    // Новые кандидаты: combine(большой_A, большой_B) где сумма > 4M
    // и combine(большой, малый_из_пула)
    println!("\nКандидаты > 4M (Growth):");
    let mut results: Vec<(f64, u32, f64, String)> = Vec::new();
    for i in 0..known.len() {
        for j in i..known.len() {
            let (ca,pa,ga) = known[i];
            let (cb,pb,gb) = known[j];
            let nc = ca+cb;
            if nc <= 4194304 { continue; }
            // аппроксимация: blood/leech пропорциональны sqrt(power)
            let a = Gem { grade: ga, cost: ca, blood: pa.sqrt(), leech: pa.sqrt() };
            let b = Gem { grade: gb, cost: cb, blood: pb.sqrt(), leech: pb.sqrt() };
            let res = combine(&a, &b);
            let gr = res.growth();
            results.push((gr, nc, res.power(), format!("{}+{}", ca, cb)));
        }
        // большой + малый
        let (ca,pa,ga) = known[i];
        let a = Gem { grade: ga, cost: ca, blood: pa.sqrt(), leech: pa.sqrt() };
        for (&sc, ss) in &pool {
            for s in ss {
                let nc = ca+sc;
                if nc <= 4194304 { continue; }
                let res = combine(&a, s);
                results.push((res.growth(), nc, res.power(), format!("{}+{}", ca, sc)));
            }
        }
    }
    results.sort_by(|a,b| b.0.partial_cmp(&a.0).unwrap());
    results.dedup_by(|a,b| a.1==b.1);
    for (gr,c,p,desc) in results.iter().take(15) {
        println!("  cost={:>9} Power={:.4e} Growth={:.6}  {}", c, p, gr, desc);
    }
    println!("\nвремя: {:?}", t0.elapsed());
}
