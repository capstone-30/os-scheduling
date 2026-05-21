use skyport::{
    core::{engine::run, models::Class},
    data_io::parser::parse,
    schedulers::{POLICIES, Policy},
};

#[test]
fn parses_and_orders_mixed_input() {
    let rows =
        parse("# note\npassenger_id,arrival_time,class,service_time\n7,5,first,15\nP002 0 3 1\n")
            .unwrap();
    assert_eq!(rows[0].id, "P02");
    assert_eq!(rows[1].id, "P07");
    assert_eq!(rows[1].class, Class::First);
    let ids = parse("１ 0 1 1\np0001 +0 2 1\n000 0 3 1").unwrap();
    assert_eq!(
        ids.iter().map(|p| p.id.as_str()).collect::<Vec<_>>(),
        ["P00", "P01", "１"]
    );
    for invalid in [
        "1 0 4 2",
        "1 0 3 0",
        "1 -1 2 1",
        "1 2 3",
        "1 0 01 1",
        "1 ０ 1 1",
        "1 0 1 1_0",
        "1 18446744073709551616 1 1",
        ",0,1,1",
        "1 0 1 1\np001 1 2 1",
    ] {
        assert!(parse(invalid).is_err());
    }
}

#[test]
fn reference_results_are_non_preemptive() {
    let input = parse(include_str!("../../inputs/input.txt")).unwrap();
    for (policy, expected) in POLICIES.into_iter().zip([19.52, 22.5, 14.9, 15.88]) {
        let mut remaining = [0; 5];
        let last = run(&input, policy, |s| {
            for (i, c) in s.counters.iter().enumerate() {
                if let Some(a) = &c.current {
                    assert!(a.passenger.arrival <= a.start);
                    assert_eq!(a.end(), s.time + c.remaining + 1);
                    if remaining[i] > 0 {
                        assert_eq!(remaining[i], c.remaining + 1)
                    }
                }
                remaining[i] = c.remaining;
            }
        })
        .unwrap();
        assert_eq!(last.completed.len(), 50);
        assert_eq!(last.att(None), expected);
    }
}

#[test]
fn tie_and_same_tick_reuse() {
    let input = parse("2 0 1 1\n1 0 1 1\n3 1 2 1").unwrap();
    let s = run(&input, Policy::Fcfs, |_| {}).unwrap();
    assert_eq!(s.completed[0].passenger.id, "P01");
    assert_eq!((s.completed[2].counter, s.completed[2].start), (1, 1));
}

#[test]
fn aging_uses_response_ratio_before_service_time() {
    let mut q = skyport::core::models::Queues::default();
    let mut rows = parse("1 0 3 9\n2 10 3 6\n3 19 3 1").unwrap();
    q[2].extend(rows.drain(..));
    assert_eq!(
        Policy::Hybrid
            .select(20, Some(Class::Economy), &mut q)
            .unwrap()
            .id,
        "P01"
    );
}

#[test]
fn limit_includes_completion_at_1000() {
    for (end, ok) in [(1000, true), (1001, false)] {
        let input = parse(&format!("1 0 1 {end}")).unwrap();
        assert_eq!(run(&input, Policy::Sjf, |_| {}).is_ok(), ok);
    }
}

#[test]
fn final_mode_matches_replay() {
    use skyport::core::{engine::run_final, models::Snapshot};
    let input = parse(include_str!("../../inputs/input_heavy.txt")).unwrap();
    let assignments = |s: &Snapshot| {
        s.completed
            .iter()
            .map(|a| (a.passenger.id.clone(), a.counter, a.start, a.end()))
            .collect::<Vec<_>>()
    };
    for policy in POLICIES {
        let replay = run(&input, policy, |_| {}).unwrap();
        let last = run_final(&input, policy).unwrap();
        assert_eq!(assignments(&last), assignments(&replay));
        assert_eq!(last.time, replay.time);
        assert!(last.events.is_empty());
        assert_eq!(last.att(None), replay.att(None));
    }
    assert_eq!(run_final(&[], Policy::Fcfs).unwrap().att(None), 0.0);
    assert!(run_final(&parse("1 1000 1 1").unwrap(), Policy::Fcfs).is_err());
}
