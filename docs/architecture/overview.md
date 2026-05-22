# 기술 구조 — SkyPort

## 구현 방향

- 루트에는 README와 작업 지침을 두고 요구사항과 계획은 [문서 목차](../README.md)에 연결한다. Python 코드와 테스트는 `python/`, Rust 코드와 테스트는 `rust/`에서 관리한다.
- 두 CLI는 `inputs/`를 공유한다. 각 구현에서 `core`는 모델과 엔진을, `schedulers`는 정책을, `data_io`는 입력과 출력 변환을 맡는다. 엔진은 GUI에 의존하지 않는다.
- 정책은 유휴 카운터마다 대기 큐에서 승객 한 명을 제거해 반환한다. 정책을 추가할 때 Python의 `SCHEDULERS`와 Rust의 정책 목록에 같은 키로 등록한다.
- `--json`은 모든 정책의 초기 상태와 tick별 스냅샷, 완료된 승객의 서비스 구간, ATT를 출력한다. `--web`은 같은 데이터를 `gui/template.html`에 삽입한다.
- 검증 도구는 `benchmarks/`, 검증 결과·비교 분석·논문은 `docs/development/`에 둔다.

## 검증 전략

- [교차 검증](../development/testing.md)으로 두 구현의 JSON 기록과 [ATT 기준선](../development/results.md#기준선)을 확인한다.
- 비교 모드는 각 실행에서 상태를 새로 만든다. [기록 모드와의 동등성](../development/comparative-analysis.md#같은-결정을-내리는가)을 확인한 뒤 [CLI와 엔진의 측정 조건](../development/comparative-analysis.md#무엇을-측정했는가)에 따라 실행 비용을 비교한다.
- 기준 입력 외에 승객 수 5단계와 부하 3단계를 교차하고 각 조합에 시드 3개를 쓴다. 합성 입력별로 네 정책의 ATT를 비교한다. 실행 비용은 동일 입력의 반복과 시드 간 변동을 구분하고 중앙값·사분위 범위·중앙값 신뢰구간을 보고한다.

## 해석의 한계

반복 측정은 같은 장비의 영향을 공유하며 두 구현에 공통된 오류는 차등 테스트만으로 검출하기 어렵다. 언어 자체의 효과와 구현 전략의 효과는 분리하지 않는다.

## 시스템 구성

<p align="center">
  <img src="../features/assets/project-overview.svg" alt="SkyPort 프로젝트 소개: 승객을 프로세스에, 스케줄러를 정책에, 체크인 카운터를 CPU에 대응하며 5개 카운터와 50명 승객을 4개 정책으로 처리해 ATT를 비교" width="100%"/>
</p>

[Python](../../python)과 [Rust](../../rust)는 [공통 입력](../../inputs)으로 독립 실행된다. 아래 그림은 Python 구현의 흐름이다.

<p align="center">
  <img src="assets/system-architecture.svg" alt="SkyPort 시스템 아키텍처: 입력 파서, main.py, 스케줄러, 시뮬레이션 엔진, SimSnapshot, CLI 리포트·이벤트 로그·웹 GUI 출력 흐름" width="100%"/>
</p>

시뮬레이션 엔진과 스케줄러를 분리해 **엔진을 바꾸지 않고 정책을 교체·비교**할 수 있다.

두 CLI는 같은 형식으로 실행 기록을 내보낸다. [웹 화면](../../gui/template.html)과 [교차 검증 도구](../../benchmarks/compare_results.py)가 이 기록을 사용한다.
