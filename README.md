# SOC_calculator

CLI + notebook tool to estimate time to target SOC for a redox mediator using Faraday’s law, under DC, pulse current (PC), and pulsed‑reverse current (PRC) modes.

## Files
- `Redox_calculator.py` — command‑line tool (standard library only)
- `SOC_calculator.ipynb` — Jupyter notebook version (interactive prompt)

## How to run (CLI)
```
python3 Redox_calculator.py
```

## How to run (Notebook)
Open `SOC_calculator.ipynb` in Jupyter and run the code cell. It will prompt for inputs.

## Inputs (required)
- Mediator name
- Concentration (mM)
- Volume (mL)
- Electrons per molecule (n)
- Target SOC (%)
- Current mode: DC / PC / PRC

## Optional inputs (defaults)
- Electrode area (cm²) — default 1.0
- Faradaic efficiency (%) — default 100
- Initial SOC (%) — default 0
- Direction: reduction / oxidation — default reduction

## Outputs
- Total moles
- Required charge (C)
- Time (s, min, h)
- Mode‑specific metrics (duty cycle, net current, etc.)

---
If you’d like enhancements (CSV export, batch mode, plots), open an issue or send a request.
