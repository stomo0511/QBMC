
from typing import Dict, Any, Tuple, List
import numpy as np

def _as_array(values) -> np.ndarray:
    arr = np.array(values)
    if arr.ndim == 1:
        return arr
    if arr.ndim == 3 and arr.shape[-1] == 1:
        arr = arr.squeeze(-1)
    return arr

def verify_qbmc_constraints(values, bs:int, tol:float=1e-6) -> Dict[str, Any]:
    X = _as_array(values)
    if X.ndim != 2:
        return {
            "error": f"Expected a 2D array for x, got shape {X.shape}. "
                     "If you passed a 1D vector, reshape to (N, B)."
        }
    N, B = X.shape
    
    binary_ok = True
    binary_violations: List[Tuple[int,int,float]] = []
    for i in range(N):
        for b in range(B):
            v = X[i, b]
            if not (abs(v - 0.0) <= tol or abs(v - 1.0) <= tol):
                binary_ok = False
                binary_violations.append((i, b, float(v)))
    
    node_sums = X.sum(axis=1)
    c1_violations: List[Tuple[int, float]] = []
    for i, s in enumerate(node_sums):
        if abs(s - 1.0) > tol:
            c1_violations.append((i, float(s)))
    c1_ok = (len(c1_violations) == 0)
    
    block_loads = X.sum(axis=0)
    c2_violations: List[Tuple[int, float, float]] = []
    # Note: capacity is <= bs
    for b, load in enumerate(block_loads):
        if load - bs > tol:
            c2_violations.append((b, float(load), float(load - bs)))
    c2_ok = (len(c2_violations) == 0)
    
    return {
        "shape": (N, B),
        "binary_ok": binary_ok,
        "binary_violations": binary_violations,
        "C1_onehot_ok": c1_ok,
        "C1_node_sum": node_sums,
        "C1_violations": c1_violations,
        "C2_capacity_ok": c2_ok,
        "C2_block_loads": block_loads,
        "C2_violations": c2_violations,
    }
