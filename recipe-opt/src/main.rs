// Прореженный иерархический DP: сетка cost с шагом 1024 от 524288 до 20M.
// Загружает базу до 524288, строит только узлы сетки.
// Для каждого узла i: перебор c1 по сетке, pool[c1] x pool[i-c1] (округлённый).
// K=32, |Δgrade|<=2, слотов <=36. Аппроксимация округления до сетки.
//
// Запуск: cargo run --release -- sparse <table_path> [max_cost]

use std::fs::File;
use std::io::{BufRead, BufReader};
use std::time::Instant;

const MAX_SLOTS: u32 = 36;
const POOL_CAP: usize = 32;
const STEP: u32 = 1024;
const BASE_MAX: u32 = 524288;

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

fn load_table(path:&str)->Vec<Vec<Gem>>{
    let f=File::open(path).unwrap();let reader=BufReader::new(f);
    let mut pools:Vec<Vec<Gem>>=Vec::with_capacity(BASE_MAX as usize);
    pools.push(vec![Gem::base_m()]);
    let mut lines=reader.lines();
    let pz:u32=lines.next().unwrap().unwrap().trim().parse().unwrap();assert_eq!(pz,1);
    for _ in 0..pz{lines.next();}
    lines.next();lines.next();
    let mut count=1u32;
    while count<BASE_MAX{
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
        if count%100000==0{eprintln!("  loaded {}",count);}
    }
    eprintln!("Loaded {} costs",pools.len());pools
}

fn main(){
    let args:Vec<String>=std::env::args().collect();
    let table_path=args.get(2).map(|s|s.as_str()).unwrap_or("../gemforce-tables/table_mgcomb_full");
    let max_cost:u32=args.get(3).and_then(|s|s.parse().ok()).unwrap_or(20_000_000);

    eprintln!("Loading base table...");
    let t0=Instant::now();
    let mut pools=load_table(table_path);
    eprintln!("Base loaded in {:.1}s",t0.elapsed().as_secs_f64());

    // расширяем до max_cost пустыми
    pools.resize(max_cost as usize, Vec::new());

    // узлы сетки: cost = k * STEP, разбиения c1 = j*STEP, c2 = (k-j)*STEP
    let k_start = BASE_MAX / STEP;
    let k_end = max_cost / STEP;
    let nodes: Vec<u32> = (k_start..=k_end).map(|k| k * STEP).collect();
    eprintln!("Building {} sparse nodes (grid step {}) up to {}...", nodes.len(), STEP, max_cost);
    let t1 = Instant::now();
    let mut cands: Vec<Gem> = Vec::with_capacity(POOL_CAP * POOL_CAP * 4);

    for (idx, &cost) in nodes.iter().enumerate() {
        cands.clear();
        let k = cost / STEP;
        let j0 = (k / 11).max(1);
        let eoc = k / 2;
        let mut total_pairs = 0u64;
        let mut dg_pass = 0u64;
        let mut peak_pass = 0u64;
        for j in j0..=eoc {
            let c1 = j * STEP;
            let c2 = (k - j) * STEP;
            if c2 < STEP || c1 < STEP { continue; }
            let i1 = (c1 - 1) as usize;
            let i2 = (c2 - 1) as usize;
            if i1 >= pools.len() || i2 >= pools.len() { continue; }
            let p1 = &pools[i1];
            let p2 = &pools[i2];
            if p1.is_empty() || p2.is_empty() { continue; }
            for g1 in p1 {
                for g2 in p2 {
                    total_pairs += 1;
                    let dg = (g1.grade as i32 - g2.grade as i32).unsigned_abs();
                    if dg > 2 { continue; }
                    dg_pass += 1;
                    let g = combine(g1, g2);
                    // peak НЕ фильтруем при построении пула — иначе теряем зависимости.
                    // Фильтр по слотов применяем только при выборе финального рецепта.
                    peak_pass += 1;
                    cands.push(g);
                }
            }
        }
        if idx < 5 || idx % 2000 == 0 {
            eprintln!("  DEBUG cost {}: pairs={} dg_pass={} peak_pass={} cands={}", cost, total_pairs, dg_pass, peak_pass, cands.len());
        }
        if !cands.is_empty() { pareto(&mut cands); }
        pools[(cost - 1) as usize] = cands.clone();
        if idx % 500 == 0 || idx == nodes.len() - 1 {
            eprintln!("  [{}/{}] cost {} pool {} | {:.1}s", idx + 1, nodes.len(), cost, cands.len(), t1.elapsed().as_secs_f64());
        }
    }

    // результаты вокруг целей
    let targets:[u32;5]=[6140150,12280300,12908178,16777216,19362267];
    println!("\n=== Best near targets ===");
    println!("{:>10} {:>9} {:>6} {:>6} {:>12} {:>12} {:>10}","cost","growth","grade","slots","leech","blood","power");
    let mut all:Vec<(f64,u32,Gem)>=Vec::new();
    for &t in &targets{
        let lo=t.saturating_sub(2048);let hi=(t+2048).min(max_cost);
        let mut best:Option<(f64,u32,Gem)>=None;
        // проверяем все узлы сетки в окне + саму цель если есть
        let mut c=(lo/STEP)*STEP;
        while c<=hi{
            let i=(c-1)as usize;
            if i<pools.len(){
                if let Some(g)=pools[i].iter().filter(|g| g.peak <= MAX_SLOTS as u16).max_by(|a,b|a.power().partial_cmp(&b.power()).unwrap()){
                    let gr=g.growth();
                    if best.is_none()||gr>best.unwrap().0{best=Some((gr,c,*g));}
                    all.push((gr,c,*g));
                }
            }
            c+=STEP;
        }
        if let Some((gr,c,g))=best{
            println!("{:>10} {:>9.6} {:>6} {:>6} {:>12.4} {:>12.4} {:>10.4e}  <- near {}",c,gr,g.grade+1,g.peak,g.leech,g.blood,g.power(),t);
        } else {
            println!("  no result near {}",t);
        }
    }
    println!("\nReference 6454089: Growth=0.647338");
    all.sort_by(|a,b|b.0.partial_cmp(&a.0).unwrap());
    println!("\nTop-10:");
    for(gr,c,g)in all.iter().take(10){
        println!("  cost={} growth={:.6} grade={} slots={} power={:.4e}",c,gr,g.grade+1,g.peak,g.power());
    }
    eprintln!("\nTotal: {:.1}s",t0.elapsed().as_secs_f64());
}
