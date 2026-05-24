use crate::{
    core::{CLASSES, Class, Passenger, Snapshot, run},
    schedulers::{POLICIES, Policy},
};
use std::{collections::HashSet, fmt::Write};

fn normalize(id: &str) -> String {
    let id = id.to_uppercase();
    let digits = id.strip_prefix('P').unwrap_or(&id);
    if !digits.is_empty() && digits.bytes().all(|b| b.is_ascii_digit()) {
        format!("P{:0>2}", digits.trim_start_matches('0'))
    } else {
        id
    }
}

pub fn parse(input: &str) -> Result<Vec<Passenger>, String> {
    let mut passengers = Vec::new();
    for (i, line) in input.lines().enumerate() {
        let line = line.trim();
        if line.is_empty() || line.starts_with('#') {
            continue;
        }
        let error = || format!("Invalid passenger on line {}", i + 1);
        let fields: Vec<_> = if line.contains(',') {
            line.split(',').map(str::trim).collect()
        } else {
            line.split_whitespace().collect()
        };
        if fields[0].eq_ignore_ascii_case("passenger_id") {
            continue;
        }
        let [id, arrival, class, service] = fields[..] else {
            return Err(error());
        };
        let class = match class.to_uppercase().as_str() {
            "1" | "FIRST" => Class::First,
            "2" | "BUSINESS" => Class::Business,
            "3" | "ECONOMY" => Class::Economy,
            _ => return Err(error()),
        };
        let service = service.parse().map_err(|_| error())?;
        if id.is_empty() || service == 0 {
            return Err(error());
        }
        passengers.push(Passenger {
            id: normalize(id),
            arrival: arrival.parse().map_err(|_| error())?,
            class,
            service,
        });
    }
    let mut ids = HashSet::new();
    for p in &passengers {
        if !ids.insert(&p.id) {
            return Err(format!("Duplicate passenger ID: {}", p.id));
        }
    }
    passengers.sort_by(Passenger::arrival_order);
    Ok(passengers)
}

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

fn push_str(out: &mut String, s: &str) {
    out.push('"');
    for ch in s.chars() {
        match ch {
            '"' => out.push_str(r#"\""#),
            '\\' => out.push_str(r"\\"),
            '\x08' => out.push_str(r"\b"),
            '\x0c' => out.push_str(r"\f"),
            '\n' => out.push_str(r"\n"),
            '\r' => out.push_str(r"\r"),
            '\t' => out.push_str(r"\t"),
            c if (c as u32) < 0x20 => {
                let _ = write!(out, "\\u{:04x}", c as u32);
            }
            c => out.push(c),
        }
    }
    out.push('"');
}

fn push_num(out: &mut String, x: f64) {
    // Strip at most one trailing zero so 15.00 -> 15.0 and 14.90 -> 14.9.
    let s = format!("{x:.2}");
    out.push_str(s.strip_suffix('0').unwrap_or(&s));
}

fn write_snapshot(out: &mut String, s: &Snapshot, total: usize) {
    let _ = write!(out, r#"{{"time":{},"counters":["#, s.time);
    for (i, c) in s.counters.iter().enumerate() {
        if i > 0 {
            out.push(',');
        }
        let _ = write!(out, r#"{{"counterId":"C{}","kind":""#, i + 1);
        match c.preferred {
            Some(class) => {
                out.push_str(class.name());
                out.push_str("_ONLY");
            }
            None => out.push_str("FLEX"),
        }
        out.push_str(r#"","passengerId":"#);
        match &c.current {
            Some(a) => {
                push_str(out, &a.passenger.id);
                let _ = write!(
                    out,
                    r#","className":"{}","startTime":{},"remaining":{}}}"#,
                    a.passenger.class.name(),
                    a.start,
                    c.remaining
                );
            }
            None => {
                let _ = write!(
                    out,
                    r#"null,"className":null,"startTime":null,"remaining":{}}}"#,
                    c.remaining
                );
            }
        }
    }
    out.push_str(r#"],"queues":{"#);
    for (i, class) in CLASSES.iter().enumerate() {
        if i > 0 {
            out.push(',');
        }
        let _ = write!(out, r#""{}":["#, class.name());
        for (j, p) in s.queues[*class as usize].iter().enumerate() {
            if j > 0 {
                out.push(',');
            }
            push_str(out, &p.id);
        }
        out.push(']');
    }
    out.push_str(r#"},"events":["#);
    for (i, event) in s.events.iter().enumerate() {
        if i > 0 {
            out.push(',');
        }
        push_str(out, event);
    }
    let _ = write!(
        out,
        r#"],"metrics":{{"totalCount":{total},"completedCount":{},"overallAtt":"#,
        s.completed.len()
    );
    push_num(out, s.att(None));
    out.push_str(r#","classAtt":{"#);
    for (i, class) in CLASSES.iter().enumerate() {
        if i > 0 {
            out.push(',');
        }
        let _ = write!(out, r#""{}":"#, class.name());
        push_num(out, s.att(Some(*class)));
    }
    out.push_str("}}}");
}

pub fn trace_json(input: &[Passenger], selected: Policy) -> Result<String, String> {
    let mut out = format!(r#"{{"schedulerKey":"{}","runs":{{"#, selected.key());
    for (i, policy) in POLICIES.iter().enumerate() {
        if i > 0 {
            out.push(',');
        }
        let _ = write!(
            out,
            r#""{0}":{{"key":"{0}","name":"{1}","snapshots":["#,
            policy.key(),
            policy.name()
        );
        let mut first = true;
        let last = run(input, *policy, |s| {
            if !first {
                out.push(',');
            }
            first = false;
            write_snapshot(&mut out, s, input.len());
        })?;
        out.push_str(r#"],"bars":["#);
        for (j, a) in last.completed.iter().enumerate() {
            if j > 0 {
                out.push(',');
            }
            out.push_str(r#"{"passengerId":"#);
            push_str(&mut out, &a.passenger.id);
            let _ = write!(
                out,
                r#","className":"{}","counterId":"C{}","startTime":{},"completionTime":{}}}"#,
                a.passenger.class.name(),
                a.counter,
                a.start,
                a.end()
            );
        }
        out.push_str(r#"],"att":"#);
        push_num(&mut out, last.att(None));
        out.push('}');
    }
    out.push_str("}}");
    Ok(out)
}
