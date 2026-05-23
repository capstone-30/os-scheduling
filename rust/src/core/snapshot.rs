use super::models::{Assignment, Class, Counter, Queues};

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
