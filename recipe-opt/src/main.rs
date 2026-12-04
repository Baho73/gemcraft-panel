// Подсчёт пиковых слотов для всех камней публичной таблицы gemforce.
// Загружает GFON, вычисляет peak рекурсивно по дереву родителей,
// выводит распределение и лучшие рецепты с peak <= 36.
//
// Запуск: cargo run --release -- slots <table_path> [max_cost]

use std::fs::File;
use std::io::{BufRead, BufReader};
use std::time::Instant;

const B64: &[u8; 64] = b"0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmno";
fn dec64(s: &str) -> u32 {
    let mut n = 0u32;
    for (m, c) in s.chars().enumerate() {
        let i = B64.iter().position(|&x| x == c as u8).unwrap_or(0);
        n += (i as u32) << (6 * m);
    }
    n
}

#[derive(Clone, Copy)]
struct Gem {
    grade: u16,
    cost: u32,
    leech: f32,
    blood: f32,
    peak: u32,
}

#[inline(always)]
fn cc(v1: f32, v2: f32, hi: f32, lo: f32) -> f32 { hi * v1.max(v2) + lo * v1.min(v2) }

#[inline(always)]
fn combine(a: &Gem, b: &Gem) -> Gem {
    let (g1, g2) = if (b.cost, b.grade) < (a.cost, a.grade) { (b, a) } else { (a, b) };
    let dg = (g1.grade as i32 - g2.grade as i32).unsigned_abs();
    let (grade, kb0, kb1, kl0, kl1) = if dg == 0 {
        (g1.grade + 1, 0.78f32, 0.31, 0.88, 0.50)
    } else if dg == 1 {
        (g1.grade.max(g2.grade), 0.79, 0.29, 0.89, 0.44)
    } else {
        (g1.grade.max(g2.grade), 0.80, 0.27, 0.90, 0.38)
    };
    // peak: post-order обход, left готов (1 камень), right требует свой peak
    let peak = a.peak.max(1 + b.peak);
    Gem {
        grade, cost: g1.cost + g2.cost,
        leech: cc(g1.leech, g2.leech, kl0, kl1),
        blood: cc(g1.blood, g2.blood, kb0, kb1),
        peak,
    }
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let path = args.get(2).map(|s| s.as_str()).unwrap_or("../gemforce-tables/table_mgcomb_full");
    let max_cost: u32 = args.get(3).and_then(|s| s.parse().ok()).unwrap_or(524288);

    eprintln!("Loading table up to {}...", max_cost);
    let t0 = Instant::now();
    let f = File::open(path).unwrap();
    let reader = BufReader::new(f);
    let mut lines = reader.lines();

    let pz: u32 = lines.next().unwrap().unwrap().trim().parse().unwrap();
    assert_eq!(pz, 1);
    for _ in 0..pz { lines.next(); }
    lines.next(); lines.next();

    let mut pools: Vec<Vec<Gem>> = Vec::with_capacity(max_cost as usize);
    pools.push(vec![Gem { grade: 0, cost: 1, leech: 1.0, blood: 1.0, peak: 1 }]);

    let mut count = 1u32;
    while count < max_cost {
        let pl = match lines.next() { Some(Ok(l)) => l, _ => break };
        let plen: usize = pl.trim().parse().unwrap_or(0);
        if plen == 0 { break; }
        let mut gems = Vec::with_capacity(plen);
        for _ in 0..plen {
            let rec = lines.next().unwrap().unwrap();
            let p: Vec<&str> = rec.trim().split(' ').collect();
            let vf = dec64(p[0]);
            let of = dec64(p[1]) as usize;
            let om = dec64(p[2]) as usize;
            let vm = count - 1 - vf;
            gems.push(combine(&pools[vf as usize][of], &pools[vm as usize][om]));
        }
        lines.next(); lines.next();
        pools.push(gems);
        count += 1;
        if count % 100000 == 0 { eprintln!("  loaded {}", count); }
    }
    eprintln!("Loaded {} costs in {:.1}s", pools.len(), t0.elapsed().as_secs_f64());

    // Распределение peak по всем камням
    let mut peak_hist: Vec<u64> = vec![0; 256];
    let mut total_gems = 0u64;
    let mut best_by_peak: Vec<Option<(f64, u32, Gem)>> = vec![None; 256];

    for (ci, pool) in pools.iter().enumerate() {
        let cost = (ci + 1) as u32;
        for g in pool {
            total_gems += 1;
            let pk = g.peak.min(255) as usize;
            peak_hist[pk] += 1;
            let gr = if cost > 1 { ((g.leech * g.blood) as f64).ln() / (cost as f64).ln() } else { 0.0 };
            if best_by_peak[pk].is_none() || gr > best_by_peak[pk].unwrap().0 {
                best_by_peak[pk] = Some((gr, cost, *g));
            }
        }
    }

    println!("\n=== Peak slot distribution (all {} gems) ===", total_gems);
    println!("{:>6} {:>10} {:>8}", "peak", "count", "%");
    let mut cumulative = 0u64;
    for pk in 1..=100 {
        if peak_hist[pk] > 0 {
            cumulative += peak_hist[pk];
            println!("{:>6} {:>10} {:>7.2}%", pk, peak_hist[pk], cumulative as f64 / total_gems as f64 * 100.0);
        }
    }

    println!("\n=== Best recipe by peak limit ===");
    println!("{:>6} {:>10} {:>9} {:>6} {:>12} {:>12}", "peak<=", "cost", "growth", "grade", "leech", "blood");
    for limit in [16, 20, 24, 28, 32, 36, 40, 48, 64] {
        let mut best: Option<(f64, u32, Gem)> = None;
        for pk in 1..=limit {
            if let Some((gr, c, g)) = best_by_peak[pk] {
                if best.is_none() || gr > best.unwrap().0 { best = Some((gr, c, g)); }
            }
        }
        if let Some((gr, c, g)) = best {
            println!("{:>6} {:>10} {:>9.6} {:>6} {:>12.4} {:>12.4}", limit, c, gr, g.grade + 1, g.leech, g.blood);
        }
    }

    // Сколько камней проходит peak <= 36
    let pass36: u64 = peak_hist[1..=36].iter().sum();
    println!("\nGems with peak <= 36: {} / {} ({:.2}%)", pass36, total_gems, pass36 as f64 / total_gems as f64 * 100.0);

    eprintln!("\nTotal: {:.1}s", t0.elapsed().as_secs_f64());
}
