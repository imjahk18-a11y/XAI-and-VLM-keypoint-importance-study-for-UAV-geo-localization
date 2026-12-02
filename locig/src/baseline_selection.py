import numpy as np
from scipy.stats import rankdata

def percentile(x):
    return (rankdata(x)-.5)/len(x)
def references(points,confidence):
    coords=np.asarray(points,float)
    anchor=int(np.argmax(confidence))
    refs={'confidence':.2+.6*(1-percentile(confidence))}
    for label,start in [('anchor',anchor),('dispersed',int(np.argmin(coords[:,0]+coords[:,1])))]:
        close=np.full(len(coords),np.inf)
        selected=[]
        for _ in range(min(len(coords),max(4,int(np.ceil(np.sqrt(len(coords))))))):
            selected.append(start)
            close=np.minimum(close,np.linalg.norm(coords-coords[start],axis=1))
            close[selected]=-1
            start=int(np.argmax(close))
        w=np.full(len(coords),.25)
        w[selected]=.9
        refs[label]=w
    return refs
