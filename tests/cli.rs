use std::{env, fs, process::Command};

fn fnv1a(bytes: &[u8]) -> u64 {
    bytes.iter().fold(0xcbf29ce484222325, |h, &b| {
        (h ^ u64::from(b)).wrapping_mul(0x100000001b3)
    })
}

#[test]
fn reference_replays_match_verified_traces() {
    // Full traces byte-for-byte verified against the previous CLI (SHA-256 matched).
    for (file, expected) in [
        ("inputs/input_light.txt", 0x977c_3e11_5cfb_96fa),
        ("inputs/input.txt", 0x96ae_8857_be3f_c454),
        ("inputs/input_heavy.txt", 0x402c_c2bd_780d_ee71),
    ] {
        let output = Command::new(env!("CARGO_BIN_EXE_skyport"))
            .args(["--input", file, "--json"])
            .output()
            .unwrap();
        assert!(output.status.success());
        assert_eq!(fnv1a(&output.stdout), expected, "{file}");
    }
}

#[test]
fn web_embeds_selected_replay_and_keeps_ids_in_data() {
    let dir = env::temp_dir().join(format!("skyport-cli-test-{}", std::process::id()));
    fs::create_dir_all(&dir).unwrap();
    let input = dir.join("input.txt");
    let page = dir.join("out.html");
    fs::write(&input, "</script>,0,1,1\n").unwrap();
    let status = Command::new(env!("CARGO_BIN_EXE_skyport"))
        .arg("-i")
        .arg(&input)
        .args(["-s", "sjf", "--web"])
        .arg(&page)
        .status()
        .unwrap();
    let html = fs::read_to_string(&page).unwrap_or_default();
    let _ = fs::remove_dir_all(&dir);
    assert!(status.success());
    assert!(!html.contains("__TRACE_JSON__"));
    assert!(html.contains(r#""schedulerKey":"sjf""#));
    assert!(html.contains("default-src 'none'"));
    assert_eq!(html.to_lowercase().matches("</script>").count(), 1);
    assert!(html.contains(r"\u003c/SCRIPT>"));
}

#[test]
fn cli_flags_and_errors() {
    let bin = env!("CARGO_BIN_EXE_skyport");
    let help = Command::new(bin).arg("--help").output().unwrap();
    assert!(help.status.success());
    assert!(String::from_utf8_lossy(&help.stdout).contains("--scheduler"));

    let compare = Command::new(bin)
        .args(["--input=inputs/input.txt", "--compare"])
        .output()
        .unwrap();
    assert!(compare.status.success());
    let stdout = String::from_utf8_lossy(&compare.stdout);
    assert!(stdout.contains("HybridMLQ") && stdout.contains("15.88"));

    let log = Command::new(bin)
        .args([
            "--input",
            "inputs/input_light.txt",
            "--scheduler=sjf",
            "--log",
        ])
        .output()
        .unwrap();
    assert!(log.status.success());
    assert!(String::from_utf8_lossy(&log.stdout).contains("Event log"));

    for bad in [
        &["--unknown"][..],
        &["--scheduler", "invalid"][..],
        &["--input"][..],
        &["--compare=true"][..],
    ] {
        let out = Command::new(bin).args(bad).output().unwrap();
        assert!(!out.status.success(), "{bad:?}");
    }
}
