use crate::core::models::{Class, Passenger};

fn normalize(id: &str) -> String {
    let id = id.trim().to_uppercase();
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
        let record;
        let fields: Vec<_> = if line.contains(',') {
            record = csv::ReaderBuilder::new()
                .has_headers(false)
                .from_reader(line.as_bytes())
                .records()
                .next()
                .ok_or_else(error)?
                .map_err(|_| error())?;
            record.iter().map(str::trim).collect()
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
        if service == 0 {
            return Err(error());
        }
        passengers.push(Passenger {
            id: normalize(id),
            arrival: arrival.parse().map_err(|_| error())?,
            class,
            service,
        });
    }
    passengers.sort_by(|a, b| (a.arrival, &a.id).cmp(&(b.arrival, &b.id)));
    Ok(passengers)
}
