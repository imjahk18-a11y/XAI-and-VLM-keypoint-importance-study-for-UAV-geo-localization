def project(homography, center):
    point=homography@center
    if abs(point[2])<1e-8:
        raise ValueError("unbounded center")
    return point[:2]/point[2]
