# 실험 결과와 논문 빌드 — SkyPort

아래 명령은 저장소 루트에서 실행합니다.

## 논문 초안

[SkyPort의 Python 구현과 Rust 구현 비교](skyport-paper.pdf)는 네 정책의 실행 기록과 프로그램 실행 비용을 분석한다. [부하별 ATT와 aging 실험](results.md#기준선), [구현 비교](comparative-analysis.md), [논문 측정 원자료](benchmark_samples.csv), [통계 요약](benchmark_samples_summary.csv)을 함께 제공한다.

<p align="center">
  <img src="assets/skyport-paper-1.jpg" alt="SkyPort 논문 1페이지" width="49%"/>
  <img src="assets/skyport-paper-2.jpg" alt="SkyPort 논문 2페이지" width="49%"/>
</p>

## 논문 빌드

한글은 Tectonic에서 제공하는 은바탕을, 영문은 Times New Roman을 사용한다. macOS 이외의 환경에서는 아래 경로를 Times New Roman 글꼴이 설치된 폴더로 바꾼다. 첫 실행 시 IEEEtran과 ko.TeX 등 필요한 패키지를 내려받는다.

```bash
tectonic -Z search-path="/System/Library/Fonts/Supplemental" docs/development/skyport-paper.tex
```

논문은 단일화 이전 실험 기록이다. 빌드에는 보관된 [배정 변화](figures/assignment_changes.pdf)와 [실행 시간](figures/elapsed_time.pdf) 그림을 그대로 사용한다.
