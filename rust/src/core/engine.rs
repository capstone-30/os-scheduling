use super::{models::*, snapshot::Snapshot};
use crate::schedulers::Policy;

pub const SAFETY_LIMIT: u64 = 1000;

// Observe an initial snapshot and each completed tick without retaining the full trace.
pub fn run(
    input: &[Passenger],
    policy: Policy,
    observe: impl FnMut(&Snapshot),
) -> Result<Snapshot, String> {
    simulate(input, policy, Some(observe))
}

pub fn run_final(input: &[Passenger], policy: Policy) -> Result<Snapshot, String> {
    simulate(input, policy, None::<fn(&Snapshot)>)
}

fn simulate(
    input: &[Passenger],
    policy: Policy,
    mut observe: Option<impl FnMut(&Snapshot)>,
) -> Result<Snapshot, String> {
    let mut pending = input.to_vec();
    pending.sort_by(|a, b| (a.arrival, &a.id).cmp(&(b.arrival, &b.id)));
    let mut pending = pending.into_iter().peekable();
    let counters = std::array::from_fn(|i| Counter {
        preferred: CLASSES.get(i).copied(),
        current: None,
        remaining: 0,
    });
    let mut snapshot = Snapshot {
        time: 0,
        counters,
        queues: Queues::default(),
        completed: vec![],
        total: input.len(),
        events: vec![],
    };
    if let Some(f) = &mut observe {
        f(&snapshot);
    }
    for time in 0..=SAFETY_LIMIT {
        if snapshot.completed.len() == input.len() {
            return Ok(snapshot);
        }
        snapshot.time = time;
        let Snapshot {
            counters,
            queues,
            completed,
            events,
            ..
        } = &mut snapshot;
        events.clear();
        while let Some(p) = pending.next_if(|p| p.arrival == time) {
            if observe.is_some() {
                events.push(format!(
                    "t={time:02} ARRIVAL  {} ({}, st={})",
                    p.id,
                    p.class.name(),
                    p.service
                ));
            }
            queues[p.class as usize].push_back(p);
        }
        for c in counters.iter_mut() {
            if c.remaining == 0 {
                if let Some(a) = c.current.take() {
                    assert_eq!(time, a.end());
                    if observe.is_some() {
                        events.push(format!(
                            "t={time:02} COMPLETE {} @ C{} (TAT={})",
                            a.passenger.id,
                            a.counter,
                            a.tat()
                        ));
                    }
                    completed.push(a);
                }
            }
        }
        for (i, c) in counters.iter_mut().enumerate() {
            if c.current.is_some() {
                continue;
            }
            if let Some(p) = policy.select(time, c.preferred, queues) {
                let counter = i + 1;
                if observe.is_some() {
                    events.push(format!("t={time:02} DISPATCH {} -> C{counter}", p.id));
                }
                assert!(p.arrival <= time);
                c.remaining = p.service;
                c.current = Some(Assignment {
                    passenger: p,
                    counter,
                    start: time,
                });
            }
        }
        for c in counters.iter_mut() {
            if c.current.is_some() {
                assert!(c.remaining > 0);
                c.remaining -= 1
            }
        }
        if let Some(f) = &mut observe {
            f(&snapshot);
        }
    }
    if snapshot.completed.len() == input.len() {
        Ok(snapshot)
    } else {
        Err(format!("Simulation exceeded safety limit {SAFETY_LIMIT}"))
    }
}
