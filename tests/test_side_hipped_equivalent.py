"""hipped assimétrico com uma ponta sem expressão nos pontos: é side_hipped (como no 3D)."""

from __future__ import annotations

import numpy as np

from osm3d.domain.models import RoofShape
from osm3d.reconstruction.roof_fitting import FitParams, Hypothesis, _as_side_hipped, _evaluate
from osm3d.reconstruction.roof_models import LocalFrame, roof_surface

FRAME = LocalFrame(-44_500.0, 179_500.0, 66.0, 5.0, 4.0)


def _points(hip_pos: float, hip_neg: float, seed: int = 0) -> np.ndarray:
    """Telhado hipped com pontas de comprimento ``hip_pos`` (+u) e ``hip_neg`` (−u), com o
    ruído dos telhados reais em que isto acontecia (rmse 0,1-0,2 m)."""
    rng = np.random.default_rng(seed)
    a, b = FRAME.half_length, FRAME.half_width
    u, v = rng.uniform(-a, a, 4000), rng.uniform(-b, b, 4000)
    r = a - (hip_pos + hip_neg) / 2
    shift = (hip_neg - hip_pos) / 2 / a
    z = roof_surface(RoofShape.HIPPED, u, v, a, b, 100.0, 2.0, ridge_ratio=r / a, ridge_shift=shift)
    x, y = FRAME.to_world(u, v)
    return np.column_stack([x, y, z + rng.normal(0, 0.15, len(z))])


def _asymmetric(hip_pos: float, hip_neg: float, xyz: np.ndarray):  # type: ignore[no-untyped-def]
    a = FRAME.half_length
    r = a - (hip_pos + hip_neg) / 2
    hyp = Hypothesis(
        RoofShape.HIPPED, FRAME, ridge_ratio=r / a, ridge_shift=(hip_neg - hip_pos) / 2 / a
    )
    res = _evaluate(hyp, xyz, FitParams())
    assert res is not None
    return res


def test_negligible_hip_becomes_side_hipped() -> None:
    # Ponta longa de 3 m em +u e "ponta" de 0,1 m em −u: os pontos não a distinguem de
    # uma empena (o 3D mostra-a como tal).
    xyz = _points(3.0, 0.1)
    side = _as_side_hipped(_asymmetric(3.0, 0.1, xyz), xyz, FitParams())
    assert side is not None and side.shape is RoofShape.SIDE_HIPPED
    assert not side.hypothesis.flip  # a ponta em hip é a de +u
    assert side.hypothesis.facing_azimuth_deg == 66.0  # roof:direction: para a ponta
    # Do outro lado: a ponta em −u.
    xyz = _points(0.1, 3.0)
    side = _as_side_hipped(_asymmetric(0.1, 3.0, xyz), xyz, FitParams())
    assert side is not None and side.hypothesis.flip


def test_real_short_hip_stays_hipped() -> None:
    # Duas pontas reais (3 m e 1,5 m): a empena explicaria pior os pontos.
    xyz = _points(3.0, 1.5)
    assert _as_side_hipped(_asymmetric(3.0, 1.5, xyz), xyz, FitParams()) is None
