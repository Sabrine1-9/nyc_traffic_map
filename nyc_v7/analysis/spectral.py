"""
analysis/spectral.py
--------------------
Computes spectral centrality for each road segment.

What is spectral centrality?
    Unlike simple volume-based centrality (segment_volume / max_volume),
    spectral centrality models the road network as a GRAPH and uses the
    eigenvector of the adjacency matrix to find which segments are most
    important — not just because they're busy, but because they're connected
    to other important segments.

    Think of it like Google PageRank for roads:
        A road is important if it connects to other important roads.

How we build the graph:
    - Each road segment = a node
    - Two segments are connected (adjacent) if their endpoints are within
      a threshold distance of each other (they physically meet)
    - Edge weight = inverse of distance between endpoints (closer = stronger)

Then we compute:
    - Adjacency matrix A  (weighted by proximity)
    - Laplacian matrix L = D - A  (D = degree matrix)
    - Fiedler vector      = eigenvector of 2nd smallest eigenvalue of L
    - Spectral centrality = position in Fiedler vector (normalized 0–1)

    The Fiedler vector partitions the graph — nodes with extreme values
    are the most structurally critical (bridges between clusters).
"""

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import eigsh
from math import radians, sin, cos, sqrt, atan2


# Max distance (km) between segment endpoints to consider them connected
ADJACENCY_THRESHOLD_KM = 0.3


def compute_spectral_centrality(agg: pd.DataFrame) -> pd.DataFrame:
    """
    Add spectral_centrality column using graph Laplacian eigenvector analysis.

    Args:
        agg: segment DataFrame with lat, lng, lat1, lng1, lat2, lng2

    Returns:
        Same DataFrame with: spectral_centrality column added
    """
    print("  Computing spectral centrality (graph Laplacian) ...")

    n = len(agg)
    if n < 3:
        agg["spectral_centrality"] = 0.0
        return agg

    # Build adjacency matrix
    A = _build_adjacency_matrix(agg)

    # Compute normalized graph Laplacian  L = D - A
    degrees = np.array(A.sum(axis=1)).flatten()
    D       = np.diag(degrees)
    L       = D - A.toarray()

    # Fiedler vector = eigenvector of 2nd smallest eigenvalue
    # (smallest is always 0 for connected graph)
    try:
        # Use sparse solver for efficiency; k=2 gets 2 smallest eigenvalues
        eigenvalues, eigenvectors = eigsh(
            csr_matrix(L), k=min(6, n - 1), which="SM"
        )
        idx     = np.argsort(eigenvalues)
        fiedler = eigenvectors[:, idx[1]]  # 2nd smallest = Fiedler vector
    except Exception as e:
        print(f"      ⚠ Eigenvector solver failed ({e}), using degree centrality fallback")
        fiedler = degrees

    # Spectral centrality = absolute value of Fiedler position, normalized 0–1
    sc = np.abs(fiedler)
    sc_min, sc_max = sc.min(), sc.max()
    if sc_max > sc_min:
        sc = (sc - sc_min) / (sc_max - sc_min)
    else:
        sc = np.zeros(n)

    agg = agg.copy()
    agg["spectral_centrality"] = sc

    top3 = agg.nlargest(3, "spectral_centrality")[["link_name", "spectral_centrality"]]
    print(f"      Graph: {n} nodes, {int(A.sum() / 2)} edges")
    print(f"      Top spectral nodes:")
    for _, r in top3.iterrows():
        print(f"        {r['link_name'][:50]:50s}  sc={r['spectral_centrality']:.3f}")

    return agg


def _build_adjacency_matrix(agg: pd.DataFrame) -> csr_matrix:
    """
    Build a weighted adjacency matrix where two segments are connected
    if any of their endpoints (start or end) are within ADJACENCY_THRESHOLD_KM.
    Edge weight = 1 / distance  (closer = stronger connection).
    """
    n       = len(agg)
    rows, cols, data = [], [], []

    # Collect all endpoint pairs for each segment: (lat1,lng1) and (lat2,lng2)
    endpoints = list(zip(
        agg["lat1"].values, agg["lng1"].values,
        agg["lat2"].values, agg["lng2"].values,
    ))

    for i in range(n):
        for j in range(i + 1, n):
            dist = _min_endpoint_distance(endpoints[i], endpoints[j])
            if dist < ADJACENCY_THRESHOLD_KM and dist > 0:
                weight = 1.0 / dist
                rows += [i, j]
                cols += [j, i]
                data += [weight, weight]

    return csr_matrix((data, (rows, cols)), shape=(n, n))


def _min_endpoint_distance(ep1: tuple, ep2: tuple) -> float:
    """
    Return the minimum Haversine distance (km) between the endpoints of
    two segments.  Each segment has two endpoints → 4 combinations checked.
    """
    lat1a, lng1a, lat1b, lng1b = ep1
    lat2a, lng2a, lat2b, lng2b = ep2

    return min(
        _haversine(lat1a, lng1a, lat2a, lng2a),
        _haversine(lat1a, lng1a, lat2b, lng2b),
        _haversine(lat1b, lng1b, lat2a, lng2a),
        _haversine(lat1b, lng1b, lat2b, lng2b),
    )


def _haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Return great-circle distance in kilometres between two points."""
    R    = 6371.0
    dlat = radians(lat2 - lat1)
    dlng = radians(lng2 - lng1)
    a    = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlng / 2) ** 2
    return R * 2 * atan2(sqrt(a), sqrt(1 - a))
