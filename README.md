# SkyPort

## 소개

SkyPort는 공항 체크인 카운터를 CPU로, 승객을 프로세스로 모델링하는 비선점형 스케줄링 시뮬레이터입니다. 기본 예제에서는 승객 50명을 카운터 5대에 배정합니다.

[시작하기](#시작하기) · [사용 방법](#사용-방법) · [테스트](#테스트) · [관련 문서](#관련-문서)

### 핵심 기능

- 같은 승객 명단에 FCFS, 고정 우선순위, SJF, HybridMLQ를 적용해 평균 반환 시간(ATT)을 비교합니다.
- CLI에서 승객별 처리 결과와 등급별 ATT를 확인하고 도착·배정·완료 이벤트를 추적합니다.
- 웹 GUI에서 타임라인을 재생하며 대기열과 카운터 배정이 어떻게 바뀌는지 살펴봅니다.

[상세 요구사항](docs/features/requirements.md)

### 주요 화면

[SkyPort 웹 GUI 열기](https://capstone-30.github.io/os-scheduling/)

![SkyPort 웹 GUI: 카운터·대기열·간트 차트·ATT 비교](docs/features/assets/skyport-web-preview.png)

## 기술 스택

Rust stable과 Cargo만 사용합니다(외부 크레이트 없음). 웹 GUI는 실행 기록을 담은 정적 HTML 파일 하나로 생성합니다.

### 아키텍처

시뮬레이션 엔진을 유지하면서 스케줄러만 교체할 수 있습니다. [기술 구조](docs/architecture/overview.md)

## 시작하기

Rust stable과 Cargo를 설치한 뒤 저장소 루트에서 실행합니다.

```sh
cargo run --locked --release -- --compare
```

기본 입력의 ATT는 FCFS 19.52, Fixed-Priority 22.50, 비선점 SJF 14.90, HybridMLQ 15.88입니다.

## 사용 방법

브라우저에서 시간에 따른 대기열과 배정 결과를 보려면 아래 명령으로 만든 `out.html`을 엽니다.

```sh
cargo run --locked --release -- --web out.html
```

[실행 옵션](docs/api/README.md#실행-옵션) · [입력 파일](docs/api/README.md#입력-파일)

## 테스트

```sh
cargo test --locked
```

mise를 사용한다면 `mise tasks`로 [작업 목록](mise.toml)을 확인합니다. `mise run dev`는 ATT 비교표를 출력하고, `mise run build`는 웹 GUI를 생성하며, `mise run check`는 테스트를 실행합니다.

[테스트 방법](docs/development/testing.md) · [검증 결과](docs/development/results.md)

## 관련 문서

[문서 목차](docs/README.md) · [작업 지침](AGENTS.md) · [팀 구성](docs/README.md#팀-구성) · [기존 구현 비교 논문](docs/development/paper.md) · [웹 배포](docs/operations/README.md)
