// Фильтрованный DP: grade-окно + beam по разбиениям + онлайн-Pareto.
// Проверка на публичной таблице до 32768, затем build до 8.4M.
// Запуск: cargo run --release -- filtered <table_path> <max_cost>

use std::fs::File;
use std::io::{BufRead, BufReader};
use std::time::Instant;

const MAX_SLOTS: u32 = 36;
const POOL_CAP: usize = 32;
const BEAM_WIDTH: usize = 20; // топ-N разбиений
const GRADE_WINDOW: i32 = 1;  // +/- от предсказанного grade

#[derive(Clone, Copy)]
struct Gem { grade: u16, cost: u32, leech: f32, blood: f32, peak: u16 }
impl Gem {
    fn base_m() -> Self { Gem { grade: 0, cost: 1, leech: 1.0, blood: 1.0, peak: 1 } }
    #[inline(always)] fn power(&self) -> f32 { self.leech * self.blood }
    fn growth(&self) -> f64 { if self.cost <= 1 { 0.0 } else { (self.power() as f64).ln() / (self.cost as f64).ln() } }
}

#[inline(always)] fn cc(v1: f32, v2: f32, hi: f32, lo: f32) -> f32 { hi*v1.max(v2)+lo*v1.min(v2) }
#[inline(always)]
fn combine(a: &Gem, b: &Gem) -> Gem {
    let (g1,g2) = if (b.cost,b.grade)<(a.cost,a.grade) {(b,a)} else {(a,b)};
    let dg = (g1.grade as i32 - g2.grade as i32).unsigned_abs();
    let (grade,kb0,kb1,kl0,kl1) = if dg==0 {(g1.grade+1,0.78f32,0.31,0.88,0.50)}
        else if dg==1 {(g1.grade.max(g2.grade),0.79,0.29,0.89,0.44)}
        else {(g1.grade.max(g2.grade),0.80,0.27,0.90,0.38)};
    Gem{grade,cost:g1.cost+g2.cost,leech:cc(g1.leech,g2.leech,kl0,kl1),blood:cc(g1.blood,g2.blood,kb0,kb1),peak:a.peak.max(1+b.peak)}
}

fn predicted_grade(cost: u32) -> i32 {
    ((cost as f64).log2() * 0.95).floor() as i32
}

// Pareto in-place + cap
fn pareto(pool: &mut Vec<Gem>) {
    if pool.len()<=1 {return;}
    pool.sort_unstable_by(|a,b| b.leech.partial_cmp(&a.leech).unwrap());
    let mut w=0; let mut bb=f32::NEG_INFINITY;
    for r in 0..pool.len(){if pool[r].blood>bb{bb=pool[r].blood;pool[w]=pool[r];w+=1;}}
    pool.truncate(w);
    pool.sort_unstable_by(|a,b| b.blood.partial_cmp(&a.blood).unwrap());
    let mut w=0; let mut bl=f32::NEG_INFINITY;
    for r in 0..pool.len(){if pool[r].leech>bl{bl=pool[r].leech;pool[w]=pool[r];w+=1;}}
    pool.truncate(w);
    if pool.len()>POOL_CAP{pool.sort_unstable_by(|a,b| b.power().partial_cmp(&a.power()).unwrap());pool.truncate(POOL_CAP);}
}

const B64:&[u8;64]=b"0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmno";
fn dec64(s:&str)->u32{let mut n=0u32;for(m,c)in s.chars().enumerate(){let i=B64.iter().position(|&x|x==c as u8).unwrap_or(0);n+=(i as u32)<<(6*m);}n}

fn load_table(path:&str, max_cost:u32)->Vec<Vec<Gem>>{
    let f=File::open(path).unwrap();let reader=BufReader::new(f);
    let mut pools:Vec<Vec<Gem>>=Vec::with_capacity(max_cost as usize);
    pools.push(vec![Gem::base_m()]);
    let mut lines=reader.lines();
    let pz:u32=lines.next().unwrap().unwrap().trim().parse().unwrap();assert_eq!(pz,1);
    for _ in 0..pz{lines.next();}
    lines.next();lines.next();
    let mut count=1u32;
    while count<max_cost{
        let pl=match lines.next(){Some(Ok(l))=>l,_=>break};
        let plen:usize=pl.trim().parse().unwrap_or(0);if plen==0{break;}
        let mut gems=Vec::with_capacity(plen);
        for _ in 0..plen{
            let rec=lines.next().unwrap().unwrap();let p:Vec<&str>=rec.trim().split(' ').collect();
            let vf=dec64(p[0]);let of=dec64(p[1])as usize;let om=dec64(p[2])as usize;
            let vm=count-1-vf;
            gems.push(combine(&pools[vf as usize][of],&pools[vm as usize][om]));
        }
        lines.next();lines.next();
        pools.push(gems);count+=1;
        if count%50000==0{eprintln!("  loaded {}",count);}
    }
    eprintln!("Loaded {} costs",pools.len());pools
}

