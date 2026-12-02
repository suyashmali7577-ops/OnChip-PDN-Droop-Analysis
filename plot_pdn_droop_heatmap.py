import re
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

# 1. Path to your LTspice RAW file (update if saved elsewhere)
raw_path = Path("pdn_droop.raw")

# Stepped values matching your LTspice .step directives
c_dec_values = [0.5e-9, 2e-9, 5e-9, 10e-9]
c_dec_labels = ["0.5n", "2n", "5n", "10n"]

r_damp_values = [0.01, 0.1, 0.5]
r_damp_labels = ["0.01", "0.1", "0.5"]

vdd_nom = 1.0  # Nominal 1.0 V rail
target_node = "V(n002)"  # Change to V(n004) or V(vdd_die) if needed


def parse_ltspice_raw(file_path: Path):
  """Parses ASCII or binary LTspice .raw files (UTF-8 or UTF-16LE headers)."""
  raw_bytes = file_path.read_bytes()

  if b"B\x00i\x00n\x00a\x00r\x00y\x00:" in raw_bytes:
    marker_idx = raw_bytes.find(b"B\x00i\x00n\x00a\x00r\x00y\x00:")
    line_end = raw_bytes.find(b"\r\x00\n\x00", marker_idx)
    if line_end != -1:
      header_text = raw_bytes[:marker_idx].decode("utf-16le", errors="ignore")
      payload = raw_bytes[line_end + 4 :]
      mode = "binary"
    else:
      line_end = raw_bytes.find(b"\n\x00", marker_idx)
      header_text = raw_bytes[:marker_idx].decode("utf-16le", errors="ignore")
      payload = raw_bytes[line_end + 2 :]
      mode = "binary"
  else:
    bin_match = re.search(rb"Binary:\s*\r?\n", raw_bytes)
    val_match = re.search(rb"Values:\s*\r?\n", raw_bytes)

    if bin_match:
      header_text = raw_bytes[: bin_match.start()].decode(
          "utf-8", errors="ignore"
      )
      payload = raw_bytes[bin_match.end() :]
      mode = "binary"
    elif val_match:
      header_text = raw_bytes[: val_match.start()].decode(
          "utf-8", errors="ignore"
      )
      payload = raw_bytes[val_match.end() :]
      mode = "ascii"
    else:
      raise ValueError(
          f"Could not find Binary: or Values: marker in {file_path.name}. "
          f"First 120 bytes: {raw_bytes[:120]!r}"
      )

  num_vars_match = re.search(r"No\. Variables:\s*(\d+)", header_text)
  num_points_match = re.search(r"No\. Points:\s*(\d+)", header_text)
  if not num_vars_match or not num_points_match:
    raise ValueError("Missing No. Variables or No. Points in .raw header.")

  num_vars = int(num_vars_match.group(1))
  num_points = int(num_points_match.group(1))

  var_names = []
  in_vars = False
  for line in header_text.splitlines():
    if line.strip().startswith("Variables:"):
      in_vars = True
      continue
    if in_vars:
      parts = line.strip().split()
      if len(parts) >= 3 and parts[0].isdigit():
        var_names.append(parts[1])
      elif line.strip() == "":
        break

  if mode == "binary":
    dtype_fields = []
    for idx, name in enumerate(var_names):
      fmt = "<f8" if idx == 0 else "<f4"
      dtype_fields.append((name, fmt))
    rec_dtype = np.dtype(dtype_fields)
    data = np.frombuffer(payload, dtype=rec_dtype, count=num_points)
    return data
  else:
    rows = np.zeros((num_points, num_vars), dtype=np.float64)
    tokens = payload.decode("utf-8", errors="ignore").split()
    ptr = 0
    for p in range(num_points):
      if ptr < len(tokens) and tokens[ptr].isdigit() and int(tokens[ptr]) == p:
        ptr += 1
      for v in range(num_vars):
        rows[p, v] = float(tokens[ptr])
        ptr += 1
    out = np.zeros(num_points, dtype=[(name, "<f8") for name in var_names])
    for idx, name in enumerate(var_names):
      out[name] = rows[:, idx]
    return out


