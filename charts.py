import math
import tkinter as tk

from models import format_inr

PALETTE = [
    "#3b82f6",
    "#ef4444",
    "#10b981",
    "#f59e0b",
    "#8b5cf6",
    "#ec4899",
    "#06b6d4",
    "#64748b",
]


def draw_bar_chart(canvas: tk.Canvas, data: list[tuple[str, float]], title: str = "") -> None:
    """Draw a horizontal bar chart of category totals onto a Tkinter Canvas."""
    canvas.delete("all")
    width = max(canvas.winfo_width(), 360)
    height = max(canvas.winfo_height(), 240)

    if title:
        canvas.create_text(
            16, 16, anchor="nw", text=title, font=("TkDefaultFont", 11, "bold"), fill="#1f2937"
        )

    if not data:
        canvas.create_text(
            width / 2,
            height / 2,
            text="No expense data for this period",
            fill="#6b7280",
            font=("TkDefaultFont", 10),
        )
        return

    top_pad = 44
    bottom_pad = 16
    left_pad = 115
    right_pad = 90
    usable_h = max(height - top_pad - bottom_pad, 60)
    usable_w = max(width - left_pad - right_pad, 80)

    max_val = max(val for _, val in data) or 1.0
    row_h = min(34, usable_h / len(data))
    bar_h = max(12, row_h * 0.6)

    for idx, (label, value) in enumerate(data):
        y_center = top_pad + idx * row_h + row_h / 2
        y0 = y_center - bar_h / 2
        y1 = y_center + bar_h / 2
        bar_w = (value / max_val) * usable_w
        color = PALETTE[idx % len(PALETTE)]

        canvas.create_text(
            left_pad - 8,
            y_center,
            anchor="e",
            text=label[:14],
            font=("TkDefaultFont", 9),
            fill="#374151",
        )
        canvas.create_rectangle(
            left_pad, y0, left_pad + max(bar_w, 2), y1, fill=color, outline=""
        )
        canvas.create_text(
            left_pad + bar_w + 6,
            y_center,
            anchor="w",
            text=format_inr(value),
            font=("TkDefaultFont", 9),
            fill="#111827",
        )


def draw_pie_chart(canvas: tk.Canvas, data: list[tuple[str, float]], title: str = "") -> None:
    """Draw a pie chart with a right-hand legend onto a Tkinter Canvas."""
    canvas.delete("all")
    width = max(canvas.winfo_width(), 360)
    height = max(canvas.winfo_height(), 240)

    if title:
        canvas.create_text(
            16, 16, anchor="nw", text=title, font=("TkDefaultFont", 11, "bold"), fill="#1f2937"
        )

    total = sum(val for _, val in data)
    if not data or total <= 0:
        canvas.create_text(
            width / 2,
            height / 2,
            text="No expense data for this period",
            fill="#6b7280",
            font=("TkDefaultFont", 10),
        )
        return

    diameter = min(width * 0.45, height - 64)
    diameter = max(diameter, 90)
    cx = 24 + diameter / 2
    cy = 44 + (height - 56) / 2
    x0, y0 = cx - diameter / 2, cy - diameter / 2
    x1, y1 = cx + diameter / 2, cy + diameter / 2

    start_angle = 90.0
    for idx, (label, value) in enumerate(data):
        extent = -(value / total) * 360.0
        color = PALETTE[idx % len(PALETTE)]
        if len(data) == 1:
            canvas.create_oval(x0, y0, x1, y1, fill=color, outline="#ffffff", width=1.5)
        else:
            canvas.create_arc(
                x0,
                y0,
                x1,
                y1,
                start=start_angle,
                extent=extent,
                fill=color,
                outline="#ffffff",
                width=1.5,
            )
        start_angle += extent

    # Legend on the right
    legend_x = x1 + 24
    legend_y = 48
    for idx, (label, value) in enumerate(data[:8]):
        pct = (value / total) * 100
        color = PALETTE[idx % len(PALETTE)]
        y = legend_y + idx * 22
        if y + 14 > height:
            break
        canvas.create_rectangle(legend_x, y, legend_x + 12, y + 12, fill=color, outline="")
        canvas.create_text(
            legend_x + 18,
            y + 6,
            anchor="w",
            text=f"{label}: {pct:.1f}% ({format_inr(value)})",
            font=("TkDefaultFont", 9),
            fill="#374151",
        )
