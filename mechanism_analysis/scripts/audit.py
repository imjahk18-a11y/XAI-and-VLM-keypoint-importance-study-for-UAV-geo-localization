from measure import *
from lib import table,doc
from collections import defaultdict
def records(name):
    out=[]
    for p in sorted((M/'evaluation').glob('*/*.pkl.gz')):
        with gzip.open(p,'rb') as f:d=pickle.load(f)
        for row in d.get(name,[]):out.append({**d['metadata'],**row})
    return pd.DataFrame(out)
if __name__=='__main__':
    co=pd.read_csv(P/'block_control/tables/coordinate_audit.csv')
    rel=pd.read_csv(P/'block_control/tables/relative_projection_check.csv')
    result=dict(frames=len(co),center_inside=co.center_inside.sum(),positive_nominal_overlap=(co.nominal_overlap>0).sum(),max_block_roundtrip_px=co.coordinate_residual_px.max(),max_relative_gps_check_px=rel.max_relative_projection_error_px.max(),pixels_per_metre=4)
    table(M/'tables/coordinate_validation.csv',pd.DataFrame([result]))
    d=records('metric_validation');s=records('reestimation_stability')
    assert d.id_match.min()==1 and d.base_error_residual_m.max()<1e-4 and result['max_block_roundtrip_px']<.02
    def summ(x,fields):return x.groupby('condition')[fields].agg(['count','mean','max']).to_string()
    doc(M/'reports/VALIDITY_AUDIT.md','# 기존 실험 타당성 검증\n\n'+str(result)+'\n\n원본 export_visloc의 동·남 방향 좌표와 4 px/m 축척을 재검산한 상대 좌표 검사다. 원 GeoTIFF tie point를 확보하지 못해 절대 CRS 등록은 독립 검증할 수 없다. 촬영 영역은 회전된 64 m 정사각형 근사다.\n\nLoMa의 원 대응 ID, 양쪽 descriptor 인덱스, 마스크와 XAI/VLM ID를 대조했다. 기존 IG는 선택한 매칭 점수의 평균을 설명한다. 원본 MAGSAC++와 동일한 OpenCV 함수 및 설정으로 재추정하고 (128,128) 투영을 지도 좌표로 변환했다. 실패 시 블록 중심 대체를 유지했다.\n\n'+summ(d,['base_error_residual_m','fail_mask_disagreements','replay_mask_agreement'])+'\n\n동일 입력 10회, 서로 다른 OpenCV seed.\n\n'+summ(s,['maximum_displacement_m']))
