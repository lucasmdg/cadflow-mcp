"""Engineering Simulators: Beam FEM diagrams (V/M/δ), Room Acoustics (Sabine RT60), Photovoltaic Yield.

Every simulator returns a JSON-serializable result dict and can optionally render a
Swiss-minimalist chart (PNG/SVG) using the same palettes as the CAD renderer.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from cadflow_mcp.models import RENDER_PALETTES, CalculationRecord, RenderThemeName
from cadflow_mcp.state import GLOBAL_STATE, CADFlowSessionState


def _style_axes(ax: Any, theme: RenderThemeName) -> None:
    pal = RENDER_PALETTES[theme]
    ax.set_facecolor(pal.background_hex)
    for spine in ax.spines.values():
        spine.set_color(pal.muted_hex)
        spine.set_linewidth(0.6)
    ax.tick_params(colors=pal.secondary_hex, labelsize=8, width=0.5)
    ax.grid(True, color=pal.grid_hex, linewidth=0.5)
    ax.xaxis.label.set_color(pal.secondary_hex)
    ax.yaxis.label.set_color(pal.secondary_hex)
    ax.title.set_color(pal.primary_stroke_hex)


def simulate_beam_fem(
    span_m: float = 8.0,
    udl_kn_m: float = 12.0,
    point_loads: list[tuple[float, float]] | None = None,
    support_type: str = "simply_supported",
    E_gpa: float = 210.0,
    I_cm4: float = 8356.0,
    n_elements: int = 80,
    render_path: str | Path | None = None,
    theme: RenderThemeName = "dark_blueprint",
    state: CADFlowSessionState | None = None,
) -> dict[str, Any]:
    """1D Euler-Bernoulli FEM beam solver returning shear V(x), moment M(x), and deflection δ(x)."""
    st = state or GLOBAL_STATE
    L = max(0.5, float(span_m))
    q = float(udl_kn_m) * 1000.0  # N/m
    EI = float(E_gpa) * 1e9 * float(I_cm4) * 1e-8  # N·m²
    ne = max(10, int(n_elements))
    nn = ne + 1
    le = L / ne
    xs = np.linspace(0.0, L, nn)

    K = np.zeros((2 * nn, 2 * nn))
    F = np.zeros(2 * nn)
    k_e = (EI / le**3) * np.array(
        [
            [12, 6 * le, -12, 6 * le],
            [6 * le, 4 * le**2, -6 * le, 2 * le**2],
            [-12, -6 * le, 12, -6 * le],
            [6 * le, 2 * le**2, -6 * le, 4 * le**2],
        ]
    )
    f_e = q * np.array([le / 2, le**2 / 12, le / 2, -(le**2) / 12])
    for e in range(ne):
        dofs = [2 * e, 2 * e + 1, 2 * e + 2, 2 * e + 3]
        K[np.ix_(dofs, dofs)] += k_e
        F[dofs] += f_e

    for pos, p_kn in point_loads or []:
        node = int(round(min(L, max(0.0, float(pos))) / le))
        F[2 * node] += float(p_kn) * 1000.0

    sup = support_type.lower().strip()
    if sup == "cantilever":
        fixed = [0, 1]
    elif sup == "fixed_fixed":
        fixed = [0, 1, 2 * (nn - 1), 2 * (nn - 1) + 1]
    else:
        sup = "simply_supported"
        fixed = [0, 2 * (nn - 1)]

    free = [d for d in range(2 * nn) if d not in fixed]
    u = np.zeros(2 * nn)
    u[free] = np.linalg.solve(K[np.ix_(free, free)], F[free])
    reactions = K @ u - F

    # Loads are assembled as positive magnitudes (gravity-down convention) -> deflection magnitudes
    defl_down = np.abs(u[0::2]) * 1000.0

    # Internal forces by equilibrium sweep from left support (sagging moment positive)
    V = np.zeros(nn)
    M = np.zeros(nn)
    r_left_v = -reactions[0]
    r_left_m = -reactions[1] if sup in ("cantilever", "fixed_fixed") else 0.0
    pl_sorted = sorted((float(p), float(v) * 1000.0) for p, v in (point_loads or []))
    for i, x in enumerate(xs):
        shear = r_left_v - q * x
        moment = r_left_v * x - q * x**2 / 2.0 - r_left_m
        for pos, pv in pl_sorted:
            if pos < x - 1e-9:
                shear -= pv
                moment -= pv * (x - pos)
        V[i] = shear / 1000.0
        M[i] = moment / 1000.0

    d_max = float(np.max(defl_down))
    x_dmax = float(xs[int(np.argmax(defl_down))])
    m_abs_idx = int(np.argmax(np.abs(M)))
    limit = (L * 1000.0) / (150.0 if sup == "cantilever" else 300.0)
    compliant = d_max <= limit

    res: dict[str, Any] = {
        "support_type": sup,
        "span_m": L,
        "udl_kn_m": udl_kn_m,
        "point_loads": point_loads or [],
        "elements": ne,
        "max_shear_kn": round(float(np.max(np.abs(V))), 3),
        "max_moment_knm": round(float(abs(M[m_abs_idx])), 3),
        "x_at_max_moment_m": round(float(xs[m_abs_idx]), 3),
        "max_deflection_mm": round(d_max, 3),
        "x_at_max_deflection_m": round(x_dmax, 3),
        "deflection_limit_mm": round(limit, 3),
        "sls_compliant": compliant,
        "chart_path": None,
    }

    if render_path:
        pal = RENDER_PALETTES[theme]
        fig, axes = plt.subplots(3, 1, figsize=(11, 8.2), dpi=220, sharex=True)
        fig.patch.set_facecolor(pal.background_hex)
        series = [
            (V, "Shear V(x) [kN]", pal.accent_hex),
            (-M, "Bending Moment M(x) [kN·m]", pal.alert_hex),
            (-defl_down, "Deflection δ(x) [mm]", pal.primary_stroke_hex),
        ]
        for ax, (data, title, color) in zip(axes, series, strict=True):
            _style_axes(ax, theme)
            ax.plot(xs, data, color=color, linewidth=1.4)
            ax.fill_between(xs, 0, data, color=color, alpha=0.12)
            ax.axhline(0, color=pal.muted_hex, linewidth=0.7)
            ax.set_title(title, loc="left", fontsize=10, color=pal.primary_stroke_hex)
        axes[1].annotate(
            f"Mmax = {res['max_moment_knm']:.2f} kN·m",
            xy=(xs[m_abs_idx], -M[m_abs_idx]),
            xytext=(8, 8),
            textcoords="offset points",
            color=pal.alert_hex,
            fontsize=8,
        )
        axes[2].axhline(-limit, color=pal.alert_hex, linewidth=0.8, linestyle="--")
        axes[2].annotate(
            f"δmax = {d_max:.2f} mm  ·  limit L/{150 if sup == 'cantilever' else 300} = {limit:.1f} mm  ·  {'OK' if compliant else 'FAIL'}",
            xy=(x_dmax, -d_max),
            xytext=(8, -14),
            textcoords="offset points",
            color=pal.primary_stroke_hex,
            fontsize=8,
        )
        axes[2].set_xlabel("x [m]")
        fig.suptitle(
            f"CADFLOW FEM BEAM // {sup.upper()} · L={L:.2f} m · q={udl_kn_m:.1f} kN/m · EI={EI/1e6:.1f} MN·m²",
            color=pal.primary_stroke_hex,
            fontsize=11,
            x=0.02,
            ha="left",
        )
        fig.tight_layout(rect=(0, 0, 1, 0.96))
        out = Path(render_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out, facecolor=pal.background_hex)
        plt.close(fig)
        res["chart_path"] = str(out)

    st.record_calculation(
        CalculationRecord(
            category="structural",
            title="Simulación FEM de Viga",
            kpi_label="FEM δmax / Mmax",
            kpi_value=f"{d_max:.2f} mm · {res['max_moment_knm']:.1f} kN·m",
            compliant=compliant,
            alerts=[] if compliant else [f"FEM: flecha {d_max:.2f} mm supera el límite {limit:.1f} mm."],
            data=res,
        )
    )
    return res


ABSORPTION_COEFFS_500HZ: dict[str, float] = {
    "concrete": 0.02,
    "plaster": 0.05,
    "glass": 0.04,
    "wood_panel": 0.12,
    "carpet": 0.30,
    "acoustic_panel": 0.85,
    "acoustic_ceiling": 0.70,
    "audience_seated": 0.80,
}

RT60_TARGETS: dict[str, tuple[float, float]] = {
    "classroom": (0.4, 0.7),
    "office": (0.4, 0.8),
    "meeting_room": (0.4, 0.6),
    "auditorium": (0.9, 1.4),
    "concert_hall": (1.6, 2.2),
    "restaurant": (0.6, 1.0),
}


def calc_room_acoustics(
    length_m: float,
    width_m: float,
    height_m: float,
    floor_material: str = "wood_panel",
    wall_material: str = "plaster",
    ceiling_material: str = "acoustic_ceiling",
    room_use: str = "classroom",
    state: CADFlowSessionState | None = None,
) -> dict[str, Any]:
    """Compute Sabine & Eyring reverberation time RT60 (500 Hz) and recommend acoustic treatment."""
    st = state or GLOBAL_STATE
    L, W, H = max(1.0, length_m), max(1.0, width_m), max(1.0, height_m)
    vol = L * W * H
    s_floor = L * W
    s_ceiling = L * W
    s_walls = 2.0 * (L + W) * H
    a_floor = ABSORPTION_COEFFS_500HZ.get(floor_material, 0.1)
    a_wall = ABSORPTION_COEFFS_500HZ.get(wall_material, 0.05)
    a_ceil = ABSORPTION_COEFFS_500HZ.get(ceiling_material, 0.5)
    A = s_floor * a_floor + s_ceiling * a_ceil + s_walls * a_wall
    s_total = s_floor + s_ceiling + s_walls
    alpha_mean = A / s_total
    rt_sabine = 0.161 * vol / max(A, 1e-6)
    rt_eyring = 0.161 * vol / max(-s_total * math.log(max(1e-6, 1.0 - alpha_mean)), 1e-6)
    lo, hi = RT60_TARGETS.get(room_use, (0.5, 0.8))
    compliant = lo <= rt_sabine <= hi

    extra_panel_m2 = 0.0
    if rt_sabine > hi:
        a_needed = 0.161 * vol / hi
        extra_panel_m2 = max(0.0, (a_needed - A) / (ABSORPTION_COEFFS_500HZ["acoustic_panel"] - a_wall))

    res = {
        "volume_m3": round(vol, 2),
        "total_surface_m2": round(s_total, 2),
        "equivalent_absorption_A_m2": round(A, 2),
        "mean_absorption_coeff": round(alpha_mean, 3),
        "rt60_sabine_s": round(rt_sabine, 2),
        "rt60_eyring_s": round(rt_eyring, 2),
        "target_range_s": [lo, hi],
        "room_use": room_use,
        "acoustic_compliant": compliant,
        "recommended_extra_absorber_m2": round(extra_panel_m2, 1),
    }
    st.record_calculation(
        CalculationRecord(
            category="acoustics",
            title="Acústica de Sala (RT60)",
            kpi_label="RT60 Sabine (500 Hz)",
            kpi_value=f"{rt_sabine:.2f} s",
            compliant=compliant,
            alerts=[] if compliant else [f"RT60 {rt_sabine:.2f}s fuera del rango {lo}-{hi}s para {room_use}."],
            data=res,
        )
    )
    return res


def calc_solar_pv_yield(
    roof_area_m2: float,
    latitude_deg: float = 40.4,
    tilt_deg: float = 30.0,
    azimuth_deg: float = 180.0,
    panel_wp: float = 450.0,
    panel_area_m2: float = 2.0,
    performance_ratio: float = 0.80,
    annual_ghi_kwh_m2: float | None = None,
    render_path: str | Path | None = None,
    theme: RenderThemeName = "dark_blueprint",
    state: CADFlowSessionState | None = None,
) -> dict[str, Any]:
    """Estimate PV array size and monthly/annual yield with a simple tilt/azimuth transposition model."""
    st = state or GLOBAL_STATE
    lat = float(latitude_deg)
    ghi = annual_ghi_kwh_m2 if annual_ghi_kwh_m2 else max(900.0, 2100.0 - 18.0 * abs(lat))
    n_panels = max(1, int((roof_area_m2 * 0.85) // panel_area_m2))
    kwp = n_panels * panel_wp / 1000.0

    optimal_tilt = abs(lat) * 0.76 + 3.1
    tilt_factor = 1.0 + 0.12 * math.cos(math.radians(tilt_deg - optimal_tilt)) - 0.12 * abs(tilt_deg - optimal_tilt) / 90.0
    az_dev = abs(((azimuth_deg - (180.0 if lat >= 0 else 0.0)) + 180.0) % 360.0 - 180.0)
    az_factor = max(0.55, 1.0 - 0.0035 * az_dev - 0.00002 * az_dev**2)
    poa_annual = ghi * tilt_factor * az_factor

    month_weights = np.array([0.045, 0.058, 0.083, 0.095, 0.112, 0.118, 0.123, 0.110, 0.089, 0.069, 0.052, 0.046])
    if lat < 0:
        month_weights = np.roll(month_weights, 6)
    month_weights = month_weights / month_weights.sum()
    annual_kwh = kwp * poa_annual * performance_ratio
    monthly = (annual_kwh * month_weights).round(1)

    res: dict[str, Any] = {
        "panels": n_panels,
        "installed_kwp": round(kwp, 2),
        "optimal_tilt_deg": round(optimal_tilt, 1),
        "poa_irradiation_kwh_m2": round(poa_annual, 1),
        "annual_yield_kwh": round(float(annual_kwh), 0),
        "specific_yield_kwh_kwp": round(float(annual_kwh / kwp), 0),
        "monthly_kwh": monthly.tolist(),
        "co2_avoided_t_year": round(float(annual_kwh) * 0.00025, 2),
        "chart_path": None,
    }

    if render_path:
        pal = RENDER_PALETTES[theme]
        fig, ax = plt.subplots(figsize=(11, 4.8), dpi=220)
        fig.patch.set_facecolor(pal.background_hex)
        _style_axes(ax, theme)
        months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
        bars = ax.bar(months, monthly, color=pal.accent_hex, width=0.62, edgecolor=pal.accent_hex, linewidth=0.6)
        peak = int(np.argmax(monthly))
        bars[peak].set_color(pal.alert_hex)
        for b, v in zip(bars, monthly, strict=True):
            ax.text(b.get_x() + b.get_width() / 2, v * 1.01, f"{v:.0f}", ha="center", va="bottom", color=pal.secondary_hex, fontsize=7)
        ax.set_ylabel("kWh / month")
        ax.set_title(
            f"CADFLOW PV YIELD // {n_panels} × {panel_wp:.0f} Wp = {kwp:.1f} kWp · tilt {tilt_deg:.0f}° · az {azimuth_deg:.0f}° · {annual_kwh:,.0f} kWh/yr",
            loc="left",
            fontsize=10,
            color=pal.primary_stroke_hex,
        )
        fig.tight_layout()
        out = Path(render_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out, facecolor=pal.background_hex)
        plt.close(fig)
        res["chart_path"] = str(out)

    st.record_calculation(
        CalculationRecord(
            category="solar",
            title="Producción Fotovoltaica",
            kpi_label="Producción anual FV",
            kpi_value=f"{annual_kwh:,.0f} kWh · {kwp:.1f} kWp",
            compliant=True,
            data=res,
        )
    )
    return res
