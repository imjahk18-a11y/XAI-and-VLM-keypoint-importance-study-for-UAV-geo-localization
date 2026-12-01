from lib import *
records=[
('gleam','GLEAM: Learning to Match and Explain in Cross-View Geo-Localization','Xudong Lu|Zhi Zheng|Yi Wan|Yongxiang Yao|Annan Wang|Renrui Zhang|Panwang Xia|Qiong Wu|Qingyun Li|Weifeng Lin|Xiangyu Zhao|Peifeng Ma|Xue Yang|Hongsheng Li',2025,'arXiv','https://arxiv.org/abs/2509.07450','교차 시점 검색과 매칭 이유의 자연어 설명을 함께 평가한다.','uav cross xai vlm'),
('skylink','SkyLink: A Large Vision-Language Model Driven Re-ranking Framework for Cross-View UAV geolocalization','Bowen Liu|Pengyue Jia|Wanyu Wang|Derong Xu|Jiawei Cheng|Jiancheng Dong|Xiao Han|Zimo Zhao|Chao Zhang|Bowen Yu|Fangyu Hong|Xiangyu Zhao',2026,'arXiv','https://arxiv.org/abs/2603.08063','시점 간 관계를 모델링하여 위성영상 후보의 검색 순위를 조정한다.','uav cross vlm'),
('gradeclip','Grad-ECLIP: Gradient-based Visual and Textual Explanations for CLIP','Chenyang Zhao|Kun Wang|Janet H. Hsiao|Antoni B. Chan',2025,'arXiv extended version','https://arxiv.org/abs/2502.18816','영상·문장 유사도에 기여하는 영상 영역과 단어를 구분한다.','xai vlm'),
('siamese','Explainable Image Similarity: Integrating Siamese Networks and Grad-CAM','Ioannis E. Livieris|Emmanuel Pintelas|Niki Kiriakidou|Panagiotis Pintelas',2023,'Journal of Imaging','https://doi.org/10.3390/jimaging9100224','Siamese 유사도의 사실적·반사실적 열지도를 제시한다.','xai'),
('good','Good Feature Selection for Least Squares Pose Optimization in VO/VSLAM','Yipu Zhao|Patricio A. Vela',2018,'IEEE/RSJ IROS','https://arxiv.org/abs/1905.07807','Max-logDet을 이용하여 자세 최적화에 기여하는 특징을 선택한다.','point geometry'),
('rise','RISE: Randomized Input Sampling for Explanation of Black-box Models','Vitali Petsiuk|Abir Das|Kate Saenko',2018,'BMVC','https://arxiv.org/abs/1806.07421','분류기의 출력 변화로 삭제·삽입 설명 충실도를 평가한다.','xai'),
('loma','LoMa: Local Feature Matching Revisited','David Nordström|Johan Edstedt|Georg Bökman|Jonathan Astermark|Anders Heyden|Viktor Larsson|Mårten Wadenbäck|Michael Felsberg|Fredrik Kahl',2026,'arXiv version','https://arxiv.org/abs/2604.04931','국소 대응점 매칭 모델의 학습 및 정확도를 평가한다.',''),
('ig','Axiomatic Attribution for Deep Networks','Mukund Sundararajan|Ankur Taly|Qiqi Yan',2017,'ICML','https://proceedings.mlr.press/v70/sundararajan17a.html','기준 입력과 관측 입력 사이 경로를 따라 기울기를 적분한다.','xai'),
('pope','Evaluating Object Hallucination in Large Vision-Language Models','Yifan Li|Yifan Du|Kun Zhou|Jinpeng Wang|Wayne Xin Zhao|Ji-Rong Wen',2023,'EMNLP','https://aclanthology.org/2023.emnlp-main.20/','POPE는 실제 객체의 존재 여부를 질의해 대형 VLM의 객체 환각을 평가한다. UAV 지형 설명의 의미 오류를 확인하려면 별도의 시각 근거 검증이 필요하다.','vlm'),
('fabmap','FAB-MAP: Probabilistic Localization and Mapping in the Space of Appearance','Mark Cummins|Paul Newman',2008,'International Journal of Robotics Research','https://www.robots.ox.ac.uk/~mobile/Papers/IJRR_2008_FabMap.pdf','외관이 비슷한 서로 다른 장소를 같은 장소로 판단할 위험을 확률 모델로 다룬다.','')]
axes='uav cross xai vlm point same_point_xai_vlm meter_ablation geometry tile_error_control oracle_tile'.split()
rows=[];bib=[];report=[]
for key,title,authors,year,venue,url,note,positive in records:
    names=authors.replace('|',' and ')
    rows.append(dict(title=title,authors=names,year=year,venue_or_version=venue,url=url,finding=note,**{a:'reported' if a in positive.split() else 'not established in reviewed source' for a in axes}))
    bib.append('@misc{'+key+',\n  title = {'+title+'},\n  author = {'+names+'},\n  year = {'+str(year)+'},\n  howpublished = {'+venue+'},\n  url = {'+url+'}\n}')
    report.append(f'- {names.replace(" and ",", ")} ({year}). {note} [{title}]({url})')
table('tables/related_work_comparison.csv',pd.DataFrame(rows))
doc('references.bib','\n\n'.join(bib))
doc('reports/RELATED_WORK.md','# 선행 연구\n\n'+'\n\n'.join(report)+'\n\nCSV의 미확인은 저자가 해당 실험을 하지 않았다는 판정이 아니다. arXiv 항목은 확인한 판본의 최초 제출 연도를 기재했다.')
doc('reports/NOVELTY_ANALYSIS.md','# 신규성의 범위\n\n교차 시점 매칭 설명은 GLEAM, 영상 유사도 기여 분석은 Grad-ECLIP과 Siamese Grad-CAM, 특징 선택과 자세 정확도의 관계는 Zhao와 Vela가 앞서 연구했다. 삭제에 따른 출력 변화 역시 RISE 등에서 평가했다. 이 연구에서 직접 비교 가능한 부분은 동일한 LoMa 대응점에서 얻은 VLM·XAI·기하 순위를 이미지 조건별로 짝지어 매칭 변화와 실제 미터 오차 변화에 대조한 것이다. Oracle 블록을 통해 검색 오류가 이 비교에 미치는 영향을 별도로 측정한다. 확인한 자료에서 이 조합 전체를 재현한 선행 실험은 식별되지 않았다. 이 조사만으로 최초성을 주장할 수 없으며 단일 시스템·자료에 한정된 평가 기여다.')
