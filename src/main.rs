use skyport::{
    core::{CLASSES, run, run_final},
    data_io::{parse, report, trace_json},
    schedulers::{POLICIES, Policy},
};
use std::{env, error::Error, ffi::OsString, fs, path::PathBuf};

const USAGE: &str = "\
SkyPort check-in counter scheduler simulator

Usage: skyport [OPTIONS]

Options:
  -i, --input <INPUT>          CSV or whitespace-separated passenger list
  -s, --scheduler <SCHEDULER>  Policy: fcfs, priority, sjf, hybrid [default: hybrid]
      --compare                Compare overall and per-class ATT for every policy
      --json                   Print full replay data for every policy
      --web <PATH>             Write a standalone HTML replay
      --log                    Append arrival, dispatch and completion events to the report
  -h, --help                   Print help
";

struct Args {
    input: PathBuf,
    scheduler: Policy,
    compare: bool,
    json: bool,
    web: Option<PathBuf>,
    log: bool,
}

fn parse_args() -> Result<Option<Args>, String> {
    let mut args = Args {
        input: PathBuf::from(concat!(env!("CARGO_MANIFEST_DIR"), "/inputs/input.txt")),
        scheduler: Policy::Hybrid,
        compare: false,
        json: false,
        web: None,
        log: false,
    };
    let mut it = env::args_os().skip(1);
    while let Some(raw) = it.next() {
        let text = raw.to_string_lossy();
        let (flag, inline) = match text.split_once('=') {
            Some((k, v)) if k.starts_with("--") => (k, Some(v)),
            _ => (text.as_ref(), None),
        };
        let next_os = |it: &mut std::iter::Skip<env::ArgsOs>| -> Result<OsString, String> {
            inline
                .map(OsString::from)
                .or_else(|| it.next())
                .ok_or_else(|| format!("Missing value for {flag}"))
        };
        match flag {
            "-h" | "--help" if inline.is_none() => {
                print!("{USAGE}");
                return Ok(None);
            }
            "-i" | "--input" => args.input = PathBuf::from(next_os(&mut it)?),
            "-s" | "--scheduler" => {
                let value = next_os(&mut it)?
                    .into_string()
                    .map_err(|_| format!("Invalid UTF-8 for {flag}"))?;
                args.scheduler = value.parse()?;
            }
            "--web" => args.web = Some(PathBuf::from(next_os(&mut it)?)),
            "--compare" if inline.is_none() => args.compare = true,
            "--json" if inline.is_none() => args.json = true,
            "--log" if inline.is_none() => args.log = true,
            _ => return Err(format!("Unknown argument: {text}")),
        }
    }
    Ok(Some(args))
}

fn main() -> Result<(), Box<dyn Error>> {
    let Some(args) = parse_args()? else {
        return Ok(());
    };
    let input = parse(&fs::read_to_string(args.input)?)?;
    if args.json || args.web.is_some() {
        let data = trace_json(&input, args.scheduler)?;
        if args.json {
            println!("{data}");
        } else if let Some(path) = args.web {
            let html = include_str!("../gui/template.html")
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
    } else if args.log {
        let mut log = String::new();
        let last = run(&input, args.scheduler, |s| {
            for event in &s.events {
                log.push_str(event);
                log.push('\n');
            }
        })?;
        report(&last);
        print!("\nEvent log\n{log}");
    } else {
        report(&run_final(&input, args.scheduler)?);
    }
    Ok(())
}
