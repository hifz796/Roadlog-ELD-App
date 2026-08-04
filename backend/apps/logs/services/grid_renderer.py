"""
Renders a single Driver's Daily Log (one 24-hour grid) as a self-contained
SVG string, replicating the layout of the FMCSA paper log:
  - Off Duty / Sleeper Berth / Driving / On Duty (Not Driving) lanes
  - Midnight -> Noon -> Midnight hour axis with quarter-hour ticks
  - A continuous stepped duty-status line across the 24 hours
  - A Remarks list (time + location/event of each status change)
  - A 70-hour/8-day recap box
"""

STATUS_ROWS = [
    ("OFF_DUTY", "1. Off Duty"),
    ("SLEEPER_BERTH", "2. Sleeper Berth"),
    ("DRIVING", "3. Driving"),
    ("ON_DUTY_NOT_DRIVING", "4. On Duty (Not Driving)"),
]

COLORS = {
    "grid_line": "#1E4B8F",
    "grid_line_light": "#AFC9E8",
    "duty_line": "#0B1F3A",
    "text": "#0B1F3A",
    "text_muted": "#4C6488",
    "bg": "#FFFFFF",
    "band_bg": "#F3F7FC",
    "accent": "#5AA9E6",
}

W, H = 1240, 760
GRID_LEFT = 190
GRID_RIGHT = 1130
GRID_TOP = 210
ROW_H = 42
HOURS = 24
PX_PER_HOUR = (GRID_RIGHT - GRID_LEFT) / HOURS


def _x(hour: float) -> float:
    return GRID_LEFT + hour * PX_PER_HOUR


def _hour_label(h: int) -> str:
    if h == 0 or h == 24:
        return "Mid-\nnight"
    if h == 12:
        return "Noon"
    if h > 12:
        return str(h - 12)
    return str(h)


