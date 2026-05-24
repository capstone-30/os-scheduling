# 테스트 — SkyPort

## 회귀 테스트

저장소 루트에서 `cargo test --locked` 또는 `mise run check`를 실행한다. CI에서는 `cargo test --locked --all-targets`로 전체 타깃을 검사한다.

- [시뮬레이션](../../tests/simulation.rs)은 입력 검증, 배정 순서, 비선점, aging, 시간 제한, 기록 모드와 최종 결과 모드의 동등성, JSON 이스케이프를 검사한다.
- [CLI](../../tests/cli.rs)는 [기준 입력 3종](results.md#기준선)의 전체 JSON 출력 해시, 웹 GUI의 데이터 삽입과 CSP, CLI 옵션 및 오류 처리를 검사한다. 출력 해시를 갱신하기 전에 변경된 tick과 정책을 확인한다.

단일화 이전의 성능 측정 기록과 원자료는 [이전 구현 비교](comparative-analysis.md)에 보존한다.
