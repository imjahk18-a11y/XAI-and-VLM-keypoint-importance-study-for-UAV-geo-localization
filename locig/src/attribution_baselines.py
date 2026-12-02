from baseline_selection import references, percentile

def variants(points,confidence):
    refs=references(points,confidence)
    return {'confidence':[refs['confidence']], 'anchor':[refs['anchor']],
            'multi':[refs['confidence'],refs['anchor'],refs['dispersed']]}
