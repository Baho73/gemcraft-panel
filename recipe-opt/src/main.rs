// Поиск мана-рецептов (combine) методом gemforce: DP-пул с Pareto-компрессией по (leech, blood).
// Отличие от прежней версии: храним НЕ топ-K по Power, а Pareto-фронт — камни, не доминируемые
// друг другом по обоим статам. Это сохраняет варианты, нужные для будущих объединений.
// Ограничения: |Δgrade| <= 2 при combine, пик слотов <= 36, cost до 1e40.
//
// Механика combine (Gem.cs): result = c1*max(v1,v2) + c2*min(v1,v2), коэффициенты по Δgrade.
// Mana power = leech * blood. Growth = ln(power)/ln(cost).
//
// Режимы:
//   build <max_cost>  — построить пул до max_cost, вывести лучшие рецепты >6.45M
//   query <cost>      — лучший рецепт заданной стоимости из пула
//
// Запуск: cargo run --release -- build 10000000

use std::collections::HashMap;

const MAX_SLOTS: u32 = 36;
// cost храним как f64 для больших значений (до 1e40), u64 не вмещает.
// Но индексы пула — u64 до разумного предела; для >1e19 используем f64 cost.
const MAX_COST_F: f64 = 1e40;

#[derive(Clone, Copy, Debug)]
struct Gem {
    grade: u32,
    cost: f64,
    leech: f64,
    blood: f64,
    peak: u32,
}

impl Gem {
    fn base_m() -> Self {
        Gem { grade: 0, cost: 1.0, leech: 1.0, blood: 1.0, peak: 1 }
    }
    fn power(&self) -> f64 {
        self.leech * self.blood
    }
    fn growth(&self) -> f64 {
        if self.cost <= 1.0 { 0.0 } else { self.power().ln() / self.cost.ln() }
    }
}

fn cc(v1: f64, v2: f64, hi: f64, lo: f64) -> f64 {
    hi * v1.max(v2) + lo * v1.min(v2)
}

fn combine(a: &Gem, b: &Gem) -> Gem {
    let (g1, g2) = if (b.cost, b.grade) < (a.cost, a.grade) { (b, a) } else { (a, b) };
    let dg = (g1.grade as i64 - g2.grade as i64).abs();
    let (grade, kb, kl) = if dg == 0 {
        (g1.grade + 1, (0.78, 0.31), (0.88, 0.50))
    } else if dg == 1 {
        (g1.grade.max(g2.grade), (0.79, 0.29), (0.89, 0.44))
    } else {
        (g1.grade.max(g2.grade), (0.80, 0.27), (0.90, 0.38))
    };
    // пик слотов: post-order, left вычислен (1 камень), right требует свой пик
    let peak = a.peak.max(1 + b.peak);
    Gem {
        grade,
        cost: g1.cost + g2.cost,
        leech: cc(g1.leech, g2.leech, kl.0, kl.1),
        blood: cc(g1.blood, g2.blood, kb.0, kb.1),
        peak,
    }
}

// Pareto-компрессия 2D + кэп размера. Без кэпа пул растёт экспоненциально.
// gemforce использует SIZE=100/2000 для temp pools; здесь кэп на итоговый пул.
const POOL_CAP: usize = 64;

fn pareto_compress(pool: &mut Vec<Gem>) {
    if pool.len() <= 1 { return; }
    pool.sort_by(|a, b| b.leech.partial_cmp(&a.leech).unwrap().then(b.blood.partial_cmp(&a.blood).unwrap()));
    let mut kept: Vec<Gem> = Vec::new();
    let mut best_blood = f64::NEG_INFINITY;
    for g in pool.iter() {
        if g.blood > best_blood {
            kept.push(*g);
            best_blood = g.blood;
        }
    }
    kept.sort_by(|a, b| b.blood.partial_cmp(&a.blood).unwrap().then(b.leech.partial_cmp(&a.leech).unwrap()));
    let mut final_kept: Vec<Gem> = Vec::new();
    let mut best_leech = f64::NEG_INFINITY;
    for g in kept.iter() {
        if g.leech > best_leech {
            final_kept.push(*g);
            best_leech = g.leech;
        }
    }
    // кэп: оставляем топ по Power среди Pareto-фронта
    if final_kept.len() > POOL_CAP {
        final_kept.sort_by(|a, b| b.power().partial_cmp(&a.power()).unwrap());
        final_kept.truncate(POOL_CAP);
    }
    *pool = final_kept;
}

