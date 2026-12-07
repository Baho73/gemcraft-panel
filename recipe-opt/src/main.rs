// Query table_leech: топ по Growth, затем peak только для кандидатов.
// Двухфазный подход: 1) загрузка + топ-K без peak, 2) peak для кандидатов.
// Запуск: cargo run --release -- query-leech <table_path> [max_cost]

use std::fs::File;
use std::io::{BufRead, BufReader};
use std::time::Instant;

const MAX_SLOTS: u32 = 36;
const TOP_K: usize = 200; // кандидатов для проверки peak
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
struct Gem { grade: u16, cost: u32, leech: f64, blood: f64 }
impl Gem {
    #[inline(always)] fn power(&self) -> f64 { self.leech * self.blood }
    fn growth(&self) -> f64 { if self.cost <= 1 { 0.0 } else { self.power().ln() / (self.cost as f64).ln() } }
}

#[derive(Clone, Copy)]
struct Parents { fp: u32, fi: u32, mi: u32 } // father_pool, father_idx, mother_idx

#[inline(always)] fn cc(v1: f64, v2: f64, hi: f64, lo: f64) -> f64 { hi*v1.max(v2)+lo*v1.min(v2) }
#[inline(always)]
fn combine(a: &Gem, b: &Gem) -> Gem {
    let (g1, g2) = if a.grade >= b.grade { (a, b) } else { (b, a) };
    let dg = (g1.grade as i32 - g2.grade as i32).unsigned_abs();
    let (grade, kb0, kb1, kl0, kl1) = if dg == 0 {
        (g1.grade + 1, 0.78, 0.31, 0.88, 0.50)
    } else if dg == 1 {
        (g1.grade, 0.79, 0.29, 0.89, 0.44)
    } else {
        (g1.grade, 0.80, 0.27, 0.90, 0.38)
    };
    Gem { grade, cost: g1.cost + g2.cost, leech: cc(g1.leech, g2.leech, kl0, kl1), blood: cc(g1.blood, g2.blood, kb0, kb1) }
}

// Рекурсивный peak с мемоизацией. pp = плоский массив родителей по пулам.
fn tree_peak(pp: &[Vec<Parents>], pool: u32, idx: u32, cache: &mut Vec<Vec<Option<u32>>>) -> u32 {
    if let Some(p) = cache[pool as usize][idx as usize] { return p; }
    let par = pp[pool as usize][idx as usize];
    if par.fp == u32::MAX {
        cache[pool as usize][idx as usize] = Some(1);
        return 1;
    }
    let vm = pool - 1 - par.fp;
    let pl = tree_peak(pp, par.fp, par.fi, cache);
    let pr = tree_peak(pp, vm, par.mi, cache);
    let peak = pl.max(1 + pr).min(pr.max(1 + pl));
    cache[pool as usize][idx as usize] = Some(peak);
    peak
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let path = args.get(2).map(|s| s.as_str()).unwrap_or("../gemforce-tables/table_leech_full");
    let max_cost: u32 = args.get(3).and_then(|s| s.parse().ok()).unwrap_or(8388608);

    eprintln!("Phase 1: Loading table up to {}, collecting top-{} by Growth...", max_cost, TOP_K);
    let t0 = Instant::now();
    let f = File::open(path).unwrap();
    let reader = BufReader::with_capacity(1 << 20, f);
    let mut lines = reader.lines();

    let pz: u32 = lines.next().unwrap().unwrap().trim().parse().unwrap();
    assert_eq!(pz, 1);
    for _ in 0..pz { lines.next(); }
    lines.next(); lines.next();

    let mut pools: Vec<Vec<Gem>> = Vec::with_capacity(max_cost as usize);
    let mut pp: Vec<Vec<Parents>> = Vec::with_capacity(max_cost as usize);
    pools.push(vec![Gem { grade: 0, cost: 1, leech: 1.0, blood: 1.0 }]);
    pp.push(vec![Parents { fp: u32::MAX, fi: 0, mi: 0 }]);

    // Мин-куча топ-K по Growth
    let mut top: Vec<(f64, u32, u32)> = Vec::with_capacity(TOP_K + 1); // (growth, cost, idx_in_pool)
    let mut count = 1u32;

    while count <= max_cost {
        let pl = match lines.next() { Some(Ok(l)) => l, _ => break };
        let plen: usize = pl.trim().parse().unwrap_or(0);
        if plen == 0 { break; }
        let mut gems = Vec::with_capacity(plen);
        let mut parents = Vec::with_capacity(plen);
        for _ in 0..plen {
            let rec = lines.next().unwrap().unwrap();
            let p: Vec<&str> = rec.trim().split(' ').collect();
            let vf = dec64(p[0]); let of = dec64(p[1]); let om = dec64(p[2]);
            let vm = count - 1 - vf;
            gems.push(combine(&pools[vf as usize][of as usize], &pools[vm as usize][om as usize]));
            parents.push(Parents { fp: vf, fi: of, mi: om });
        }
        lines.next(); lines.next();

        // Лучший по Power в этом пуле
        if let Some((bi, bg)) = gems.iter().enumerate().max_by(|(_, a), (_, b)| a.power().partial_cmp(&b.power()).unwrap()) {
            let gr = bg.growth();
            if top.len() < TOP_K || gr > top.last().unwrap().0 {
                top.push((gr, count, bi as u32));
                top.sort_unstable_by(|a, b| b.0.partial_cmp(&a.0).unwrap());
                top.truncate(TOP_K);
            }
        }

        pools.push(gems);
        pp.push(parents);
        count += 1;
        if count % 1000000 == 0 {
            eprintln!("  loaded {} costs, top Growth={:.6}, {:.1}s", count, top.first().map(|t| t.0).unwrap_or(0.0), t0.elapsed().as_secs_f64());
        }
    }

    eprintln!("Phase 1 done: {} costs in {:.1}s", pools.len(), t0.elapsed().as_secs_f64());
    eprintln!("Phase 2: Computing tree peak for {} candidates...", top.len());
    let t1 = Instant::now();

    let mut cache: Vec<Vec<Option<u32>>> = pp.iter().map(|p| vec![None; p.len()]).collect();
    let mut results: Vec<(f64, u32, Gem, u32)> = Vec::new();

    for &(gr, cost, idx) in &top {
        let peak = tree_peak(&pp, cost - 1, idx, &mut cache);
        if peak <= MAX_SLOTS {
            let g = pools[(cost - 1) as usize][idx as usize];
            results.push((gr, cost, g, peak));
        }
    }

    eprintln!("Phase 2 done in {:.1}s, {} pass peak<=36", t1.elapsed().as_secs_f64(), results.len());

    results.sort_by(|a, b| b.0.partial_cmp(&a.0).unwrap());
    println!("\n=== Top recipes with correct peak <= {} ===", MAX_SLOTS);
    println!("{:>10} {:>9} {:>6} {:>6} {:>12} {:>12} {:>10}", "cost", "growth", "grade", "slots", "leech", "blood", "power");
    for (gr, c, g, pk) in results.iter().take(30) {
        println!("{:>10} {:>9.6} {:>6} {:>6} {:>12.4} {:>12.4} {:>10.4e}", c, gr, g.grade + 1, pk, g.leech, g.blood, g.power());
    }
    println!("\nReference mc6454089: Growth=0.647338, peak=21");
    eprintln!("\nTotal: {:.1}s", t0.elapsed().as_secs_f64());
}
