// Beam search build: расширение leech table с топ-N разбиений.
// Загружает базу, строит новые cost используя только лучшие разбиения.
// Запуск: cargo run --release -- beam-build <table_path> <start_cost> <end_cost> [beam_width]

use std::fs::File;
use std::io::{BufRead, BufReader, BufWriter, Write};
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
fn enc64(mut n: u32) -> String {
    if n == 0 { return "0".into(); }
    let mut s = Vec::new();
    while n > 0 { s.push(B64[(n & 63) as usize]); n >>= 6; }
    String::from_utf8(s).unwrap()
}

#[derive(Clone, Copy)]
struct Gem { grade: u16, cost: u32, leech: f64, blood: f64 }
impl Gem {
    #[inline(always)] fn power(&self) -> f64 { self.leech * self.blood }
    fn growth(&self) -> f64 { if self.cost <= 1 { 0.0 } else { self.power().ln() / (self.cost as f64).ln() } }
}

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

fn pareto_cap(pool: &mut Vec<Gem>, cap: usize) {
    if pool.len() <= 1 { return; }
    pool.sort_unstable_by(|a, b| b.leech.partial_cmp(&a.leech).unwrap());
    let mut w = 0; let mut bb = f64::NEG_INFINITY;
    for r in 0..pool.len() { if pool[r].blood > bb { bb = pool[r].blood; pool[w] = pool[r]; w += 1; } }
    pool.truncate(w);
    pool.sort_unstable_by(|a, b| b.blood.partial_cmp(&a.blood).unwrap());
    let mut w = 0; let mut bl = f64::NEG_INFINITY;
    for r in 0..pool.len() { if pool[r].leech > bl { bl = pool[r].leech; pool[w] = pool[r]; w += 1; } }
    pool.truncate(w);
    if pool.len() > cap { pool.sort_unstable_by(|a, b| b.power().partial_cmp(&a.power()).unwrap()); pool.truncate(cap); }
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let path = args.get(2).map(|s| s.as_str()).unwrap_or("../gemforce-tables/table_leech_full");
    let start: u32 = args.get(3).and_then(|s| s.parse().ok()).unwrap_or(8388609);
    let end: u32 = args.get(4).and_then(|s| s.parse().ok()).unwrap_or(8500000);
    let beam: usize = args.get(5).and_then(|s| s.parse().ok()).unwrap_or(20);
    let out_path = format!("beam_table_{}_{}", start, end);

    eprintln!("Loading base table up to {}...", start - 1);
    let t0 = Instant::now();
    let f = File::open(path).unwrap();
    let reader = BufReader::with_capacity(1 << 20, f);
    let mut lines = reader.lines();
    let pz: u32 = lines.next().unwrap().unwrap().trim().parse().unwrap();
    assert_eq!(pz, 1);
    for _ in 0..pz { lines.next(); }
    lines.next(); lines.next();

    let base_max = start - 1;
    let mut pools: Vec<Vec<Gem>> = Vec::with_capacity(end as usize);
    pools.push(vec![Gem { grade: 0, cost: 1, leech: 1.0, blood: 1.0 }]);
    let mut count = 1u32;
    while count <= base_max {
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
        pools.push(gems);
        count += 1;
        if count % 2000000 == 0 { eprintln!("  loaded {}", count); }
    }
    eprintln!("Base loaded: {} costs in {:.1}s", pools.len(), t0.elapsed().as_secs_f64());

    // Beam build: используем топ-K стоимостей базы по Growth как якоря.
    // Для каждого нового cost проверяем c1 = cost - anchor и c1 = anchor.
    eprintln!("Beam={} build from {} to {} (anchor-based)...", beam, start, end);
    let t1 = Instant::now();
    let mut best_growth = 0.0f64;
    let mut best_cost = 0u32;
    let mut cands: Vec<Gem> = Vec::new();

    // Предвычисляем bp и топ-якоря по Growth
    let mut bp: Vec<f64> = pools.iter().map(|p| p.iter().map(|g| g.power()).fold(0.0f64, f64::max)).collect();
    
    // Топ-5000 стоимостей базы по Growth + все стоимости из известных рецептов
    let mut anchors: Vec<(f64, u32)> = (1000..base_max as usize)
        .filter(|&c| bp[c] > 0.0)
        .map(|c| (bp[c].ln() / ((c + 1) as f64).ln(), (c + 1) as u32))
        .collect();
    anchors.sort_unstable_by(|a, b| b.0.partial_cmp(&a.0).unwrap());
    anchors.truncate(5000);
    // Добавляем известные хорошие стоимости и их компоненты
    for &c in &[6454089u32, 4645151, 3395387, 2507975, 1865219, 1808938, 1393259, 1249764, 1043559, 887412, 782935, 587984, 441826, 332098, 249654, 200008, 150361, 120461, 96506, 77313, 58119, 46556, 37292, 29871, 23927, 19166, 15352, 12296, 9847, 7397, 5921, 4444, 3070075, 8388608, 1048576, 2097152, 4194304] {
        if c <= base_max { anchors.push((0.0, c)); }
    }
    let mut anchor_costs: Vec<u32> = anchors.iter().map(|a| a.1).collect();
    anchor_costs.sort_unstable();
    anchor_costs.dedup();
    eprintln!("  {} anchors selected", anchor_costs.len());

    let out_f = std::fs::OpenOptions::new().create(true).append(true).open(&out_path).unwrap();
    let mut out = BufWriter::new(out_f);

    for cost in start..=end {
        let mut split_set: Vec<u32> = Vec::with_capacity(1000);
        
        // Якоря как c1 и как c2 (без ограничения c1 <= cost/2!)
        for &a in &anchor_costs {
            if a >= cost / 11 && a < cost { split_set.push(a); }
            let c2 = cost.wrapping_sub(a);
            if c2 >= cost / 11 && c2 < cost && c2 > 0 { split_set.push(c2); }
        }
        // Сбалансированные +/- 100
        let half = cost / 2;
        for d in -100i32..=100 {
            let cc = (half as i32 + d).max(1) as u32;
            if cc >= cost / 11 && cc < cost { split_set.push(cc); }
        }
        split_set.sort_unstable();
        split_set.dedup();
        
        // Оценка через bp O(1). bp[i] = best power для стоимости i+1.
        let mut scored: Vec<(f64, u32)> = split_set.iter()
            .filter(|&&c1| {
                let c2 = cost - c1;
                (c1 as usize) < bp.len() && (c2 as usize) < bp.len() && bp[(c1 - 1) as usize] > 0.0 && bp[(c2 - 1) as usize] > 0.0
            })
            .map(|&c1| (bp[(c1 - 1) as usize] * bp[(cost - c1 - 1) as usize], c1))
            .collect();
        scored.sort_unstable_by(|a, b| b.0.partial_cmp(&a.0).unwrap());
        
        // Debug для cost 6454089
        if cost == 6454089 {
            eprintln!("DEBUG cost 6454089: split_set={}, scored={}", split_set.len(), scored.len());
            let has_4645151 = split_set.contains(&4645151);
            let in_scored = scored.iter().any(|s| s.1 == 4645151);
            eprintln!("  4645151 in split_set={}, in scored={}", has_4645151, in_scored);
            if let Some(pos) = scored.iter().position(|s| s.1 == 4645151) {
                eprintln!("  4645151 rank={} score={:.6}", pos, scored[pos].0);
            }
            eprintln!("  top-5 scored: {:?}", &scored[..5.min(scored.len())]);
        }
        
        scored.truncate(beam);

        cands.clear();
        for (_, c1) in &scored {
            let c2 = cost - c1;
            let p1 = &pools[(*c1 - 1) as usize];
            let p2 = &pools[(c2 - 1) as usize];
            for g1 in p1 {
                for g2 in p2 {
                    let dg = (g1.grade as i32 - g2.grade as i32).unsigned_abs();
                    if dg > 2 { continue; }
                    cands.push(combine(g1, g2));
                }
            }
        }
        pareto_cap(&mut cands, 32);

        write!(out, "{}\n", cands.len()).unwrap();
        
        let new_bp = cands.iter().map(|g| g.power()).fold(0.0f64, f64::max);
        bp.push(new_bp);
        
        if let Some(bg) = cands.iter().max_by(|a, b| a.power().partial_cmp(&b.power()).unwrap()) {
            let gr = bg.growth();
            if gr > best_growth { best_growth = gr; best_cost = cost; }
        }

        pools.push(cands.clone());
        if cost % 10000 == 0 || cost == end {
            let elapsed = t1.elapsed().as_secs_f64();
            let rate = (cost - start + 1) as f64 / elapsed;
            let eta = (end - cost) as f64 / rate;
            eprintln!("  cost {} pool {} best G={:.6} | {:.1}s {:.0}/s ETA {:.0}s",
                cost, cands.len(), best_growth, elapsed, rate, eta);
        }
    }
    out.flush().unwrap();

    println!("\nBest: cost={} Growth={:.6}", best_cost, best_growth);
    println!("Reference mc6454089: Growth=0.647338");
    eprintln!("Total: {:.1}s", t0.elapsed().as_secs_f64());
}
