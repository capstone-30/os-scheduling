# 기술 구조 — SkyPort

## 구현 방향

- 루트에는 README와 작업 지침을 두고 요구사항과 계획은 [문서 목차](../README.md)에 연결한다. 루트 [Cargo 패키지](../../Cargo.toml)의 코드는 [src](../../src), 통합 테스트는 [tests](../../tests)에 둔다.
- `core`는 모델과 엔진을, `schedulers`는 정책을, `data_io`는 입력과 출력 변환을 맡는다. 엔진은 GUI에 의존하지 않는다.
- 정책은 유휴 카운터마다 대기 큐에서 승객 한 명을 제거해 반환한다. 정책을 추가할 때 [Policy와 POLICIES](../../src/schedulers.rs)에 등록한다.
- `--json`은 모든 정책의 초기 상태와 tick별 스냅샷, 완료된 승객의 서비스 구간, ATT를 출력한다. `--web`은 같은 데이터를 `gui/template.html`에 삽입한다.
- 검증 결과·이전 비교 분석·논문 자료는 `docs/development/`에 보존한다.

## 검증 전략

- [회귀 테스트](../development/testing.md)로 JSON 기록과 [ATT 기준선](../development/results.md#기준선)을 확인한다.
- [엔진](../../src/core.rs)의 `run`과 `run_final`은 같은 tick 처리 코드를 사용한다. 비교 모드는 이벤트와 중간 스냅샷 생성을 생략한다.

## 해석의 한계

두 실행 모드에서 공유하는 로직은 모드 간 대조만으로 오류를 찾기 어려워 정책별 테스트와 기존 기록도 함께 확인한다.

## 시스템 구성

[Rust CLI](../../src/main.rs)는 [승객 명단](../../inputs)을 파싱한 뒤 선택한 정책으로 시뮬레이션을 실행한다.

```mermaid
flowchart LR
    I[승객 명단] --> P[입력 파서]
    P --> E[시뮬레이션 엔진]
    S[스케줄링 정책] -->|승객 선택| E
    E -->|최종 상태| R[승객별 리포트 · ATT 비교]
    E -->|tick별 기록| T[스냅샷과 이벤트]
    T --> L[이벤트 로그]
    T --> J[JSON 기록]
    J --> W[정적 웹 GUI]
```

[웹 화면](../../gui/template.html)은 [JSON 기록](../../src/data_io.rs)을 읽어 각 tick의 상태를 재생한다.
