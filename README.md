# SkyPort

## 소개

SkyPort는 공항 체크인 카운터를 CPU로, 승객을 프로세스로 모델링하는 비선점형 스케줄링 시뮬레이터입니다.

[시작하기](#시작하기) · [사용 방법](#사용-방법) · [테스트](#테스트) · [관련 문서](#관련-문서)

### 핵심 기능

같은 승객 명단을 네 가지 정책으로 처리해 평균 반환 시간(ATT)을 비교합니다.

<p align="center">
  <img src="docs/features/assets/core-features.svg" alt="SkyPort 핵심 기능: 스케줄러 비교, 승객 및 등급별 결과 리포트, 타임라인 기반 웹 GUI, 도착·배정·완료 이벤트 로그" width="100%"/>
</p>

### 주요 화면

[SkyPort 웹 GUI 열기](https://capstone-30.github.io/os-scheduling/)

![SkyPort 웹 GUI: 카운터·대기열·간트 차트·ATT 비교](docs/features/assets/skyport-web-preview.png)

## 기술 스택

Python 3.13.18 · Rust stable과 Cargo · 정적 HTML. 테스트에는 pytest, 논문 그림에는 matplotlib을 사용합니다.

### 아키텍처

Python과 Rust 구현이 입력과 출력 형식을 공유합니다. 엔진을 유지하면서 스케줄러만 교체할 수 있습니다. [기술 구조](docs/architecture/overview.md) · [구조도](docs/architecture/assets/system-architecture.svg)

## 시작하기

저장소 루트에서 `mise install`과 `mise run setup`을 순서대로 실행합니다. [작업 목록](mise.toml)은 `mise tasks`로 확인하고 기본 검사는 `mise run check`로 실행합니다.

### 사전 요구사항

[Python 3.13.18](.python-version) 또는 Rust 중 하나를 준비합니다. Python 구현은 표준 라이브러리만 사용합니다.

### 설치 및 실행

저장소 루트에서 사용할 구현의 명령 하나를 실행합니다. Rust는 첫 빌드 때 의존성을 내려받습니다.

```sh
uv run --locked python python/main.py --input inputs/input.txt --compare
```

```sh
cargo run --locked --release --manifest-path rust/Cargo.toml -- --compare
```

기본 입력의 ATT는 FCFS 19.52, Fixed-Priority 22.50, 비선점 SJF 14.90, HybridMLQ 15.88입니다.

## 사용 방법

브라우저에서 시간에 따른 대기열과 배정 결과를 보려면 아래 명령으로 만든 `out.html`을 엽니다.

```sh
uv run --locked python python/main.py --input inputs/input.txt --web out.html
```

[실행 옵션](docs/api/README.md#실행-옵션) · [입력 파일](docs/api/README.md#입력-파일) · [실험과 논문](docs/development/paper.md)

## 테스트

`mise run setup`이 pytest를 설치합니다. Rust 검사와 교차 검증에는 Cargo도 필요합니다.

```sh
mise run test
```

[환경 준비와 교차 검증](docs/development/testing.md) · [검증 결과](docs/development/results.md)

## 관련 문서

[프로젝트 문서 목차](docs/README.md)에서 설계, 개발과 검증, 기능, API, 설계 결정, 운영 자료를 찾을 수 있다.

[작업 지침](AGENTS.md) · [팀 구성](docs/README.md#팀-구성) · [구현 비교](docs/development/comparative-analysis.md) · [웹 배포](docs/operations/README.md)
