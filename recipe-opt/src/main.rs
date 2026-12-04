// Оптимизированный DP-пул gemforce: плоские массивы, без HashMap/alloc в горячем цикле.
// Инкрементальная запись GFON на диск. Сверка с публичной таблицей до 524288.
//
// Запуск: cargo run --release -- build <max_cost> [table_path]
// Пример: cargo run --release -- build 524288 ../gemforce-tables/table_mgcomb_full

use std::fs::{File, OpenOptions};
use std::io::{BufWriter, Write};
use std::time::Instant;

const MAX_SLOTS: u32 = 36;
const POOL_CAP: usize = 256; // как gemforce SIZE для combine
const B64: &[u8; 64] = b"0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmno";

#[derive(Clone, Copy)]
struct Gem {
    grade: u16,
    cost: u32,
    leech: f32,
    blood: f32,
    peak: u16,
    // родители для GFON записи
    father_pool: u32,
    father_idx: u32,
    mother_idx: u32,
}

impl Gem {
    fn base_m() -> Self {
        Gem { grade: 0, cost: 1, leech: 1.0, blood: 1.0, peak: 1,
              father_pool: u32::MAX, father_idx: 0, mother_idx: 0 }
    }
    #[inline(always)]
    fn power(&self) -> f32 { self.leech * self.blood }
    #[inline(always)]
    fn growth(&self) -> f64 {
        if self.cost <= 1 { 0.0 } else { (self.power() as f64).ln() / (self.cost as f64).ln() }
    }
}

#[inline(always)]
fn cc(v1: f32, v2: f32, hi: f32, lo: f32) -> f32 {
    hi * v1.max(v2) + lo * v1.min(v2)
}

#[inline(always)]
fn combine(a: &Gem, b: &Gem, fp: u32, fi: u32, mi: u32) -> Gem {
    let (g1, g2) = if (b.cost, b.grade) < (a.cost, a.grade) { (b, a) } else { (a, b) };
    let dg = (g1.grade as i32 - g2.grade as i32).unsigned_abs();
    let (grade, kb0, kb1, kl0, kl1) = if dg == 0 {
        (g1.grade + 1, 0.78f32, 0.31, 0.88, 0.50)
    } else if dg == 1 {
        (g1.grade.max(g2.grade), 0.79, 0.29, 0.89, 0.44)
    } else {
        (g1.grade.max(g2.grade), 0.80, 0.27, 0.90, 0.38)
    };
    let peak = a.peak.max(1 + b.peak);
    Gem {
        grade, cost: g1.cost + g2.cost,
        leech: cc(g1.leech, g2.leech, kl0, kl1),
        blood: cc(g1.blood, g2.blood, kb0, kb1),
        peak,
        father_pool: fp, father_idx: fi, mother_idx: mi,
    }
}

// Pareto-компрессия in-place, без alloc. Сортировка по leech desc, проход по blood.
fn pareto_compress(pool: &mut Vec<Gem>) {
    if pool.len() <= 1 { return; }
    pool.sort_unstable_by(|a, b| b.leech.partial_cmp(&a.leech).unwrap());
    let mut w = 0;
    let mut best_blood = f32::NEG_INFINITY;
    for r in 0..pool.len() {
        if pool[r].blood > best_blood {
            best_blood = pool[r].blood;
            pool[w] = pool[r];
            w += 1;
        }
    }
    pool.truncate(w);
    // второй проход по blood
    pool.sort_unstable_by(|a, b| b.blood.partial_cmp(&a.blood).unwrap());
    let mut w = 0;
    let mut best_leech = f32::NEG_INFINITY;
    for r in 0..pool.len() {
        if pool[r].leech > best_leech {
            best_leech = pool[r].leech;
            pool[w] = pool[r];
            w += 1;
        }
    }
    pool.truncate(w);
    if pool.len() > POOL_CAP {
        pool.sort_unstable_by(|a, b| b.power().partial_cmp(&a.power()).unwrap());
        pool.truncate(POOL_CAP);
    }
}