def compute_droop_grid(data, node_name: str):
  """Computes max voltage droop (in mV) for each (R_damp, C_dec) step."""
  matched_col = None
  for col in data.dtype.names:
    if col.lower() == node_name.lower():
      matched_col = col
      break
  if matched_col is None:
    raise KeyError(
        f"Node '{node_name}' not found in .raw variables: {data.dtype.names}"
    )

  time_arr = data[data.dtype.names[0]]
  volt_arr = data[matched_col]

  step_starts = [0]
  for i in range(1, len(time_arr)):
    if time_arr[i] < time_arr[i - 1] - 1e-15:
      step_starts.append(i)
  step_starts.append(len(time_arr))

  num_steps = len(step_starts) - 1
  expected_steps = len(c_dec_values) * len(r_damp_values)
  if num_steps != expected_steps:
    print(
        f"Warning: Found {num_steps} steps in .raw file, expected"
        f" {expected_steps}."
    )

  droop_mv = np.zeros((len(r_damp_values), len(c_dec_values)), dtype=np.float64)

  step_idx = 0
  for c_idx in range(len(c_dec_values)):
    for r_idx in range(len(r_damp_values)):
      if step_idx < num_steps:
        s_start = step_starts[step_idx]
        s_end = step_starts[step_idx + 1]
        v_seg = volt_arr[s_start:s_end]
        v_min = np.min(v_seg)
        droop_mv[r_idx, c_idx] = (vdd_nom - v_min) * 1000.0
      else:
        droop_mv[r_idx, c_idx] = np.nan
      step_idx += 1

  return droop_mv


def plot_heatmap(droop_mv: np.ndarray, out_png: Path):
  plt.rcParams.update({"font.size": 10})
  fig, ax = plt.subplots(figsize=(9.2, 5.6), dpi=200)

  im = ax.imshow(droop_mv, cmap="YlOrRd", aspect="auto", origin="lower")

  ax.set_xticks(np.arange(len(c_dec_labels)))
  ax.set_xticklabels(c_dec_labels, fontsize=10)
  ax.set_yticks(np.arange(len(r_damp_labels)))
  ax.set_yticklabels(r_damp_labels, fontsize=10)

  ax.set_xlabel("Decoupling Capacitance C_dec", fontsize=11, labelpad=8)
  ax.set_ylabel("Damping Resistance R_damp (Ω)", fontsize=11, labelpad=8)
  ax.set_title(
      f"Max PDN Voltage Droop (mV) at {target_node} (Vdd = {vdd_nom:.1f} V)",
      fontsize=12,
      pad=12,
  )

  median_val = np.nanmedian(droop_mv)
  for r in range(droop_mv.shape[0]):
    for c in range(droop_mv.shape[1]):
      val = droop_mv[r, c]
      if not np.isnan(val):
        text_color = "white" if val > median_val else "black"
        ax.text(
            c,
            r,
            f"{val:.1f} mV",
            ha="center",
            va="center",
            color=text_color,
            fontsize=10,
            fontweight="bold",
        )

  cbar = fig.colorbar(im, ax=ax, pad=0.03)
  cbar.set_label("Max Voltage Droop (mV)", fontsize=10)

  fig.subplots_adjust(left=0.12, right=0.94, top=0.88, bottom=0.14)
  plt.savefig(out_png, dpi=300, bbox_inches="tight", pad_inches=0.15)
  plt.show()
  print(f"Saved heatmap to {out_png.resolve()}")


if __name__ == "__main__":
  raw_data = parse_ltspice_raw(raw_path)
  grid_mv = compute_droop_grid(raw_data, target_node)
  plot_heatmap(grid_mv, Path("pdn_droop_heatmap.png"))