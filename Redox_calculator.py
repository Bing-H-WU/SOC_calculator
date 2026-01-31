#!/usr/bin/env python3
"""CLI calculator for time to target SOC of a redox mediator.

Example run (inputs abbreviated):
-------------------------------
Mediator name: Ferri/Ferro
Concentration (mM): 50
Volume (mL): 50
Electrons per molecule (n): 1
Target SOC (%): 90
Current mode (DC/PC/PRC): DC
Electrode area (cm^2) [1.0]:
Faradaic efficiency (%) [100]:
Initial SOC (%) [0]:
Direction (reduction/oxidation) [reduction]:
DC current density (mA/cm^2): 10

--- Summary ---
Mediator: Ferri/Ferro
Total moles: 0.002500 mol
n (e-/molecule): 1
Faradaic efficiency: 100.0 %
Initial SOC: 0.0 %
Target SOC: 90.0 %
Delta SOC: 90.0 %
Required charge: 21709.20 C
Mode: DC
Current density: 10.0 mA/cm^2
Area: 1.0 cm^2
Current: 10.000 mA
Time: 2170920.0 s (36182.0 min, 603.0 h)
-------------------------------
"""

import math

FARADAY = 96485.33212  # C/mol e-


def get_float(prompt, default=None, allow_zero=False):
    """Prompt for float with optional default."""
    while True:
        raw = input(prompt).strip()
        if raw == "" and default is not None:
            return float(default)
        try:
            val = float(raw)
        except ValueError:
            print("  -> Please enter a valid number.")
            continue
        if val < 0 or (val == 0 and not allow_zero):
            print("  -> Value must be positive." if not allow_zero else "  -> Value must be non-negative.")
            continue
        return val


def get_int(prompt):
    """Prompt for integer."""
    while True:
        raw = input(prompt).strip()
        try:
            val = int(raw)
        except ValueError:
            print("  -> Please enter a valid integer.")
            continue
        if val <= 0:
            print("  -> Value must be a positive integer.")
            continue
        return val


def compute_moles(concentration_mM, volume_mL):
    """Compute total moles from mM and mL."""
    mol_per_L = concentration_mM * 1e-3
    L = volume_mL * 1e-3
    return mol_per_L * L


def compute_Q_required(moles_total, n, delta_soc_percent, fe_percent):
    """Compute required charge in Coulombs."""
    return (delta_soc_percent / 100.0) * moles_total * n * FARADAY / (fe_percent / 100.0)


def dc_time(Q_required, current_density_mA_cm2, area_cm2):
    """Time in seconds for DC current."""
    I_A = current_density_mA_cm2 * area_cm2 / 1000.0
    if I_A <= 0:
        raise ValueError("DC current must be > 0.")
    return Q_required / I_A, I_A


def pc_time(Q_required, current_density_mA_cm2, area_cm2, on_s, off_s):
    """Time for pulse current (unidirectional). Returns (ideal, rounded, I_avg)."""
    I_on = current_density_mA_cm2 * area_cm2 / 1000.0
    if I_on <= 0:
        raise ValueError("Pulse current must be > 0.")
    if on_s <= 0 or off_s < 0:
        raise ValueError("Pulse times must be non-negative and on_time > 0.")
    duty = on_s / (on_s + off_s)
    I_avg = I_on * duty
    if I_avg <= 0:
        raise ValueError("Average current must be > 0.")
    ideal_time = Q_required / I_avg
    T = on_s + off_s
    cycles = math.ceil(ideal_time / T)
    rounded_time = cycles * T
    return ideal_time, rounded_time, I_avg, duty, cycles


def prc_time(Q_required, area_cm2, j_red, t_red, j_rev, t_rev, t_rest):
    """Time for pulsed-reverse current. Returns (cycles, total_time, Q_cycle, I_net)."""
    I_red = j_red * area_cm2 / 1000.0
    I_rev = j_rev * area_cm2 / 1000.0
    if I_red <= 0 or I_rev < 0:
        raise ValueError("Reduction current must be > 0 and reverse current must be >= 0.")
    if t_red <= 0 or t_rev < 0 or t_rest < 0:
        raise ValueError("Times must be non-negative and reduction time > 0.")

    Q_cycle = I_red * t_red - I_rev * t_rev
    if Q_cycle <= 0:
        raise ValueError("Net charge per cycle <= 0; cannot reach target SOC.")

    cycle_time = t_red + t_rev + t_rest
    cycles = math.ceil(Q_required / Q_cycle)
    total_time = cycles * cycle_time
    I_net = Q_cycle / cycle_time
    return cycles, total_time, Q_cycle, I_net


def format_time(seconds):
    """Return (seconds, minutes, hours)."""
    minutes = seconds / 60.0
    hours = minutes / 60.0
    return seconds, minutes, hours


