# PC 2 TDOA Localization

`tdoa_localization.py` implements GCC-PHAT delay estimation and nonlinear
range-difference localization. It does not claim real-world survivor-location
accuracy and does not replace site calibration.

## Required metadata

- Sensor identifiers and one consistent right-handed 3D Cartesian coordinate
  frame in metres.
- Actual sensor coordinates; positions must not be invented.
- Shared or explicitly verified synchronization and clock/sampling metadata.
- Common channel sampling rate.
- Propagation speed in metres/second and an explicit propagation model
  assumption.
- Channel/sample alignment and sufficient shared recording duration.

At least four sensors are required for 3D localization. Coordinates must span
three dimensions and must not contain duplicates or nearly duplicate positions.

## Synchronization

Channel data alone cannot prove recording-clock synchronization. The caller
must provide `{"status": "synchronized", "maximum_drift_samples": ...}` for
precise coordinate estimation. `status="assumed"` is deliberately insufficient
and returns `UNKNOWN`. Drift metadata is compared conservatively against one
sample; actual clock models should use deployment-specific limits.

## Mathematics

For sensor positions \(s_i\), source position \(x\), propagation speed \(v\),
and arrival times \(t_i\):

\[
t_i=t_0+\|x-s_i\|/v
\]

GCC-PHAT returns the estimated relative delay \(\tau_i=t_i-t_0\). Range
differences used for localization are:

\[
\Delta r_i=v\tau_i=\|x-s_i\|-\|x-s_0\|.
\]

The module solves these nonlinear range-difference equations with Gauss-Newton
from the sensor centroid. Jacobian rank, residual, and GDOP are checked.
Uncertainty is derived from the Jacobian pseudoinverse and residual/sampling
scale; it is not a calibrated field confidence.

The synthetic test has a known source and controlled integer-sample shifts.
Euclidean error is calculated as:

\[
E=\| \hat{x}-x_{\mathrm{true}}\|.
\]

The test result is reported only as controlled-algorithmic error. It must not
be presented as disaster-site accuracy.

## Limitations and assumptions

- Direct-path, constant-speed, homogeneous propagation is assumed.
- Reflections, concrete/mud/water heterogeneity, sensor delay, cable latency,
  clock drift, array calibration, and local medium changes are not modeled.
- Precise coordinates are returned only for synchronized, sufficient,
  full-rank geometry.
- Poor residual or geometry returns `UNKNOWN` rather than a precise location.
- Approximate uncertainty can conceal model and timing errors.
- The result is a candidate estimate, not confirmation of a person or reliable
  operational rescue guidance.
