use skyport::{
    core::{engine::run_final, models::CLASSES},
    data_io::parser::parse,
    schedulers::POLICIES,
};
use std::{
    env, fs,
    io::{self, BufRead},
    time::Instant,
};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let input = parse(&fs::read_to_string(
        env::args_os().nth(1).ok_or("missing input")?,
    )?)?;
    for line in io::stdin().lock().lines() {
        let line = line?;
        let key = line.trim_end_matches('!');
        let policy = POLICIES
            .into_iter()
            .find(|p| p.key() == key)
            .ok_or("unknown policy")?;
        let start = Instant::now();
        let state = run_final(&input, policy)?;
        let overall = state.att(None);
        let classes = CLASSES.map(|c| state.att(Some(c)));
        let ns = start.elapsed().as_nanos();
        let mut result = serde_json::json!([ns, state.time, overall, classes]);
        if line.ends_with('!') {
            let assignments: Vec<_> = state
                .completed
                .iter()
                .map(|a| (&a.passenger.id, a.counter, a.start, a.end()))
                .collect();
            result
                .as_array_mut()
                .unwrap()
                .push(serde_json::json!(assignments));
        }
        println!("{result}");
    }
    Ok(())
}