fn main(){
    let args:Vec<String>=std::env::args().collect();
    let table_path=args.get(2).map(|s|s.as_str()).unwrap_or("../gemforce-tables/table_mgcappr");
    let max_cost:u32=args.get(3).and_then(|s|s.parse().ok()).unwrap_or(32768);

    eprintln!("Loading base table...");
    let t0=Instant::now();
    let base_max = 32768u32.min(max_cost);
    let mut pools=load_table(table_path, base_max);
    eprintln!("Base loaded in {:.1}s",t0.elapsed().as_secs_f64());

    // === ФАЗА 1: проверка фильтров на известных cost ===
    eprintln!("\n=== Filter validation on known costs ===");
    let test_costs = [1024u32, 4096, 8192, 16384, 32768];
    for &tc in &test_costs {
        if tc > base_max || (tc as usize) > pools.len() { continue; }
        let pool = &pools[(tc-1) as usize];
        if pool.is_empty() { continue; }
        let best_full = pool.iter().max_by(|a,b| a.power().partial_cmp(&b.power()).unwrap()).unwrap();
        let pg = predicted_grade(tc);
        // фильтр grade
        let filtered: Vec<&Gem> = pool.iter().filter(|g| (g.grade as i32 - pg).abs() <= GRADE_WINDOW).collect();
        let best_filt = filtered.iter().max_by(|a,b| a.power().partial_cmp(&b.power()).unwrap());
        let kept = best_filt.map_or(false, |g| g.cost == best_full.cost && (g.power()-best_full.power()).abs() < 1e-3);
        eprintln!("  cost {}: full_best Power={:.4} grade={} | grade-filter kept={} ({} gems -> {})",
            tc, best_full.power(), best_full.grade+1, kept, pool.len(), filtered.len());
    }

    // === ФАЗА 2: filtered build beyond base ===
    if max_cost > base_max {
        pools.resize(max_cost as usize, Vec::new());
        eprintln!("\nBuilding filtered from {} to {}...", base_max+1, max_cost);
    let t1=Instant::now();
    let mut cands:Vec<Gem>=Vec::with_capacity(POOL_CAP*POOL_CAP*BEAM_WIDTH);

    for cost in (base_max+1)..=max_cost {
        cands.clear();
        let pg = predicted_grade(cost);
        let j0 = (cost/11).max(1);
        let eoc = cost/2;

        // Beam: оцениваем каждое разбиение по ожидаемому Power и берём топ-BEAM_WIDTH
        // Оценка: Power(c1)*Power(c2) * combine_factor (приблизительно)
        let mut splits: Vec<(f64, u32)> = Vec::new();
        for c1 in j0..=eoc {
            let c2 = cost - c1;
            let i1=(c1-1)as usize; let i2=(c2-1)as usize;
            if i1>=pools.len()||i2>=pools.len(){continue;}
            let p1=&pools[i1]; let p2=&pools[i2];
            if p1.is_empty()||p2.is_empty(){continue;}
            // оценка: лучший Power каждой части
            let bp1 = p1.iter().map(|g| g.power()).fold(0.0f32, f32::max);
            let bp2 = p2.iter().map(|g| g.power()).fold(0.0f32, f32::max);
            let score = (bp1 as f64) * (bp2 as f64);
            splits.push((score, c1));
        }
        splits.sort_unstable_by(|a,b| b.0.partial_cmp(&a.0).unwrap());
        splits.truncate(BEAM_WIDTH);

        for (_, c1) in &splits {
            let c2 = cost - c1;
            let i1=(*c1-1)as usize; let i2=(c2-1)as usize;
            let p1=&pools[i1]; let p2=&pools[i2];
            for g1 in p1 {
                // grade filter на g1
                if (g1.grade as i32 - predicted_grade(*c1)).abs() > GRADE_WINDOW + 1 { continue; }
                for g2 in p2 {
                    if (g2.grade as i32 - predicted_grade(c2)).abs() > GRADE_WINDOW + 1 { continue; }
                    let dg=(g1.grade as i32-g2.grade as i32).unsigned_abs();
                    if dg>2{continue;}
                    let g=combine(g1,g2);
                    // grade filter на результат
                    if (g.grade as i32 - pg).abs() > GRADE_WINDOW { continue; }
                    cands.push(g);
                }
            }
        }
        if !cands.is_empty(){pareto(&mut cands);}
        pools[(cost-1)as usize]=cands.clone();

        if cost % 10000 == 0 || cost == max_cost {
            let elapsed=t1.elapsed().as_secs_f64();
            let rate=(cost-base_max)as f64/elapsed;
            let eta=(max_cost-cost)as f64/rate;
            eprintln!("  cost {} pool {} | {:.1}s | {:.0}/s | ETA {:.0}s ({:.1}h)",
                cost, cands.len(), elapsed, rate, eta, eta/3600.0);
        }
    }
    } // end if max_cost > base_max

    // результаты по ВСЕМУ диапазону включая базу
    println!("\n=== Best recipes with peak <= {} ===", MAX_SLOTS);
    let mut results:Vec<(f64,u32,Gem)>=Vec::new();
    let mut debug_count = 0u64;
    for cost in 1..=max_cost {
        let i=(cost-1)as usize;
        if i >= pools.len() { continue; }
        let pool = &pools[i];
        if cost == 32546 || cost == 32768 {
            eprintln!("DEBUG cost {}: pool size {}, peaks: {:?}", cost, pool.len(),
                pool.iter().take(5).map(|g| g.peak).collect::<Vec<_>>());
        }
        if let Some(g)=pool.iter().filter(|g| g.peak<=MAX_SLOTS as u16).max_by(|a,b|a.power().partial_cmp(&b.power()).unwrap()){
            results.push((g.growth(),cost,*g));
            debug_count += 1;
        }
    }
    eprintln!("DEBUG: total costs with peak<=36: {}", debug_count);
    results.sort_by(|a,b|b.0.partial_cmp(&a.0).unwrap());
    println!("{:>10} {:>9} {:>6} {:>6} {:>12}", "cost","growth","grade","slots","power");
    for(gr,c,g)in results.iter().take(20){
        println!("{:>10} {:>9.6} {:>6} {:>6} {:>12.4e}",c,gr,g.grade+1,g.peak,g.power());
    }
    println!("\nReference 6454089: Growth=0.647338");
    eprintln!("\nTotal: {:.1}s",t0.elapsed().as_secs_f64());
}
