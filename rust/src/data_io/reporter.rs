use crate::core::models::{CLASSES, Snapshot};

pub fn report(s: &Snapshot) {
    println!(
        "passenger_id,arrival_time,class,service_time,service_start_time,completion_time,turnaround_time,counter_id"
    );
    let mut rows: Vec<_> = s.completed.iter().collect();
    rows.sort_by_key(|a| &a.passenger.id);
    for a in rows {
        let p = &a.passenger;
        println!(
            "{},{},{},{},{},{},{},C{}",
            p.id,
            p.arrival,
            p.class.name(),
            p.service,
            a.start,
            a.end(),
            a.tat(),
            a.counter
        );
    }
    println!("\nClass      Count   Avg TAT");
    for class in CLASSES {
        let count = s
            .completed
            .iter()
            .filter(|a| a.passenger.class == class)
            .count();
        println!(
            "{:<10} {count:>5}   {:>7.2}",
            class.name(),
            s.att(Some(class))
        );
    }
    println!(
        "{:<10} {:>5}   ATT = {:.2}",
        "TOTAL",
        s.completed.len(),
        s.att(None)
    );
}
