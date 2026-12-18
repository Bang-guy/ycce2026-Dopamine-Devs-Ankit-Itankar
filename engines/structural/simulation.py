from dataclasses import dataclass
from math import isfinite
from threading import Lock

try:
    import openseespy.opensees as ops

    HAS_OPENSEES = True
except ImportError:  # pragma: no cover - Python 3.14 fallback when OpenSeesPy wheel absent
    ops = None
    HAS_OPENSEES = False

OPENSEES_LOCK = Lock()


@dataclass(frozen=True)
class SupportRemovalResult:
    supported_midspan_displacement_m: float
    removed_midspan_displacement_m: float


def _validate_positive_parameters(parameters: dict[str, float]) -> None:
    for name, value in parameters.items():
        if not isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be a finite value greater than zero")


def simulate_cantilever_tip_displacement(
    length_m: float,
    youngs_modulus_pa: float,
    area_m2: float,
    second_moment_area_m4: float,
    tip_load_n: float,
) -> float:
    """Return signed vertical tip displacement for a linear elastic cantilever.

    Units are metres, pascals, square metres, fourth-power metres, and newtons.
    The load is applied downward, so a successful result is negative.
    """
    parameters = {
        "length_m": length_m,
        "youngs_modulus_pa": youngs_modulus_pa,
        "area_m2": area_m2,
        "second_moment_area_m4": second_moment_area_m4,
        "tip_load_n": tip_load_n,
    }
    _validate_positive_parameters(parameters)

    if ops is None:
        raise RuntimeError("OpenSeesPy is not installed in this Python environment")

    with OPENSEES_LOCK:
        ops.wipe()
        try:
            ops.model("basic", "-ndm", 2, "-ndf", 3)
            ops.node(1, 0.0, 0.0)
            ops.node(2, length_m, 0.0)
            ops.fix(1, 1, 1, 1)

            ops.geomTransf("Linear", 1)
            ops.element(
                "elasticBeamColumn",
                1,
                1,
                2,
                area_m2,
                youngs_modulus_pa,
                second_moment_area_m4,
                1,
            )

            ops.timeSeries("Linear", 1)
            ops.pattern("Plain", 1, 1)
            ops.load(2, 0.0, -tip_load_n, 0.0)
            ops.constraints("Plain")
            ops.numberer("Plain")
            ops.system("BandGeneral")
            ops.test("NormDispIncr", 1e-12, 10)
            ops.algorithm("Linear")
            ops.integrator("LoadControl", 1.0)
            ops.analysis("Static")

            if ops.analyze(1) != 0:
                raise RuntimeError("OpenSeesPy failed to solve the cantilever benchmark")

            displacement_m = float(ops.nodeDisp(2, 2))
            if not isfinite(displacement_m):
                raise RuntimeError("OpenSeesPy returned a non-finite displacement")
            return displacement_m
        finally:
            ops.wipe()


def simulate_midspan_support_removal(
    length_m: float,
    youngs_modulus_pa: float,
    area_m2: float,
    second_moment_area_m4: float,
    midspan_load_n: float,
) -> SupportRemovalResult:
    """Compare midspan deflection before and after removing a beam support.

    The surrogate is a 2D, linear-elastic, simply supported beam with an optional
    vertical midspan support. It is not a rubble-block or contact simulation.
    """
    _validate_positive_parameters(
        {
            "length_m": length_m,
            "youngs_modulus_pa": youngs_modulus_pa,
            "area_m2": area_m2,
            "second_moment_area_m4": second_moment_area_m4,
            "midspan_load_n": midspan_load_n,
        }
    )

    if ops is None:
        raise RuntimeError("OpenSeesPy is not installed in this Python environment")

    def solve(midspan_supported: bool) -> float:
        ops.wipe()
        try:
            ops.model("basic", "-ndm", 2, "-ndf", 3)
            ops.node(1, 0.0, 0.0)
            ops.node(2, length_m / 2, 0.0)
            ops.node(3, length_m, 0.0)
            ops.fix(1, 1, 1, 0)
            ops.fix(2, 0, 1 if midspan_supported else 0, 0)
            ops.fix(3, 0, 1, 0)

            ops.geomTransf("Linear", 1)
            for element_id, start_node, end_node in ((1, 1, 2), (2, 2, 3)):
                ops.element(
                    "elasticBeamColumn",
                    element_id,
                    start_node,
                    end_node,
                    area_m2,
                    youngs_modulus_pa,
                    second_moment_area_m4,
                    1,
                )

            ops.timeSeries("Linear", 1)
            ops.pattern("Plain", 1, 1)
            ops.load(2, 0.0, -midspan_load_n, 0.0)
            ops.constraints("Plain")
            ops.numberer("Plain")
            ops.system("BandGeneral")
            ops.test("NormDispIncr", 1e-12, 10)
            ops.algorithm("Linear")
            ops.integrator("LoadControl", 1.0)
            ops.analysis("Static")

            if ops.analyze(1) != 0:
                raise RuntimeError(
                    "OpenSeesPy failed to solve the support-removal surrogate"
                )

            displacement_m = float(ops.nodeDisp(2, 2))
            if not isfinite(displacement_m):
                raise RuntimeError(
                    "OpenSeesPy returned a non-finite midspan displacement"
                )
            return displacement_m
        finally:
            ops.wipe()

    if ops is None:
        raise RuntimeError("OpenSeesPy is not installed in this Python environment")

    with OPENSEES_LOCK:
        supported_displacement_m = solve(midspan_supported=True)
        removed_displacement_m = solve(midspan_supported=False)

    return SupportRemovalResult(
        supported_midspan_displacement_m=supported_displacement_m,
        removed_midspan_displacement_m=removed_displacement_m,
    )
