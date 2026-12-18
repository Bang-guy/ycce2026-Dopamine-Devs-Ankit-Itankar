from math import isfinite

import openseespy.opensees as ops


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
    for name, value in parameters.items():
        if not isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be a finite value greater than zero")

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
