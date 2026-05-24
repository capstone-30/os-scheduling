use crate::schedulers::Policy;
use std::collections::VecDeque;

pub const SAFETY_LIMIT: u64 = 1000;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Ord, PartialOrd)]
pub enum Class {
    First,
    Business,
    Economy,
}

pub const CLASSES: [Class; 3] = [Class::First, Class::Business, Class::Economy];

impl Class {
    pub fn name(self) -> &'static str {
        match self {
            Self::First => "FIRST",
            Self::Business => "BUSINESS",
            Self::Economy => "ECONOMY",
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Passenger {
    pub id: String,
    pub arrival: u64,
    pub class: Class,
    pub service: u64,
}

impl Passenger {
    pub(crate) fn arrival_order(&self, other: &Self) -> std::cmp::Ordering {
        (self.arrival, &self.id).cmp(&(other.arrival, &other.id))
    }
}

pub type Queues = [VecDeque<Passenger>; 3];

#[derive(Debug, PartialEq, Eq)]
pub struct Assignment {
    pub passenger: Passenger,
    pub counter: usize,
    pub start: u64,
}

impl Assignment {
    pub fn end(&self) -> u64 {
        self.start + self.passenger.service
    }
    pub fn tat(&self) -> u64 {
        self.end() - self.passenger.arrival
    }
}

pub struct Counter {
    pub preferred: Option<Class>,
    pub current: Option<Assignment>,
    pub remaining: u64,
}

pub struct Snapshot {
    pub time: u64,
    pub counters: [Counter; 5],
    pub queues: Queues,
    pub completed: Vec<Assignment>,
    pub events: Vec<String>,
}

impl Snapshot {
    pub fn att(&self, class: Option<Class>) -> f64 {
        let mut sum = 0;
        let mut count = 0;
        for a in &self.completed {
            if class.is_none() || class == Some(a.passenger.class) {
                sum += a.tat();
                count += 1;
            }
        }
        sum as f64 / count.max(1) as f64
    }
}

// Observe an initial snapshot and each completed tick without retaining the full trace.
pub fn run(
    input: &[Passenger],
    policy: Policy,
    mut observe: impl FnMut(&Snapshot),
) -> Result<Snapshot, String> {
    simulate(input, policy, Some(&mut observe))
}

pub fn run_final(input: &[Passenger], policy: Policy) -> Result<Snapshot, String> {
    simulate(input, policy, None)
}

fn simulate(
    input: &[Passenger],
    policy: Policy,
    mut observe: Option<&mut dyn FnMut(&Snapshot)>,
) -> Result<Snapshot, String> {
    let mut pending = input.to_vec();
    pending.sort_by(Passenger::arrival_order);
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
        events: vec![],
    };
    let mut time = 0;
    loop {
        if let Some(f) = &mut observe {
            f(&snapshot);
        }
        if snapshot.completed.len() == input.len() {
            return Ok(snapshot);
        }
        if time > SAFETY_LIMIT {
            return Err(format!("Simulation exceeded safety limit {SAFETY_LIMIT}"));
        }
        snapshot.time = time;
        let events = &mut snapshot.events;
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
            snapshot.queues[p.class as usize].push_back(p);
        }
        for c in &mut snapshot.counters {
            if c.remaining == 0
                && let Some(a) = c.current.take()
            {
                assert_eq!(time, a.end());
                if observe.is_some() {
                    events.push(format!(
                        "t={time:02} COMPLETE {} @ C{} (TAT={})",
                        a.passenger.id,
                        a.counter,
                        a.tat()
                    ));
                }
                snapshot.completed.push(a);
            }
        }
        for (i, c) in snapshot.counters.iter_mut().enumerate() {
            if c.current.is_some() {
                continue;
            }
            if let Some(p) = policy.select(time, c.preferred, &mut snapshot.queues) {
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
        for c in &mut snapshot.counters {
            if c.current.is_some() {
                assert!(c.remaining > 0);
                c.remaining -= 1;
            }
        }
        time += 1;
    }
}
