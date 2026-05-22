# Python과 Rust 교차 검증 — SkyPort

저장소 루트에서 두 구현의 테스트를 실행하고, 같은 입력으로 생성한 기록을 비교합니다.

```bash
uv sync --locked
uv run --locked python -m pytest
cargo test --locked --manifest-path rust/Cargo.toml
uv run --locked python benchmarks/compare_results.py
```

기본 교차 검증은 기준 입력 3종을 사용합니다. 검증 도구와 벤치마크는 Cargo가 빌드한 실행 파일의 실제 경로를 읽으므로 별도의 빌드 경로 설정이 필요 없습니다.

Python 테스트는 [합성 입력 45종의 ATT](results.md#합성-입력의-정책별-att)와 [원자료의 실행 순서별 통계](comparative-analysis.md#cli-실행-순서의-영향)도 확인합니다. 두 구현의 합성 입력 기록까지 대조하려면 [전체 벤치마크](comparative-analysis.md#재현-방법)를 실행합니다.