def _esc(s: str) -> str:
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def render_log_svg(day: dict, meta: dict) -> str:
    """
    day: one entry from hos_engine.day_split.split_into_days(), i.e.
        {date, segments:[{status,start_hour,end_hour,hours,label}], totals:{}, remarks:[], cycle_used_at_end}
    meta: {
        driver_name, carrier_name, main_office_address, truck_number,
        trailer_number, total_miles_today, co_driver, from_location,
        to_location, day_index, day_count, shipping_doc
    }
    """
    parts = []
    parts.append(
        f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" '
        f'font-family="Nunito, sans-serif" style="background:{COLORS["bg"]}">'
    )

    # ---- Header -----------------------------------------------------------
    date_obj = day["date"]
    parts.append(
        f'<text x="40" y="42" font-family="Geologica, sans-serif" font-size="26" '
        f'font-weight="700" fill="{COLORS["text"]}">Driver\'s Daily Log</text>'
    )
    parts.append(
        f'<text x="40" y="66" font-size="13" fill="{COLORS["text_muted"]}">'
        f'(24 hours) — Day {meta.get("day_index", 1)} of {meta.get("day_count", 1)}</text>'
    )
    parts.append(
        f'<text x="{W-40}" y="42" text-anchor="end" font-size="13" fill="{COLORS["text_muted"]}">'
        f'Original — File at home terminal · Duplicate — Driver retains 8 days</text>'
    )

    date_str = f'{date_obj.month:02d} / {date_obj.day:02d} / {date_obj.year}'
    parts.append(f'<text x="40" y="98" font-size="15" fill="{COLORS["text"]}">Date: '
                 f'<tspan font-weight="700">{_esc(date_str)}</tspan></text>')
    parts.append(
        f'<text x="330" y="98" font-size="15" fill="{COLORS["text"]}">Total Miles Driving Today: '
        f'<tspan font-weight="700">{meta.get("total_miles_today", 0):.0f}</tspan></text>'
    )
    parts.append(
        f'<text x="{W-40}" y="98" text-anchor="end" font-size="15" fill="{COLORS["text"]}">'
        f'Vehicle: <tspan font-weight="700">{_esc(meta.get("truck_number", "—"))} / {_esc(meta.get("trailer_number", "—"))}</tspan></text>'
    )

    parts.append(f'<text x="40" y="122" font-size="14" fill="{COLORS["text"]}">From: '
                 f'<tspan font-weight="600">{_esc(meta.get("from_location", "—"))}</tspan>'
                 f'&#160;&#160;&#160;To: <tspan font-weight="600">{_esc(meta.get("to_location", "—"))}</tspan></text>')

    parts.append(f'<text x="40" y="146" font-size="14" fill="{COLORS["text"]}">Carrier: '
                 f'<tspan font-weight="600">{_esc(meta.get("carrier_name", "—"))}</tspan></text>')
    parts.append(f'<text x="{W-40}" y="146" text-anchor="end" font-size="14" fill="{COLORS["text"]}">Driver: '
                 f'<tspan font-weight="600">{_esc(meta.get("driver_name", "—"))}</tspan></text>')
    parts.append(f'<text x="40" y="168" font-size="13" fill="{COLORS["text_muted"]}">'
                 f'{_esc(meta.get("main_office_address", ""))}</text>')

    # ---- Hour axis + grid ---------------------------------------------------
    top_axis_y = GRID_TOP - 8
    bottom_axis_y = GRID_TOP + ROW_H * 4 + 20
    for h in range(HOURS + 1):
        x = _x(h)
        major = h % 1 == 0
        parts.append(
            f'<line x1="{x:.1f}" y1="{GRID_TOP}" x2="{x:.1f}" y2="{GRID_TOP + ROW_H*4}" '
            f'stroke="{COLORS["grid_line"] if h % 6 == 0 else COLORS["grid_line_light"]}" '
            f'stroke-width="{1.4 if h % 6 == 0 else 0.7}"/>'
        )
        # quarter-hour ticks
        if h < HOURS:
            for q in (1, 2, 3):
                qx = _x(h + q / 4)
                parts.append(
                    f'<line x1="{qx:.1f}" y1="{GRID_TOP}" x2="{qx:.1f}" y2="{GRID_TOP+6}" '
                    f'stroke="{COLORS["grid_line_light"]}" stroke-width="0.6"/>'
                )
                parts.append(
                    f'<line x1="{qx:.1f}" y1="{GRID_TOP+ROW_H*4-6}" x2="{qx:.1f}" y2="{GRID_TOP+ROW_H*4}" '
                    f'stroke="{COLORS["grid_line_light"]}" stroke-width="0.6"/>'
                )
        label = _hour_label(h)
        for i, line in enumerate(label.split("\n")):
            parts.append(
                f'<text x="{x:.1f}" y="{top_axis_y - 14 + i*11:.1f}" text-anchor="middle" '
                f'font-size="10" fill="{COLORS["text_muted"]}">{line}</text>'
            )

    # row backgrounds + labels
    for i, (status_key, label) in enumerate(STATUS_ROWS):
        y = GRID_TOP + i * ROW_H
        if i % 2 == 0:
            parts.append(f'<rect x="{GRID_LEFT}" y="{y}" width="{GRID_RIGHT-GRID_LEFT}" height="{ROW_H}" fill="{COLORS["band_bg"]}"/>')
        parts.append(f'<line x1="{GRID_LEFT}" y1="{y}" x2="{GRID_RIGHT}" y2="{y}" stroke="{COLORS["grid_line"]}" stroke-width="1.2"/>')
        parts.append(
            f'<text x="{GRID_LEFT-10}" y="{y+ROW_H/2+4:.1f}" text-anchor="end" font-size="12.5" '
            f'font-weight="600" fill="{COLORS["text"]}">{_esc(label)}</text>'
        )
    bottom_y = GRID_TOP + ROW_H * 4
    parts.append(f'<line x1="{GRID_LEFT}" y1="{bottom_y}" x2="{GRID_RIGHT}" y2="{bottom_y}" stroke="{COLORS["grid_line"]}" stroke-width="1.4"/>')
    parts.append(f'<line x1="{GRID_LEFT}" y1="{GRID_TOP}" x2="{GRID_LEFT}" y2="{bottom_y}" stroke="{COLORS["grid_line"]}" stroke-width="1.4"/>')
    parts.append(f'<line x1="{GRID_RIGHT}" y1="{GRID_TOP}" x2="{GRID_RIGHT}" y2="{bottom_y}" stroke="{COLORS["grid_line"]}" stroke-width="1.4"/>')

    # ---- Stepped duty-status line -----------------------------------------
    row_index = {k: i for i, (k, _) in enumerate(STATUS_ROWS)}
    segments = sorted(day["segments"], key=lambda s: s["start_hour"])
    prev_x, prev_row_y = None, None
    for seg in segments:
        status = seg["status"]
        if status not in row_index:
            continue
        row_y = GRID_TOP + row_index[status] * ROW_H + ROW_H / 2
        x1, x2 = _x(seg["start_hour"]), _x(seg["end_hour"])
        if prev_x is not None and abs(x1 - prev_x) < 0.5 and prev_row_y != row_y:
            parts.append(f'<line x1="{x1:.1f}" y1="{prev_row_y:.1f}" x2="{x1:.1f}" y2="{row_y:.1f}" '
                         f'stroke="{COLORS["duty_line"]}" stroke-width="2.6"/>')
        parts.append(f'<line x1="{x1:.1f}" y1="{row_y:.1f}" x2="{x2:.1f}" y2="{row_y:.1f}" '
                     f'stroke="{COLORS["duty_line"]}" stroke-width="2.6" stroke-linecap="square"/>')
        prev_x, prev_row_y = x2, row_y

    # ---- Totals column ------------------------------------------------------
    parts.append(f'<text x="{GRID_RIGHT+8}" y="{GRID_TOP-14}" font-size="11" font-weight="700" fill="{COLORS["text"]}">Total</text>')
    parts.append(f'<text x="{GRID_RIGHT+8}" y="{GRID_TOP-3}" font-size="10" fill="{COLORS["text_muted"]}">Hours</text>')
    total_check = 0.0
    for i, (status_key, _) in enumerate(STATUS_ROWS):
        y = GRID_TOP + i * ROW_H + ROW_H/2 + 4
        val = day["totals"].get(status_key, 0.0)
        total_check += val
        parts.append(f'<text x="{GRID_RIGHT+8}" y="{y:.1f}" font-size="13" font-weight="700" fill="{COLORS["text"]}">{val:.2f}</text>')
    parts.append(f'<line x1="{GRID_RIGHT}" y1="{bottom_y+6}" x2="{W-40}" y2="{bottom_y+6}" stroke="{COLORS["grid_line"]}" stroke-width="1"/>')
    parts.append(f'<text x="{GRID_RIGHT+8}" y="{bottom_y+22}" font-size="12" font-weight="700" fill="{COLORS["accent"]}"> = {total_check:.2f} h</text>')

    # ---- Remarks ------------------------------------------------------------
    remarks_y = bottom_y + 50
    parts.append(f'<text x="40" y="{remarks_y}" font-family="Geologica, sans-serif" font-size="15" '
                 f'font-weight="700" fill="{COLORS["text"]}">Remarks</text>')
    parts.append(f'<line x1="40" y1="{remarks_y+8}" x2="{W-40}" y2="{remarks_y+8}" stroke="{COLORS["grid_line_light"]}" stroke-width="1"/>')

    ry = remarks_y + 28
    for rem in day.get("remarks", [])[:11]:
        parts.append(
            f'<circle cx="46" cy="{ry-4}" r="2.6" fill="{COLORS["accent"]}"/>'
            f'<text x="58" y="{ry}" font-size="12.5" fill="{COLORS["text"]}">'
            f'<tspan font-weight="700">{_esc(rem["time"])}</tspan> — {_esc(rem["label"])}</text>'
        )
        ry += 20

    # ---- Recap box (70-hr / 8-day) ------------------------------------------
    recap_x = 700
    recap_y = remarks_y
    cycle_used = day.get("cycle_used_at_end", 0.0)
    available_tomorrow = max(0.0, 70 - cycle_used)
    on_duty_today = day["totals"].get("DRIVING", 0) + day["totals"].get("ON_DUTY_NOT_DRIVING", 0)
    parts.append(f'<text x="{recap_x}" y="{recap_y}" font-family="Geologica, sans-serif" font-size="15" '
                 f'font-weight="700" fill="{COLORS["text"]}">Recap — 70-Hour / 8-Day Rule</text>')
    parts.append(f'<rect x="{recap_x}" y="{recap_y+16}" width="{W-40-recap_x}" height="120" rx="10" '
                 f'fill="{COLORS["band_bg"]}" stroke="{COLORS["grid_line_light"]}"/>')
    lines = [
        f"On-duty hours today (lines 3 + 4): {on_duty_today:.2f} h",
        f"Cumulative 70-hr/8-day on-duty used through today: {cycle_used:.2f} h",
        f"Hours available tomorrow (70 − used): {available_tomorrow:.2f} h",
        "* If 34 consecutive hours off duty are taken, the 70-hr/8-day total resets to 0.",
    ]
    for i, line in enumerate(lines):
        parts.append(f'<text x="{recap_x+16}" y="{recap_y+40+i*24}" font-size="12.5" '
                     f'fill="{COLORS["text"]}">{_esc(line)}</text>')

    parts.append(f'<text x="40" y="{H-16}" font-size="10.5" fill="{COLORS["text_muted"]}">'
                 f'Generated per 49 CFR §395 — property-carrying CMV, 70-hr/8-day cycle, no adverse driving conditions applied.</text>')

    parts.append("</svg>")
    return "".join(parts)
