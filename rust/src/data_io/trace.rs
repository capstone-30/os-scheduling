use crate::{
    core::{engine::run, models::*},
    schedulers::{POLICIES, Policy},
};
use serde_json::{Value, json};

fn rounded(x: f64) -> f64 {
    format!("{x:.2}").parse().unwrap()
}

fn snapshot(s: &Snapshot) -> Value {
    let counters:Vec<_>=s.counters.iter().enumerate().map(|(i,c)|{
        let a=c.current.as_ref();
        json!({
            "counterId":format!("C{}",i+1),
            "kind":c.preferred.map(|k|format!("{}_ONLY",k.name())).unwrap_or_else(||"FLEX".into()),
            "passengerId":a.map(|a|&a.passenger.id),
            "className":a.map(|a|a.passenger.class.name()),
            "startTime":a.map(|a|a.start),
            "remaining":c.remaining
        })
    }).collect();
    let mut queues = json!({});
    let mut att = json!({});
    for class in CLASSES {
        queues[class.name()] = json!(
            s.queues[class as usize]
                .iter()
                .map(|p| &p.id)
                .collect::<Vec<_>>()
        );
        att[class.name()] = json!(rounded(s.att(Some(class))));
    }
    json!({"time":s.time,"counters":counters,"queues":queues,"events":s.events,
        "metrics":{"totalCount":s.total,"completedCount":s.completed.len(),"overallAtt":rounded(s.att(None)),"classAtt":att}})
}

pub fn build(input: &[Passenger], selected: Policy) -> Result<Value, String> {
    let mut runs = json!({});
    for policy in POLICIES {
        let mut snapshots = vec![];
        let last = run(input, policy, |s| snapshots.push(snapshot(s)))?;
        let bars:Vec<_>=last.completed.iter().map(|a|json!({
            "passengerId":a.passenger.id,"className":a.passenger.class.name(),
            "counterId":format!("C{}",a.counter),"startTime":a.start,"completionTime":a.end()
        })).collect();
        runs[policy.key()] = json!({"key":policy.key(),"name":policy.name(),"snapshots":snapshots,"bars":bars,"att":rounded(last.att(None))});
    }
    Ok(json!({"schedulerKey":selected.key(),"runs":runs}))
}