def main():
    print("\nSOC Redox Mediator Time Calculator\n")

    name = input("Mediator name: ").strip() or "(unnamed)"
    conc_mM = get_float("Concentration (mM): ")
    volume_mL = get_float("Volume (mL): ")
    n = get_int("Electrons per molecule (n): ")
    target_soc = get_float("Target SOC (%): ", allow_zero=True)

    mode = input("Current mode (DC/PC/PRC): ").strip().upper()
    if mode not in {"DC", "PC", "PRC"}:
        raise ValueError("Current mode must be DC, PC, or PRC.")

    area = get_float("Electrode area (cm^2) [1.0]: ", default=1.0)
    fe = get_float("Faradaic efficiency (%) [100]: ", default=100.0, allow_zero=False)
    if fe <= 0 or fe > 100:
        raise ValueError("Faradaic efficiency must be in (0, 100].")

    initial_soc = get_float("Initial SOC (%) [0]: ", default=0.0, allow_zero=True)
    direction = input("Direction (reduction/oxidation) [reduction]: ").strip().lower() or "reduction"
    if direction not in {"reduction", "oxidation"}:
        raise ValueError("Direction must be 'reduction' or 'oxidation'.")

    # Validate SOC
    if not (0 <= initial_soc <= 100 and 0 <= target_soc <= 100):
        raise ValueError("SOC values must be between 0 and 100.")

    # Delta SOC
    if direction == "reduction":
        delta_soc = target_soc - initial_soc
    else:
        delta_soc = initial_soc - target_soc

    if delta_soc <= 0:
        print("\nDelta SOC <= 0. No charge required. Time = 0 s.")
        return

    # Compute total moles and charge
    moles_total = compute_moles(conc_mM, volume_mL)
    Q_required = compute_Q_required(moles_total, n, delta_soc, fe)

    print("\n--- Summary ---")
    print(f"Mediator: {name}")
    print(f"Total moles: {moles_total:.6f} mol")
    print(f"n (e-/molecule): {n}")
    print(f"Faradaic efficiency: {fe:.1f} %")
    print(f"Initial SOC: {initial_soc:.1f} %")
    print(f"Target SOC: {target_soc:.1f} %")
    print(f"Delta SOC: {delta_soc:.1f} %")
    print(f"Required charge: {Q_required:.2f} C")
    print(f"Mode: {mode}")

    if mode == "DC":
        j = get_float("DC current density (mA/cm^2): ")
        time_s, I_A = dc_time(Q_required, j, area)
        s, m, h = format_time(time_s)
        print(f"Current density: {j:.3f} mA/cm^2")
        print(f"Area: {area:.3f} cm^2")
        print(f"Current: {I_A*1000.0:.3f} mA")
        print(f"Time: {s:.2f} s ({m:.2f} min, {h:.2f} h)")

    elif mode == "PC":
        j = get_float("Pulse current density (mA/cm^2): ")
        on_s = get_float("Pulse on-time (s): ")
        off_s = get_float("Pulse off-time (s): ", allow_zero=True)
        ideal_time, rounded_time, I_avg, duty, cycles = pc_time(Q_required, j, area, on_s, off_s)
        s1, m1, h1 = format_time(ideal_time)
        s2, m2, h2 = format_time(rounded_time)
        print(f"Duty cycle: {duty:.3f}")
        print(f"I_avg: {I_avg*1000.0:.3f} mA")
        print(f"Ideal time: {s1:.2f} s ({m1:.2f} min, {h1:.2f} h)")
        print(f"Rounded time: {s2:.2f} s ({m2:.2f} min, {h2:.2f} h)")
        print(f"Cycles needed: {cycles}")

    elif mode == "PRC":
        j_red = get_float("Reduction current density (mA/cm^2): ")
        t_red = get_float("Reduction time (s): ")
        j_rev = get_float("Reverse current density (mA/cm^2): ", allow_zero=True)
        t_rev = get_float("Reverse time (s): ", allow_zero=True)
        t_rest = get_float("Rest time (s) [0]: ", default=0.0, allow_zero=True)
        cycles, total_time, Q_cycle, I_net = prc_time(Q_required, area, j_red, t_red, j_rev, t_rev, t_rest)
        s, m, h = format_time(total_time)
        eq_j = I_net * 1000.0 / area
        print(f"Q_cycle: {Q_cycle:.2f} C")
        print(f"Cycles needed: {cycles}")
        print(f"Total time: {s:.2f} s ({m:.2f} min, {h:.2f} h)")
        print(f"Net average current: {I_net*1000.0:.3f} mA")
        print(f"Equivalent net current density: {eq_j:.3f} mA/cm^2")

    print("---------------------\n")


if __name__ == "__main__":
    main()
