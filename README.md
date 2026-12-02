# OnChip-PDN-Droop-Analysis

Transient simulation and parametric analysis of on-chip Power Delivery Network (PDN) voltage droop under dynamic load current steps using LTspice and Python.

## Overview

In high-speed VLSI circuits, rapid switching activity draws large transient current spikes ($\Delta I / \Delta t$) through parasitic package and die inductances ($L$) and resistances ($R$). This causes sudden supply rail dips—known as **IR drop** and **$L \cdot di/dt$ inductive droop**—which can degrade timing margins and cause functional failures.

This repository models an on-chip PDN test bench in LTspice to evaluate transient rail droop across varying decoupling capacitance and load conditions, paired with Python visualization of the resulting droop heatmap.

## Repository Files

| File | Description |
| :--- | :--- |
| `pdn_droop.asc` | LTspice schematic source file containing the PDN RLC model, pulsed load source, `.step` parameter sweeps, and `.meas` directives. |
| `plot_pdn_droop_heatmap.py` | Python script used to parse simulation sweep metrics and generate the 2D droop heatmap. |
| `pdn_droop_waveforms.png` | Transient voltage waveform plot illustrating rail droop and recovery across stepped parameter runs. |
| `pdn_droop_heatmap.png` | Heatmap visualizing peak voltage droop across swept PDN design parameters. |
| `summary.txt` | Text summary of key simulation parameters and extracted voltage droop measurements. |

## Simulation Results

### Transient Voltage Droop Waveforms
![PDN Droop Waveforms](pdn_droop_waveforms.png)

### Parameter Sweep Droop Heatmap
![PDN Droop Heatmap](pdn_droop_heatmap.png)

## How to Run

1. **Circuit Simulation (LTspice):**
   - Open `pdn_droop.asc` in LTspice.
   - Run the transient simulation (**Simulate → Run**).
   - View `.meas` droop results in the SPICE Error Log (**View → SPICE Error Log**).

2. **Heatmap Generation (Python):**
   - Ensure `matplotlib` and `numpy` (or `pandas`, depending on your environment) are installed:
     ```bash
     pip install numpy matplotlib
     ```
   - Run the plotting script:
     ```bash
     python plot_pdn_droop_heatmap.py
     ```
