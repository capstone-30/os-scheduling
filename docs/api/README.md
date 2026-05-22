# 실행 옵션과 입력 파일 — SkyPort

저장소 루트에서 [Python 또는 Rust](../../README.md#시작하기)를 사용합니다. JSON 스냅샷과 웹 화면의 관계는 [구현 방향](../architecture/overview.md#구현-방향)을 참고합니다.

## 실행 옵션

```bash
python3 python/main.py --input inputs/input.txt --compare
python3 python/main.py --input inputs/input.txt --web out.html
cargo run --locked --release --manifest-path rust/Cargo.toml -- --compare
cargo run --locked --release --manifest-path rust/Cargo.toml -- --web rust.html
```

두 CLI의 옵션은 같다. `--json`은 네 정책의 전체 실행 기록을 출력한다. `--compare`로 스케줄러별 ATT를 비교한다. `--web`으로 만든 `out.html`은 브라우저에서 연다. 생성된 페이지는 외부 리소스와 네트워크 연결을 차단하고 내장 데이터만 사용한다.
`--log`를 추가하면 도착·배정·완료 기록을 출력한다.

| `--scheduler` 값 | 방식 |
| --- | --- |
| `fcfs` | 도착 순서 |
| `priority` | 등급 우선순위 |
| `sjf` | 서비스 시간이 짧은 순 |
| `hybrid` | 등급별 큐·전용 카운터·work stealing·aging 조합 |

## 입력 파일

기본 입력은 [input.txt](../../inputs/input.txt)다. [input_light.txt](../../inputs/input_light.txt)와 [input_heavy.txt](../../inputs/input_heavy.txt)는 도착 시각만 바꿔 부하를 조절한 입력이다. 열 순서와 허용값은 [입력 규약](../features/requirements.md#요구사항)을 따른다.

`1`, `p01`, `P001`은 모두 `P01`이므로 한 파일에 함께 쓸 수 없다. 전각 숫자 `１`은 문자 ID로 유지한다. 등급명은 대소문자를 구분하지 않으며 숫자 등급에 선행 0을 붙일 수 없다.
