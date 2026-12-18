import pytest

from engines.structural.simulation import (
    simulate_cantilever_tip_displacement,
    simulate_midspan_support_removal,
)


def test_opensees_cantilever_matches_elastic_beam_solution():
    length_m = 1.0
    youngs_modulus_pa = 30e9
    width_m = 0.1
    height_m = 0.1
    area_m2 = width_m * height_m
    second_moment_area_m4 = width_m * height_m**3 / 12
    tip_load_n = 1000.0

    actual_displacement_m = simulate_cantilever_tip_displacement(
        length_m=length_m,
        youngs_modulus_pa=youngs_modulus_pa,
        area_m2=area_m2,
        second_moment_area_m4=second_moment_area_m4,
        tip_load_n=tip_load_n,
    )
    expected_displacement_m = -(
        tip_load_n * length_m**3
        / (3 * youngs_modulus_pa * second_moment_area_m4)
    )

    assert actual_displacement_m == pytest.approx(expected_displacement_m, rel=1e-6)


@pytest.mark.parametrize(
    "parameter,value",
    [
        ("length_m", 0.0),
        ("youngs_modulus_pa", float("inf")),
        ("area_m2", -1.0),
        ("second_moment_area_m4", 0.0),
        ("tip_load_n", -1.0),
    ],
)
def test_cantilever_rejects_non_positive_or_non_finite_inputs(parameter, value):
    parameters = {
        "length_m": 1.0,
        "youngs_modulus_pa": 30e9,
        "area_m2": 0.01,
        "second_moment_area_m4": 1e-5,
        "tip_load_n": 1000.0,
    }
    parameters[parameter] = value

    with pytest.raises(ValueError, match=parameter):
        simulate_cantilever_tip_displacement(**parameters)


def test_removing_midspan_support_matches_simply_supported_beam_solution():
    length_m = 4.0
    youngs_modulus_pa = 30e9
    width_m = 0.2
    height_m = 0.2
    area_m2 = width_m * height_m
    second_moment_area_m4 = width_m * height_m**3 / 12
    midspan_load_n = 200.0 * 9.81

    result = simulate_midspan_support_removal(
        length_m=length_m,
        youngs_modulus_pa=youngs_modulus_pa,
        area_m2=area_m2,
        second_moment_area_m4=second_moment_area_m4,
        midspan_load_n=midspan_load_n,
    )
    expected_removed_displacement_m = -(
        midspan_load_n * length_m**3
        / (48 * youngs_modulus_pa * second_moment_area_m4)
    )

    assert result.supported_midspan_displacement_m == pytest.approx(0.0, abs=1e-12)
    assert result.removed_midspan_displacement_m == pytest.approx(
        expected_removed_displacement_m,
        rel=1e-6,
    )
    assert result.removed_midspan_displacement_m < 0


def test_support_removal_rejects_invalid_parameters():
    with pytest.raises(ValueError, match="midspan_load_n"):
        simulate_midspan_support_removal(
            length_m=4.0,
            youngs_modulus_pa=30e9,
            area_m2=0.04,
            second_moment_area_m4=0.0001,
            midspan_load_n=0.0,
        )
