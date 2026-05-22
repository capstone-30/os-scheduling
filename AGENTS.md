# SkyPort 작업 지침

## 프로젝트 범위

공항 카운터 배정으로 비선점 스케줄링 정책을 비교한다. `python/`과 `rust/`가 `inputs/`의 입력을 공유한다.

## 작업별 참고 문서

작업 전 [요구사항](docs/features/requirements.md)과 [기술 구조](docs/architecture/overview.md)를 순서대로 읽는다. 두 문서가 충돌하면 요구사항을 우선하고, 구조와 검증 전략은 기술 구조 문서를 따른다.

[문서 목차](docs/README.md)에서 작업에 필요한 자료를 찾고, 문서를 수정할 때는 [작성·관리 기준](docs/development/documentation.md)을 따른다.

CLI 변경은 [입출력 계약](docs/api/README.md), 정책이나 계산 변경은 [구현 비교](docs/development/comparative-analysis.md)를 확인한다.

## 변경 규칙

- 동작을 바꿀 때는 관련 명세를 먼저 갱신하고 테스트를 함께 수정한다.
- 두 구현의 입출력 형식을 일치시키고 정책은 평균 반환 시간(ATT)으로 평가한다.

## 실행과 검증

루트에서 `mise tasks`로 [작업 목록](mise.toml)을 확인하고 `mise run check`로 기본 검사를 실행한다.

[시작하기](README.md#시작하기)와 [테스트](README.md#테스트)를 기준으로 변경 범위에 맞게 검증한다.

루트에서 Python은 `uv run --locked python -m pytest`, Rust는 `cargo test --locked --manifest-path rust/Cargo.toml`로 검사한다. 공통 동작 변경 시 [교차 검증](docs/development/testing.md)에 따라 `uv run --locked python benchmarks/compare_results.py`도 실행한다.

문서 변경 시 목차와 본문에서 파일과 제목으로 연결되는 링크를 확인한다.

## 완료 기준

공통 동작을 변경했다면 같은 입력에 대한 두 구현의 결과를 비교한다. 차이가 있으면 [검증 결과](docs/development/results.md)에 근거를 남긴다. 실행한 검사와 결과, 확인하지 못한 항목을 보고한다.
