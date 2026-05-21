use std::collections::VecDeque;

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
#[derive(Clone, Debug)]
pub struct Passenger {
    pub id: String,
    pub arrival: u64,
    pub class: Class,
    pub service: u64,
}
pub type Queues = [VecDeque<Passenger>; 3];
#[derive(Clone)]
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
#[derive(Clone)]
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
    pub total: usize,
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
