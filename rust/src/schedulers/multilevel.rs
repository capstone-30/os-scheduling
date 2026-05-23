use super::{pop_best, Class, Passenger, Queues};
const AGING_THRESHOLD: u64 = 10;

pub fn select(now: u64, preferred: Option<Class>, queues: &mut Queues) -> Option<Passenger> {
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