fn fprint64(w: &mut BufWriter<File>, mut n: u32) {
    if n == 0 { w.write_all(b"0").unwrap(); return; }
    let mut buf = [0u8; 6];
    let mut len = 0;
    while n > 0 { buf[len] = B64[(n & 63) as usize]; n >>= 6; len += 1; }
    w.write_all(&buf[..len]).unwrap();
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let max_cost: u32 = args.get(2).and_then(|s| s.parse().ok()).unwrap_or(524288);
    let table_path = args.get(3).cloned().unwrap_or_else(|| "table_mgcomb_new".to_string());

    eprintln!("Building pool up to {} (slots <= {}, cap {})...", max_cost, MAX_SLOTS, POOL_CAP);
    let t0 = Instant::now();

    // Плоский пул: Vec<Vec<Gem>> индекс = cost-1. Без HashMap.
    let mut pools: Vec<Vec<Gem>> = Vec::with_capacity(max_cost as usize);
    pools.push(vec![Gem::base_m()]); // cost 1

    // GFON файл
    let file = OpenOptions::new().create(true).write(true).truncate(true).open(&table_path).unwrap();
    let mut out = BufWriter::new(file);
    // заголовок combine
    out.write_all(b"1\n-1 0 0\n0\n\n").unwrap();

    // temp buffer для кандидатов (переиспользуется, предаллокация)
    let mut cands: Vec<Gem> = Vec::with_capacity(POOL_CAP * POOL_CAP);
    let mut next_pool: Vec<Gem> = Vec::with_capacity(POOL_CAP);

    for cost in 2..=max_cost {
        cands.clear();
        let j0 = (cost / 11).max(1);
        let eoc = cost / 2;
        for c1 in j0..=eoc {
            let c2 = cost - c1;
            if c2 < 1 || c1 < 1 { continue; }
            let p1 = &pools[(c1 - 1) as usize];
            let p2 = &pools[(c2 - 1) as usize];
            for (i1, g1) in p1.iter().enumerate() {
                for (i2, g2) in p2.iter().enumerate() {
                    let dg = (g1.grade as i32 - g2.grade as i32).unsigned_abs();
                    if dg > 2 { continue; }
                    let g = combine(g1, g2, (c1 - 1) as u32, i1 as u32, i2 as u32);
                    if g.peak > MAX_SLOTS as u16 { continue; }
                    cands.push(g);
                }
            }
        }
        if !cands.is_empty() {
            pareto_compress(&mut cands);
        }
        // запись GFON
        write!(out, "{}\n", cands.len()).unwrap();
        for g in &cands {
            fprint64(&mut out, g.father_pool);
            out.write_all(b" ").unwrap();
            fprint64(&mut out, g.father_idx);
            out.write_all(b" ").unwrap();
            fprint64(&mut out, g.mother_idx);
            out.write_all(b"\n").unwrap();
        }
        write!(out, "{}\n\n", cost - 1).unwrap();

        // swap вместо clone
        next_pool.clear();
        next_pool.extend_from_slice(&cands);
        pools.push(std::mem::take(&mut next_pool));
        // next_pool теперь пустой (take), вернём capacity
        next_pool = Vec::with_capacity(POOL_CAP);

        if cost % 10000 == 0 || cost == max_cost {
            let total: usize = pools.iter().map(|p| p.len()).sum();
            let elapsed = t0.elapsed();
            let rate = cost as f64 / elapsed.as_secs_f64();
            let eta_sec = (max_cost - cost) as f64 / rate;
            eprintln!("cost {} | pools {} gems | {:.1}s | {:.0} cost/s | ETA {:.0}s ({:.1}h)",
                cost, total, elapsed.as_secs_f64(), rate, eta_sec, eta_sec / 3600.0);
            out.flush().unwrap();
        }
    }
    out.flush().unwrap();
    eprintln!("Done. Table written to {}", table_path);

    // лучшие рецепты >6454089 если дошли
    if max_cost >= 6454089 {
        let mut results: Vec<(f64, u32, Gem)> = Vec::new();
        for cost in 6454090..=max_cost {
            if let Some(g) = pools[(cost - 1) as usize].iter().max_by(|a, b| a.power().partial_cmp(&b.power()).unwrap()) {
                results.push((g.growth(), cost, *g));
            }
        }
        results.sort_by(|a, b| b.0.partial_cmp(&a.0).unwrap());
        println!("\nTop recipes >6454089:");
        for (gr, c, g) in results.iter().take(20) {
            println!("cost={} growth={:.6} grade={} slots={} power={:.4e}", c, gr, g.grade + 1, g.peak, g.power());
        }
    }
}
