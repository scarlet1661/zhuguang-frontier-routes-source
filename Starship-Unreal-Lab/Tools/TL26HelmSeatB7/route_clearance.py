"""Clearance to the recorded R2 walking capsule, using native seat vertices in ship cm."""
import numpy as np

from scope import BASE, EV, OUT, PART, read, write


def run():
    record = BASE / "shipping/after/720/tl26-run.json"
    movement = read(record)
    route, = [row for row in movement["routes"] if row["route"].startswith("R2")]
    track = np.asarray([route["initialFoot"], *route["footTrack"], route["endFoot"]])[:, :2]
    capsule = movement["radius"]
    mechanism_file = EV / "TL26Batch04RampG1b/after/mechanisms.json"
    seat, = [row for row in read(mechanism_file)["mechanisms"] if row["id"] == "helm_seat"]
    pivot = np.array(seat["pivotUECm"][:2])
    sign = seat["axisUE"][2]
    assert np.allclose(seat["axisUE"][:2], 0) and abs(sign) == 1

    # A gap between projections on any unit axis is a lower bound for the 2D separation.
    # Use each walking segment's entire projection. Ignoring height includes the full chair.
    directions = np.deg2rad(np.arange(180))
    axes = np.stack([np.cos(directions), np.sin(directions)])
    track_dots = track @ axes
    low = np.minimum(track_dots[:-1], track_dots[1:])
    high = np.maximum(track_dots[:-1], track_dots[1:])
    result = {}
    for state in ("before", "after"):
        geometry = read(OUT / state / "native-geometry.json")[PART]
        rest = np.unique(np.asarray(geometry["points"])[:, :2], axis=0) - pivot
        samples = []
        for degree in range(81):
            angle = np.deg2rad(degree * sign)
            c, s = np.cos(angle), np.sin(angle)
            dots = (rest @ np.array([[c, s], [-s, c]]) + pivot) @ axes
            gaps = np.maximum(low - dots.max(0), dots.min(0) - high)
            samples.append(float(gaps.max(axis=1).min() - capsule))
        half_step_travel = 2 * np.linalg.norm(rest, axis=1).max() * np.sin(np.deg2rad(.25))
        result[state] = dict(at0Cm=samples[0], at80Cm=samples[-1],
                             minimumSampleCm=min(samples), minimumSampleDeg=int(np.argmin(samples)),
                             continuousLowerBoundCm=float(min(samples) - half_step_travel))
    write(OUT / "route-seat-clearance.json", dict(record=str(record.relative_to(EV)),
          route=route["route"], capsuleRadiusCm=capsule, measuredPathCm=track.tolist(),
          method="Lower bounds for the recorded foot-track polyline, all seat heights; "
                 "1-degree separating axes and seat samples, continuous bound subtracts half-step travel. "
                 "Does not claim clearance at arbitrary off-route positions.", results=result))
    print(result)


if __name__ == "__main__":
    run()
