# 특징점별 실패 사례

| category   |   matches |   frames |   scenes |   frame_share |   lo95 |   hi95 |
|:-----------|----------:|---------:|---------:|--------------:|-------:|-------:|
| A          |      9559 |      996 |       92 |         0.253 |  0.245 |  0.260 |
| B          |      8385 |      958 |       92 |         0.212 |  0.204 |  0.219 |
| C          |      8412 |      959 |       92 |         0.209 |  0.202 |  0.216 |
| D          |      9187 |      968 |       92 |         0.226 |  0.218 |  0.234 |
| E          |      2203 |      673 |       92 |         0.080 |  0.075 |  0.086 |
| F          |       445 |      281 |       89 |         0.020 |  0.018 |  0.024 |

IG와 Qwen2B의 프레임 내 중간 순위 백분위를 재추정 제거 효용과 비교했다. A 양쪽 예측 일치, B IG만, C Qwen만, D 양쪽 불일치다. E는 두 예측 간 0.5 이상 차이와 효용 하위 25%, F는 두 예측 모두 하위 25%이고 효용 상위 25%인 사례로 먼저 분리했다. 동점은 평균 순위, 상수 순위는 제외했다. 표는 이미지별 분율을 장면 단위로 재표집했다. 그림은 각 범주 및 전체에서 고정 해시로 선택했다. 블록 밖 GT는 그림 영역 밖이며 JSON에 원좌표를 기록했다. 단일점 제거의 효과에는 재추정 불안정성이 포함된다. 장면의 모호성, 반복 지형 및 시각적 설명의 원인은 이 분류만으로 확정할 수 없다.


## 대표 영상 판독

| category   | frame              |   id | inside   |   inliers |   angle |   nominal_overlap |   delta_m | qwen2_reason                                                                            | qwen4_reason                              |
|:-----------|:-------------------|-----:|:---------|----------:|--------:|------------------:|----------:|:----------------------------------------------------------------------------------------|:------------------------------------------|
| A          | visloc_06_s02_k005 |  165 | False    |       290 |       0 |             0.000 |    -0.006 | a prominent yellow dot in a dense forest                                                | Distinctive tree cluster in forested area |
| B          | visloc_03_s04_k009 |  281 | True     |       146 |       0 |             0.711 |     0.121 | a tree in the middle of a pond                                                          | Tree canopy edge near water body          |
| C          | visloc_11_s01_k005 |  272 | True     |       285 |       0 |             1.000 |     0.005 | a yellow dot on a dry, rocky terrain                                                    | prominent hilltop marker in both views    |
| D          | visloc_04_s01_k006 |   90 | True     |       168 |       0 |             0.919 |     0.023 | a small yellow dot on a dark roof                                                       | Dark roof edge near central building      |
| E          | visloc_11_s01_k007 |   31 | True     |       334 |       0 |             1.000 |    -0.009 | a small yellow dot near a dry riverbed                                                  | Yellow dot near branching canyon edge     |
| F          | visloc_04_s05_k002 |    6 | False    |         7 |      90 |             0.000 |     1.029 | The marked point is a small, isolated yellow circle on a dirt path, located near a road | Roadside patch near intersection          |

E의 visloc_11_s01_k007 (#31)에는 마른 골짜기처럼 보이는 곡선 구조와 334개 inlier가 보인다. 2B와 4B가 모두 노란 표식을 언급했다. 개별점 제거는 오차를 약 0.01 m 줄였다. 지형의 정확한 유형은 확인할 수 없다. F의 visloc_04_s05_k002 (#6)에서는 도로와 직선 경계가 양쪽 영상에 보이며 7개 inlier가 남았다. 정답은 선택 블록 밖이고 오차는 622.12 m에서 623.15 m로 변했다. 도로의 시각적 유사성이 지리적 일치를 보증하지 않는 사례다. 차량 이동·계절 변화·그림자의 인과 효과는 단일 프레임으로 확인할 수 없다.
