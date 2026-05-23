# Python과 Rust 교차 검증

저장소 루트에서 두 구현의 테스트를 실행하고, 같은 입력으로 생성한 기록을 비교합니다.

```bash
uv sync --locked
uv run --locked python -m pytest
cargo test --locked --manifest-path rust/Cargo.toml
uv run --locked python benchmarks/compare_results.py
```
