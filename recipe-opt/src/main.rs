// Query полной table_leech (до 8388608) для лучших рецептов с peak <= 36.
// Запуск: cargo run --release -- query-leech <table_path>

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
struct Gem { grade: u16, cost: u32, leech: f32, blood: f32, peak: u16 }
impl Gem {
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

fn main(){
    let args:Vec<String>=std::env::args().collect();
    let path=args.get(2).map(|s|s.as_str()).unwrap_or("../gemforce-tables/table_leech_full");

    eprintln!("Loading leech table...");
    let t0=Instant::now();
    let f=File::open(path).unwrap();
    let reader=BufReader::with_capacity(1<<20, f);
    let mut lines=reader.lines();

    let pz:u32=lines.next().unwrap().unwrap().trim().parse().unwrap();
    assert_eq!(pz,1);
    for _ in 0..pz{lines.next();}
    lines.next();lines.next();

    // Не храним все пулы — только лучший с peak<=36 на каждом cost.
    // Но нужны родители для combine → храним плоский массив всех камней.
    // 8.4M cost × ~78 камней = ~650M камней × 20 байт = ~13GB. Много.
    // Альтернатива: хранить только камни с peak<=36 + их родителей.
    // Проще: стримить и считать peak рекурсивно по дереву родителей.
    // Но GFON хранит только индексы родителей, не дерево.
    // Нужно хранить ВСЕ камни для восстановления.
    // Оптимизация: хранить только grade/leech/blood/peak (16 байт), без cost.
    // 650M × 16 = 10GB. Всё равно много.
    // Реально: пул ~78 камней/cost, но большинство имеют peak>36.
    // Храним только те что нужны для будущих combine с peak<=36.
    // Это сложно. Проще: загрузить всё в RAM если хватает.
    // У нас 12GB GPU + системная RAM. Проверим.

    // Стратегия: загружаем пулы, но сразу фильтруем по peak<=36 при записи.
    // Для combine нужны родители — они могут иметь peak>36.
    // Поэтому храним ВСЕ камни, но при поиске результата фильтруем.
    // Оценка памяти: 8.4M × avg_pool_size. Из mgcappr avg~74.
    // 8.4M × 74 × 20 bytes = 12.4GB. Может не хватить.
    // Попробуем с компактным представлением.

    let mut pools: Vec<Vec<Gem>> = Vec::with_capacity(8388608);
    pools.push(vec![Gem{grade:0,cost:1,leech:1.0,blood:1.0,peak:1}]);

    let mut count=1u32;
    let mut best_results: Vec<(f64,u32,Gem)> = Vec::new();

    while count <= 8388608 {
        let pl=match lines.next(){Some(Ok(l))=>l,_=>break};
        let plen:usize=pl.trim().parse().unwrap_or(0);
        if plen==0{break;}
        let mut gems=Vec::with_capacity(plen);
        for _ in 0..plen{
            let rec=lines.next().unwrap().unwrap();
            let p:Vec<&str>=rec.trim().split(' ').collect();
            let vf=dec64(p[0]);let of=dec64(p[1])as usize;let om=dec64(p[2])as usize;
            let vm=count-1-vf;
            gems.push(combine(&pools[vf as usize][of],&pools[vm as usize][om]));
        }
        lines.next();lines.next();

        // Ищем лучший с peak<=36 в этом пуле
        if let Some(g)=gems.iter().filter(|g| g.peak<=MAX_SLOTS as u16).max_by(|a,b|a.power().partial_cmp(&b.power()).unwrap()){
            best_results.push((g.growth(),count,*g));
        }

        pools.push(gems);
        count+=1;
        if count%500000==0{
            eprintln!("  loaded {} costs, {} results with peak<=36, {:.1}s",count,best_results.len(),t0.elapsed().as_secs_f64());
        }
    }

    eprintln!("Loaded {} costs in {:.1}s",pools.len(),t0.elapsed().as_secs_f64());
    eprintln!("Found {} costs with peak<=36 recipes",best_results.len());

    best_results.sort_by(|a,b|b.0.partial_cmp(&a.0).unwrap());
    println!("\n=== Top-30 recipes with peak <= {} ===",MAX_SLOTS);
    println!("{:>10} {:>9} {:>6} {:>6} {:>12} {:>12} {:>10}","cost","growth","grade","slots","leech","blood","power");
    for(gr,c,g)in best_results.iter().take(30){
        println!("{:>10} {:>9.6} {:>6} {:>6} {:>12.4} {:>12.4} {:>10.4e}",c,gr,g.grade+1,g.peak,g.leech,g.blood,g.power());
    }
    println!("\nReference mc6454089: Growth=0.647338");
    println!("Reference mc8388608: Growth=0.647218");
}
