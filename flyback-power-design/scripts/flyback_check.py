"""First-order operating-point and primary RCD calculations for flyback converters."""

import argparse
import json
import math


def positive(value):
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("expected a finite positive number")
    return number


def fraction(value):
    number = positive(value)
    if number > 1:
        raise argparse.ArgumentTypeError("expected a fraction between 0 and 1")
    return number


def operating_point(args):
    bus = args.bus_v
    reflected = args.reflected_v
    inductance = args.lp_uh * 1e-6
    frequency = args.frequency_khz * 1e3
    power_in = args.output_w / args.efficiency

    duty_boundary = reflected / (bus + reflected)
    current_boundary = bus * duty_boundary / (inductance * frequency)
    power_boundary = bus * duty_boundary * current_boundary / 2
    if math.isclose(power_in, power_boundary, rel_tol=1e-9):
        mode = "BCM"
        duty_on = duty_boundary
        duty_secondary = 1 - duty_on
        duty_idle = 0.0
        peak, valley = current_boundary, 0.0
    elif power_in < power_boundary:
        mode = "DCM"
        peak, valley = math.sqrt(2 * power_in / (inductance * frequency)), 0.0
        duty_on = inductance * peak * frequency / bus
        duty_secondary = inductance * peak * frequency / reflected
        duty_idle = 1 - duty_on - duty_secondary
    else:
        mode = "CCM"
        duty_on = duty_boundary
        duty_secondary = 1 - duty_on
        duty_idle = 0.0
        average_on = power_in / (bus * duty_on)
        peak = average_on + current_boundary / 2
        valley = average_on - current_boundary / 2

    mean_square = (peak * peak + peak * valley + valley * valley) / 3
    result = {
        "mode": mode,
        "input_power_w": power_in,
        "boundary_input_power_w": power_boundary,
        "boundary_lp_uh": (bus * duty_boundary) ** 2 / (2 * frequency * power_in) * 1e6,
        "d_on": duty_on,
        "d_secondary": duty_secondary,
        "d_idle": duty_idle,
        "primary_peak_a": peak,
        "primary_valley_a": valley,
        "primary_rms_a": math.sqrt(duty_on * mean_square),
    }
    if args.turns_ratio is not None:
        result["secondary_peak_a"] = args.turns_ratio * peak
        result["secondary_rms_a"] = args.turns_ratio * math.sqrt(duty_secondary * mean_square)
    return result


def clamp(args):
    leakage = args.leakage_uh * 1e-6
    frequency = args.pulse_khz * 1e3
    peak = args.peak_a
    reflected = args.reflected_v
    voltage = args.clamp_v
    headroom = voltage - reflected
    if headroom <= 0:
        raise ValueError("clamp voltage must exceed reflected voltage")
    if voltage * (1 - args.ripple_fraction / 2) <= reflected:
        raise ValueError("clamp voltage at estimated ripple minimum must exceed reflected voltage")

    clamp_time = leakage * peak / headroom
    if clamp_time * frequency >= 1:
        raise ValueError("estimated clamp conduction exceeds the pulse period")

    energy = leakage * peak * peak / 2
    loss = energy * frequency * voltage / headroom
    resistance = voltage * voltage / loss
    return {
        "clamp_resistance_ohm": resistance,
        "clamp_power_w": loss,
        "min_effective_capacitance_nf": 1e9 / (resistance * frequency * args.ripple_fraction),
        "clamp_conduction_us": clamp_time * 1e6,
        "ideal_drain_clamp_level_v": args.bus_v + voltage,
        "ideal_clamp_diode_reverse_v": args.bus_v + voltage,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    point = commands.add_parser("point", help="single-output ideal fixed-frequency operating point")
    point.add_argument("--bus-v", type=positive, required=True)
    point.add_argument("--reflected-v", type=positive, required=True)
    point.add_argument("--lp-uh", type=positive, required=True)
    point.add_argument("--frequency-khz", type=positive, required=True)
    point.add_argument("--output-w", type=positive, required=True)
    point.add_argument("--efficiency", type=fraction, required=True)
    point.add_argument("--turns-ratio", type=positive, help="optional Np/Ns for secondary currents")
    point.set_defaults(calculate=operating_point)

    rcd = commands.add_parser("clamp", help="bus-referenced primary RCD first pass")
    rcd.add_argument("--bus-v", type=positive, required=True)
    rcd.add_argument("--reflected-v", type=positive, required=True)
    rcd.add_argument("--leakage-uh", type=positive, required=True)
    rcd.add_argument("--peak-a", type=positive, required=True)
    rcd.add_argument("--pulse-khz", type=positive, required=True)
    rcd.add_argument("--clamp-v", type=positive, required=True, help="mean voltage across the clamp capacitor")
    rcd.add_argument("--ripple-fraction", type=fraction, default=0.05, help="target ripple p-p / clamp voltage")
    rcd.set_defaults(calculate=clamp)

    args = parser.parse_args()
    if args.command == "clamp" and args.ripple_fraction > 0.1:
        parser.error("clamp ripple fraction must be at most 0.1 for the small-ripple model")

    try:
        result = args.calculate(args)
        output = json.dumps(result, indent=2, allow_nan=False)
    except (ValueError, ArithmeticError) as exc:
        parser.error(str(exc))
    print(output)


if __name__ == "__main__":
    main()
