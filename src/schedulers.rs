use crate::core::{Class, Passenger, Queues};
use std::{cmp::Ordering, str::FromStr};

const AGING_THRESHOLD: u64 = 10;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Policy {
    Fcfs,
    Priority,
    Sjf,
    Hybrid,
}

pub const POLICIES: [Policy; 4] = [Policy::Fcfs, Policy::Priority, Policy::Sjf, Policy::Hybrid];

impl FromStr for Policy {
    type Err = String;
    fn from_str(s: &str) -> Result<Self, Self::Err> {
        match s {
            "fcfs" => Ok(Self::Fcfs),
            "priority" => Ok(Self::Priority),
            "sjf" => Ok(Self::Sjf),
            "hybrid" => Ok(Self::Hybrid),
            _ => Err(format!(
                "Invalid scheduler '{s}' (expected fcfs, priority, sjf, or hybrid)"
            )),
        }
    }
}

impl Policy {
    pub fn key(self) -> &'static str {
        match self {
            Self::Fcfs => "fcfs",
            Self::Priority => "priority",
            Self::Sjf => "sjf",
            Self::Hybrid => "hybrid",
        }
    }
    pub fn name(self) -> &'static str {
        match self {
            Self::Fcfs => "FCFS",
            Self::Priority => "Fixed-Priority",
            Self::Sjf => "Non-preemptive SJF",
            Self::Hybrid => "HybridMLQ",
        }
    }
    pub fn select(
        self,
        now: u64,
        preferred: Option<Class>,
        queues: &mut Queues,
    ) -> Option<Passenger> {
        match self {
            Self::Priority => queues.iter_mut().find_map(|q| q.pop_front()),
            Self::Fcfs => pop_best(queues, |_| true, Passenger::arrival_order),
            Self::Sjf => pop_best(
                queues,
                |_| true,
                |a, b| (a.service, a.arrival, &a.id).cmp(&(b.service, b.arrival, &b.id)),
            ),
            Self::Hybrid => select_hybrid(now, preferred, queues),
        }
    }
}

fn select_hybrid(now: u64, preferred: Option<Class>, queues: &mut Queues) -> Option<Passenger> {
    let own = preferred.filter(|c| !queues[*c as usize].is_empty());
    if own == Some(Class::Economy) {
        // Compare response ratios by cross multiplication, highest first.
        let aged = pop_best(
            queues,
            |p| p.class == Class::Economy && now - p.arrival >= AGING_THRESHOLD,
            |a, b| {
                let left = (now - a.arrival) as u128 * b.service as u128;
                let right = (now - b.arrival) as u128 * a.service as u128;
                right
                    .cmp(&left)
                    .then_with(|| (a.service, &a.id).cmp(&(b.service, &b.id)))
            },
        );
        if aged.is_some() {
            return aged;
        }
    }
    pop_best(
        queues,
        |p| own.is_none() || own == Some(p.class),
        |a, b| (a.service, a.class, a.arrival, &a.id).cmp(&(b.service, b.class, b.arrival, &b.id)),
    )
}

fn pop_best(
    queues: &mut Queues,
    eligible: impl Fn(&Passenger) -> bool,
    compare: impl Fn(&Passenger, &Passenger) -> Ordering,
) -> Option<Passenger> {
    let (index, p) = queues
        .iter()
        .flat_map(|q| q.iter().enumerate())
        .filter(|(_, p)| eligible(p))
        .min_by(|(_, a), (_, b)| compare(a, b))?;
    let queue = p.class as usize;
    queues[queue].remove(index)
}
