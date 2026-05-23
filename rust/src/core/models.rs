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
