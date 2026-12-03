// Поиск мана-рецептов >4M с ограничением пиковых слотов (<=36).
// Метрика: Growth = ln(Power)/ln(cost) — эффективность на единицу ЦЕНЫ КАМНЯ.
// Механика: камень подставляется вместо первого базового m, cost умножается.
//
// Два режима:
//   1) scan  — перебор склеек встроенных рецептов (быстро, точные статы)
//   2) build — DP-пул малых + жадная достройка дерева из базовых m
//
// Запуск: cargo run --release -- scan|build

use std::collections::{HashMap, HashSet};

const MAX_SLOTS: u32 = 36;

#[derive(Clone, Copy, Debug)]
struct Gem {
    grade: u32,
    cost: u64,
    blood: f64,
    leech: f64,
}

impl Gem {
    fn base_m() -> Self {
        Gem { grade: 0, cost: 1, blood: 1.0, leech: 1.0 }
    }
    fn power(&self) -> f64 {
        self.leech * self.blood
    }
    fn growth(&self) -> f64 {
        if self.cost <= 1 { 0.0 } else { self.power().ln() / (self.cost as f64).ln() }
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
    Gem {
        grade,
        cost: g1.cost + g2.cost,
        blood: cc(g1.blood, g2.blood, kb.0, kb.1),
        leech: cc(g1.leech, g2.leech, kl.0, kl.1),
    }
}

// Встроенные рецепты: точные статы из Python-модели (recipes_study.py).
// (cost, grade_игровой, leech, blood, пик_слотов)
fn builtin() -> Vec<(u64, u32, f64, f64, u32)> {
    vec![
        (8, 3, 2.7634, 1.3266, 3),
        (16, 4, 3.8996, 1.4596, 4),
        (32, 5, 5.5285, 1.6127, 5),
        (64, 6, 7.8613, 1.7799, 6),
        (128, 7, 11.1214, 1.9602, 7),
        (256, 7, 15.7797, 2.1664, 7),
        (512, 8, 22.4497, 2.3927, 8),
        (1024, 9, 31.9827, 2.6431, 9),
        (2048, 10, 45.5241, 2.9181, 10),
        (4096, 11, 64.7648, 3.2249, 11),
        (8192, 12, 92.1633, 3.5648, 12),
        (16384, 13, 131.0645, 3.9365, 13),
        (32768, 14, 186.5228, 4.3485, 14),
        (65536, 15, 265.4749, 4.8051, 15),
        (131072, 16, 377.6949, 5.3040, 16),
        (262144, 17, 537.3117, 5.8638, 17),
        (524288, 18, 764.4318, 6.4773, 18),
        (724411, 18, 903.8700, 6.7748, 18),
        (1048576, 19, 1088.2700, 7.1407, 19),
        (1451480, 19, 1288.7600, 7.4890, 19),
        (2097152, 20, 1549.3400, 7.8890, 20),
        (3070075, 20, 1888.0879, 8.3388, 20),
        (4194304, 20, 2207.0500, 8.7097, 20),
    ]
}

fn gem_of(e: &(u64, u32, f64, f64, u32)) -> Gem {
    Gem { grade: e.1 - 1, cost: e.0, leech: e.2, blood: e.3 }
}

// Пик слотов сбалансированного дерева из n частей с пиками peaks.
fn slots_balanced(max_peak: u32, n: usize) -> u32 {
    let levels = if n > 1 { (n as f64).log2().ceil() as u32 } else { 0 };
    max_peak + levels
}

fn scan() {
    let t0 = std::time::Instant::now();
    let bi = builtin();
    let base = bi.iter().find(|e| e.0 == 3070075).unwrap();
    let bg = gem_of(base).growth();
    println!("Эталон 3M: Growth={:.6} slots={}", bg, base.4);

    let mut best: HashMap<u64, (f64, Gem, u32, String)> = HashMap::new();

    // N одинаковых частей
    for e in &bi {
        if e.0 < 4096 { continue; }
        let g = gem_of(e);
        for n in 2..=64usize {
            let nc = e.0 * n as u64;
            if nc <= 4194304 { continue; }
            if nc > 2_000_000_000 { break; }
            let pk = slots_balanced(e.4, n);
            if pk > MAX_SLOTS { break; }
            let mut acc = g;
            for _ in 1..n { acc = combine(&acc, &g); }
            let gr = acc.growth();
            let desc = format!("{}x{}", n, e.0);
            best.entry(nc).and_modify(|v| { if gr > v.0 { *v = (gr, acc, pk, desc.clone()); } })
                .or_insert((gr, acc, pk, desc));
        }
    }

    // Смешанные комбинации 2..4 частей из больших
    let big: Vec<&(u64, u32, f64, f64, u32)> = bi.iter().filter(|e| e.0 >= 262144).collect();
    for k in 2..=4usize {
        let mut idx = vec![0usize; k];
        loop {
            let combo: Vec<&(u64, u32, f64, f64, u32)> = idx.iter().map(|&i| big[i]).collect();
            let nc: u64 = combo.iter().map(|e| e.0).sum();
            if nc > 4194304 && nc <= 2_000_000_000 {
                let mp = combo.iter().map(|e| e.4).max().unwrap();
                let pk = slots_balanced(mp, k);
                if pk <= MAX_SLOTS {
                    let gs: Vec<Gem> = combo.iter().map(|e| gem_of(e)).collect();
                    let mut cur = gs.clone();
                    while cur.len() > 1 {
                        let mut nxt = Vec::new();
                        let mut i = 0;
                        while i + 1 < cur.len() { nxt.push(combine(&cur[i], &cur[i + 1])); i += 2; }
                        if cur.len() % 2 == 1 { nxt.push(cur[cur.len() - 1]); }
                        cur = nxt;
                    }
                    let gr = cur[0].growth();
                    let desc = combo.iter().map(|e| e.0.to_string()).collect::<Vec<_>>().join("+");
                    best.entry(nc).and_modify(|v| { if gr > v.0 { *v = (gr, cur[0], pk, desc.clone()); } })
                        .or_insert((gr, cur[0], pk, desc));
                }
            }
            // следующий мультимножество
            let mut pos = k;
            loop {
                if pos == 0 { break; }
                pos -= 1;
                idx[pos] += 1;
                if idx[pos] < big.len() {
                    for j in pos + 1..k { idx[j] = idx[pos]; }
                    break;
                }
                if pos == 0 { break; }
            }
            if pos == 0 && idx[0] >= big.len() { break; }
            if idx[0] >= big.len() { break; }
        }
    }

    let mut res: Vec<(f64, u64, Gem, u32, String)> =
        best.into_iter().map(|(c, (gr, g, pk, d))| (gr, c, g, pk, d)).collect();
    res.sort_by(|a, b| b.0.partial_cmp(&a.0).unwrap());

    println!("\nТоп-20 по Growth (>4M, слоты <= {}):", MAX_SLOTS);
    println!("{:>11} {:>9} {:>6} {:>6} {:>10}  {}", "cost", "Growth", "grade", "slots", "vs 3M", "состав");
    for (gr, nc, g, pk, desc) in res.iter().take(20) {
        println!("{:>11} {:>9.6} {:>6} {:>6} {:>+9.4}%  {}", nc, gr, g.grade + 1, pk, (gr / bg - 1.0) * 100.0, desc);
    }

    println!("\nЛучший в диапазонах:");
    for (lo, hi) in [(4e6, 8e6), (8e6, 16e6), (16e6, 32e6), (32e6, 64e6), (64e6, 128e6), (128e6, 256e6), (256e6, 2e9)] {
        if let Some((gr, nc, g, pk, desc)) = res.iter().find(|r| r.1 as f64 >= lo && (r.1 as f64) < hi) {
            println!("  {:>5.0}-{:>5.0}M: cost={:<10} Growth={:.6} grade={:<3} slots={:<3} ({}) vs 3M {:+.4}%",
                lo / 1e6, hi / 1e6, nc, gr, g.grade + 1, pk, desc, (gr / bg - 1.0) * 100.0);
        } else {
            println!("  {:>5.0}-{:>5.0}M: нет", lo / 1e6, hi / 1e6);
        }
    }
    println!("\nвремя {:?}", t0.elapsed());
}

fn build_pool(limit: u64, topk: usize) -> HashMap<u64, Vec<Gem>> {
    let mut pool: HashMap<u64, Vec<Gem>> = HashMap::new();
    pool.insert(1, vec![Gem::base_m()]);
    for cost in 2..=limit {
        let mut cands: Vec<Gem> = Vec::new();
        let mut seen: HashSet<(u32, u64, u64)> = HashSet::new();
        for c1 in 1..=(cost / 2) {
            let c2 = cost - c1;
            if let (Some(p1), Some(p2)) = (pool.get(&c1), pool.get(&c2)) {
                for g1 in p1 {
                    for g2 in p2 {
                        let g = combine(g1, g2);
                        let k = (g.grade, (g.leech * 1e6).round() as u64, (g.blood * 1e6).round() as u64);
                        if seen.insert(k) { cands.push(g); }
                    }
                }
            }
        }
        if !cands.is_empty() {
            cands.sort_by(|a, b| b.power().partial_cmp(&a.power()).unwrap());
            cands.truncate(topk);
            pool.insert(cost, cands);
        }
    }
    pool
}

fn build() {
    let t0 = std::time::Instant::now();
    let bi = builtin();
    let base = bi.iter().find(|e| e.0 == 3070075).unwrap();
    let bg = gem_of(base).growth();
    println!("Эталон 3M: Growth={:.6}", bg);

    let limit = 8192u64;
    println!("Строю DP-пул до {}...", limit);
    let pool = build_pool(limit, 6);
    println!("пул готов за {:?}, стоимостей {}", t0.elapsed(), pool.len());

    // Жадная достройка: от встроенного 4M добавляем поддеревья из пула,
    // максимизируя Growth итога. Каждый добавленный камень — лист (готовый из пула).
    let start = bi.iter().find(|e| e.0 == 4194304).unwrap();
    let mut cur = gem_of(start);
    let mut cur_peak = start.4;
    println!("\nЖадная достройка от 4M:");
    println!("  старт cost={} Growth={:.6}", cur.cost, cur.growth());

    let mut costs: Vec<u64> = pool.keys().cloned().collect();
    costs.sort();

    for step in 0..40 {
        let mut best: Option<(f64, Gem, u64, u32)> = None;
        for &s in &costs {
            if s > limit { break; }
            for cand in &pool[&s] {
                let nr = combine(&cur, cand);
                let pk = cur_peak.max(2);
                if pk > MAX_SLOTS { continue; }
                let gr = nr.growth();
                if best.is_none() || gr > best.unwrap().0 {
                    best = Some((gr, nr, s, pk));
                }
            }
        }
        if let Some((gr, nr, s, pk)) = best {
            cur = nr;
            cur_peak = pk;
            println!("  +{:<6} -> cost={:<10} Growth={:.6} slots={} ({:+.4}% vs 3M)",
                s, cur.cost, gr, pk, (gr / bg - 1.0) * 100.0);
            if cur.cost > 100_000_000 { break; }
        } else { break; }
        let _ = step;
    }

    // Также: достройка от 3M
    println!("\nЖадная достройка от 3M:");
    let mut cur = gem_of(base);
    let mut cur_peak = base.4;
    for _ in 0..40 {
        let mut best: Option<(f64, Gem, u64, u32)> = None;
        for &s in &costs {
            if s > limit { break; }
            for cand in &pool[&s] {
                let nr = combine(&cur, cand);
                let pk = cur_peak.max(2);
                if pk > MAX_SLOTS { continue; }
                let gr = nr.growth();
                if best.is_none() || gr > best.unwrap().0 {
                    best = Some((gr, nr, s, pk));
                }
            }
        }
        if let Some((gr, nr, s, pk)) = best {
            cur = nr;
            cur_peak = pk;
            println!("  +{:<6} -> cost={:<10} Growth={:.6} slots={} ({:+.4}% vs 3M)",
                s, cur.cost, gr, pk, (gr / bg - 1.0) * 100.0);
            if cur.cost > 100_000_000 { break; }
        } else { break; }
    }

    println!("\nвремя {:?}", t0.elapsed());
}

fn main() {
    let mode = std::env::args().nth(1).unwrap_or_else(|| "scan".to_string());
    match mode.as_str() {
        "build" => build(),
        _ => scan(),
    }
}
