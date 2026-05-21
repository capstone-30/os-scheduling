use clap::Parser;
use skyport::{
    core::{
        engine::{run, run_final},
        models::CLASSES,
    },
    data_io::{parser::parse, reporter::report, trace},
    schedulers::{POLICIES, Policy},
};
use std::{fs, path::PathBuf};

#[derive(Parser)]
struct Args {
    #[arg(short, long, default_value = concat!(env!("CARGO_MANIFEST_DIR"), "/../inputs/input.txt"))]
    input: PathBuf,
    #[arg(short, long, value_enum, default_value = "hybrid")]
    scheduler: Policy,
    #[arg(long)]
    compare: bool,
    #[arg(long)]
    json: bool,
    #[arg(long)]
    web: Option<PathBuf>,
    #[arg(long)]
    log: bool,
}
fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args = Args::parse();
    let input = parse(&fs::read_to_string(args.input)?)?;
    if args.json || args.web.is_some() {
        let data = trace::build(&input, args.scheduler)?.to_string();
        if args.json {
            println!("{data}")
        } else if let Some(path) = args.web {
            let html = include_str!("../../gui/template.html")
                .replace("__TRACE_JSON__", &data.replace('<', r"\u003c"));
            fs::write(&path, html)?;
            println!("Wrote web GUI: {}", path.display());
        }
    } else if args.compare {
        println!("Scheduler              ATT     FIRST   BUSINESS   ECONOMY");
        for policy in POLICIES {
            let s = run_final(&input, policy)?;
            let [first, business, economy] = CLASSES.map(|c| s.att(Some(c)));
            println!(
                "{:<20} {:>6.2}  {first:>7.2}  {business:>9.2}  {economy:>8.2}",
                policy.name(),
                s.att(None)
            );
        }
    } else {
        let mut events = vec![];
        let s = if args.log {
            run(&input, args.scheduler, |s| {
                events.extend(s.events.iter().cloned())
            })?
        } else {
            run_final(&input, args.scheduler)?
        };
        report(&s);
        if args.log {
            println!("\nEvent log");
            for event in events {
                println!("{event}")
            }
        }
    }
    Ok(())
}