fn build_pool(max_cost: u64) -> HashMap<u64, Vec<Gem>> {
    let mut pool: HashMap<u64, Vec<Gem>> = HashMap::new();
    pool.insert(1, vec![Gem::base_m()]);
    let t0 = std::time::Instant::now();

    for cost in 2..=max_cost {
        let mut cands: Vec<Gem> = Vec::new();
        let j0 = cost / 11;
        let eoc = cost / 2;
        for c1 in j0..=eoc {
            let c2 = cost - c1;
            if let (Some(p1), Some(p2)) = (pool.get(&c1), pool.get(&c2)) {
                for g1 in p1 {
                    for g2 in p2 {
                        let dg = (g1.grade as i64 - g2.grade as i64).abs();
                        if dg > 2 { continue; }
                        let g = combine(g1, g2);
                        if g.peak > MAX_SLOTS { continue; }
                        cands.push(g);
                    }
                }
            }
        }
        if !cands.is_empty() {
            pareto_compress(&mut cands);
            pool.insert(cost, cands);
        }
        if cost % 10000 == 0 || cost == max_cost {
            let total: usize = pool.values().map(|v| v.len()).sum();
            eprintln!("cost {} done, pools {}, total gems {}, elapsed {:?}", cost, pool.len(), total, t0.elapsed());
        }
    }
    pool
}

fn best_at(pool: &HashMap<u64, Vec<Gem>>, cost: u64) -> Option<Gem> {
    pool.get(&cost).and_then(|v| v.iter().max_by(|a, b| a.power().partial_cmp(&b.power()).unwrap()).copied())
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let mode = args.get(1).map(|s| s.as_str()).unwrap_or("build");
    let target: u64 = args.get(2).and_then(|s| s.parse().ok()).unwrap_or(10_000_000);

    match mode {
        "query" => {
            eprintln!("Building pool up to {}...", target);
            let pool = build_pool(target);
            if let Some(g) = best_at(&pool, target) {
                println!("cost={} grade={} leech={:.6} blood={:.6} power={:.6} growth={:.6} peak={}",
                    g.cost, g.grade + 1, g.leech, g.blood, g.power(), g.growth(), g.peak);
            } else {
                println!("no recipe at cost {}", target);
            }
        }
        _ => {
            let max_cost = target.min(18_000_000_000_000_000_000); // u64 safe limit ~1.8e19
            eprintln!("Building pool up to {} (slots <= {})...", max_cost, MAX_SLOTS);
            let pool = build_pool(max_cost);
            // лучшие рецепты >6454089
            let mut results: Vec<(f64, u64, Gem)> = Vec::new();
            for (&cost, gems) in &pool {
                if cost <= 6454089 { continue; }
                if let Some(g) = gems.iter().max_by(|a, b| a.power().partial_cmp(&b.power()).unwrap()) {
                    results.push((g.growth(), cost, *g));
                }
            }
            results.sort_by(|a, b| b.0.partial_cmp(&a.0).unwrap());
            println!("\nTop recipes >6454089 by Growth:");
            println!("{:>12} {:>9} {:>6} {:>6} {:>12} {:>12} {:>9}", "cost", "growth", "grade", "slots", "leech", "blood", "power");
            for (gr, cost, g) in results.iter().take(30) {
                println!("{:>12} {:>9.6} {:>6} {:>6} {:>12.4} {:>12.4} {:>9.4}",
                    cost, gr, g.grade + 1, g.peak, g.leech, g.blood, g.power());
            }
            // эталон
            if let Some(g) = best_at(&pool, 6454089) {
                println!("\nReference 6454089: growth={:.6} grade={} slots={}", g.growth(), g.grade + 1, g.peak);
            }
            if let Some(g) = best_at(&pool, 3070075) {
                println!("Reference 3070075: growth={:.6} grade={} slots={}", g.growth(), g.grade + 1, g.peak);
            }
        }
    }
}
