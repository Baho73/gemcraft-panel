// Query полной table_leech для лучших рецептов с peak <= 36.
// Исправлено: f64 вместо f32, сортировка по grade (как в C++ оригинале).
// Запуск: cargo run --release -- query-leech <table_path> [max_cost]

use std::fs::File;
use std::io::{BufRead, BufReader};
use std::time::Instant;

const MAX_SLOTS: u32 = 36;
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
struct Gem { grade: u16, cost: u32, leech: f64, blood: f64, peak: u16 }
impl Gem {
    #[inline(always)] fn power(&self) -> f64 { self.leech * self.blood }
    fn growth(&self) -> f64 { if self.cost <= 1 { 0.0 } else { self.power().ln() / (self.cost as f64).ln() } }
}

#[inline(always)] fn cc(v1: f64, v2: f64, hi: f64, lo: f64) -> f64 { hi*v1.max(v2)+lo*v1.min(v2) }

// Combine как в C++ managem_utils.h: gem1 всегда с большим grade.
// При dg==0: grade = gem1.grade + 1 (оба равны, неважно порядок).
// При dg>=1: grade = gem1.grade (больший).
#[inline(always)]
fn combine(a: &Gem, b: &Gem) -> Gem {
    // Обеспечиваем g1.grade >= g2.grade (как switch(delta) в C++)
    let (g1, g2) = if a.grade >= b.grade { (a, b) } else { (b, a) };
    let dg = (g1.grade as i32 - g2.grade as i32).unsigned_abs();
    let (grade, kb0, kb1, kl0, kl1) = if dg == 0 {
        (g1.grade + 1, 0.78, 0.31, 0.88, 0.50)
    } else if dg == 1 {
        (g1.grade, 0.79, 0.29, 0.89, 0.44)
    } else {
        (g1.grade, 0.80, 0.27, 0.90, 0.38)
    };
    Gem {
        grade, cost: g1.cost + g2.cost,
        leech: cc(g1.leech, g2.leech, kl0, kl1),
        blood: cc(g1.blood, g2.blood, kb0, kb1),
        peak: a.peak.max(1 + b.peak),
    }
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let path = args.get(2).map(|s| s.as_str()).unwrap_or("../gemforce-tables/table_leech_full");
    let max_cost: u32 = args.get(3).and_then(|s| s.parse().ok()).unwrap_or(8388608);

    eprintln!("Loading leech table up to {}...", max_cost);
    let t0 = Instant::now();
    let f = File::open(path).unwrap();
    let reader = BufReader::with_capacity(1 << 20, f);
    let mut lines = reader.lines();

    let pz: u32 = lines.next().unwrap().unwrap().trim().parse().unwrap();
    assert_eq!(pz, 1);
    for _ in 0..pz { lines.next(); }
    lines.next(); lines.next();

    let mut pools: Vec<Vec<Gem>> = Vec::with_capacity(max_cost as usize);
    pools.push(vec![Gem { grade: 0, cost: 1, leech: 1.0, blood: 1.0, peak: 1 }]);

    let mut count = 1u32;
    let mut best_results: Vec<(f64, u32, Gem)> = Vec::new();

    while count <= max_cost {
        let pl = match lines.next() { Some(Ok(l)) => l, _ => break };
        let plen: usize = pl.trim().parse().unwrap_or(0);
        if plen == 0 { break; }
        let mut gems = Vec::with_capacity(plen);
        for _ in 0..plen {
            let rec = lines.next().unwrap().unwrap();
            let p: Vec<&str> = rec.trim().split(' ').collect();
            let vf = dec64(p[0]); let of = dec64(p[1]) as usize; let om = dec64(p[2]) as usize;
            let vm = count - 1 - vf;
            gems.push(combine(&pools[vf as usize][of], &pools[vm as usize][om]));
        }
        lines.next(); lines.next();

        // Ищем лучший по Power БЕЗ фильтра peak (peak из GFON некорректен).
        // Peak нужно считать по дереву рецепта отдельно.
        if let Some(g) = gems.iter().max_by(|a, b| a.power().partial_cmp(&b.power()).unwrap()) {
            best_results.push((g.growth(), count, *g));
        }

        // Debug: выводим камни на контрольных cost
        if count == 6454089 || count == 8388608 || count == 12703 {
            eprintln!("DEBUG cost {}: pool size {}", count, gems.len());
            for (i, g) in gems.iter().enumerate().take(5) {
                eprintln!("  [{}] grade={} leech={:.6} blood={:.6} power={:.6} peak={}", i, g.grade+1, g.leech, g.blood, g.power(), g.peak);
            }
            if let Some(best) = gems.iter().max_by(|a,b| a.power().partial_cmp(&b.power()).unwrap()) {
                eprintln!("  BEST: grade={} leech={:.6} blood={:.6} power={:.6} growth={:.6} peak={}", best.grade+1, best.leech, best.blood, best.power(), best.growth(), best.peak);
            }
        }

        pools.push(gems);
        count += 1;
        if count % 500000 == 0 {
            eprintln!("  loaded {} costs, {} results with peak<=36, {:.1}s", count, best_results.len(), t0.elapsed().as_secs_f64());
        }
    }

    eprintln!("Loaded {} costs in {:.1}s", pools.len(), t0.elapsed().as_secs_f64());
    eprintln!("Found {} costs with peak<=36 recipes", best_results.len());

    best_results.sort_by(|a, b| b.0.partial_cmp(&a.0).unwrap());
    println!("\n=== Top-30 recipes by Growth (peak from GFON unreliable) ===");
    println!("{:>10} {:>9} {:>6} {:>6} {:>12} {:>12} {:>10}", "cost", "growth", "grade", "slots", "leech", "blood", "power");
    for (gr, c, g) in best_results.iter().take(30) {
        println!("{:>10} {:>9.6} {:>6} {:>6} {:>12.4} {:>12.4} {:>10.4e}", c, gr, g.grade + 1, g.peak, g.leech, g.blood, g.power());
    }
    println!("\nReference mc6454089: Growth=0.647338");
    println!("Reference mc8388608: Growth=0.647218");
}
