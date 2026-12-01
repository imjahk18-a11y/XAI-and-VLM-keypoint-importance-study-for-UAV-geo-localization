# 기존 실험 타당성 검증

{'frames': 1112, 'center_inside': 157, 'positive_nominal_overlap': 206, 'max_block_roundtrip_px': 0.0050400000000081, 'max_relative_gps_check_px': 0.2166234791975134, 'pixels_per_metre': 4}

원본 export_visloc의 동·남 방향 좌표와 4 px/m 축척을 재검산한 상대 좌표 검사다. 원 GeoTIFF tie point를 확보하지 못해 절대 CRS 등록은 독립 검증할 수 없다. 촬영 영역은 회전된 64 m 정사각형 근사다.

LoMa의 원 대응 ID, 양쪽 descriptor 인덱스, 마스크와 XAI/VLM ID를 대조했다. 기존 IG는 선택한 매칭 점수의 평균을 설명한다. 원본 MAGSAC++와 동일한 OpenCV 함수 및 설정으로 재추정하고 (128,128) 투영을 지도 좌표로 변환했다. 실패 시 블록 중심 대체를 유지했다.

          base_error_residual_m           fail_mask_disagreements          replay_mask_agreement          
                          count mean  max                   count mean max                 count mean  max
condition                                                                                                 
A                            30  0.0  0.0                      30  0.0   0                    30  1.0  1.0
D                            30  0.0  0.0                      30  0.0   0                    30  1.0  1.0

동일 입력 10회, 서로 다른 OpenCV seed.

          maximum_displacement_m          
                           count mean  max
condition                                 
A                             30  0.0  0.0
D                             30  0.0  0.0
