use crate::core::models::{Class, Passenger, Queues};
use std::cmp::Ordering;
mod multilevel;

#[derive(Debug, Clone, Copy, clap::ValueEnum)]
pub enum Policy {
    Fcfs,
    Priority,
    Sjf,
    Hybrid,
}
pub const POLICIES: [Policy; 4] = [Policy::Fcfs, Policy::Priority, Policy::Sjf, Policy::Hybrid];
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
            Self::Fcfs => pop_best(
                queues,
                |_| true,
                |a, b| (a.arrival, &a.id).cmp(&(b.arrival, &b.id)),
            ),
            Self::Sjf => pop_best(
                queues,
                |_| true,
                |a, b| (a.service, a.arrival, &a.id).cmp(&(b.service, b.arrival, &b.id)),
            ),
            Self::Hybrid => multilevel::select(now, preferred, queues),
        }
    }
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
