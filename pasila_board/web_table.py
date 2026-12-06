"""Streamlit-taulun data ja riviväritys. Ei käynnistä Streamlit-palvelinta."""

from __future__ import annotations

import base64
import html
from pathlib import Path

import pandas as pd

from datetime import datetime

from pasila_board.display import (
    MISSING_TRACK,
    format_destination,
    format_leave_home,
    format_scheduled,
)
from pasila_board.processing import (
    Departure,
    leave_home_deadline,
    missed_leave_home,
)

CANCELLED_STYLE = "background-color: rgba(74, 16, 16, 0.25); color: #ff8a80"
DELAYED_STYLE = "background-color: rgba(107, 21, 21, 0.25); color: #ff6b6b"
MISSED_STYLE = "background-color: rgba(255, 255, 255, 0.08);"
LEAVE_HOME_COLUMN = "Lähde viimeistään"
_HSL_LOGO_PATH = Path(__file__).resolve().parent.parent / "docs" / "Hsl-logo.png"


def _hsl_logo_src() -> str:
    if not _HSL_LOGO_PATH.is_file():
        return ""
    encoded = base64.b64encode(_HSL_LOGO_PATH.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


_HSL_LOGO_SRC = _hsl_logo_src()


def departures_frame(
    departures: list[Departure],
    *,
    travel_seconds: int | None = None,
    buffer_minutes: int = 3,
    now: datetime | None = None,
) -> pd.DataFrame:
    """Muunna lähdöt taulukoksi, jossa apusarakkeet väritystä varten."""
    rows = []
    for item in departures:
        row: dict = {
            "Linja": item.line_id or "—",
            "Määränpää": format_destination(item),
            "Lähtö": format_scheduled(item),
            "Raide": item.track or MISSING_TRACK,
            "_cancelled": item.cancelled,
            "_delayed": item.is_delayed,
            "_missed": False,
        }
        if travel_seconds is not None and now is not None:
            deadline = leave_home_deadline(
                item,
                travel_seconds=travel_seconds,
                buffer_minutes=buffer_minutes,
            )
            missed = (not item.cancelled) and missed_leave_home(deadline, now)
            row[LEAVE_HOME_COLUMN] = format_leave_home(
                None if missed else deadline,
                cancelled=item.cancelled,
            )
            row["_missed"] = missed
        rows.append(row)
    return pd.DataFrame(rows)


VISIBLE_COLUMNS = ["Linja", "Määränpää", "Lähtö", "Raide"]
_ROW_LINE = "box-shadow: inset 0 -1px 0 rgba(255, 255, 255, 0.25);"
_HEADER_LINE = "box-shadow: inset 0 -1px 0 rgba(255, 255, 255, 0.7);"
_COLUMN_CLASS = {
    "Linja": "col-linja",
    "Määränpää": "col-dest",
    "Lähtö": "col-lahto",
    "Raide": "col-raide",
    LEAVE_HOME_COLUMN: "col-leave",
}
_TABLE_CSS = """
.pasila-table-wrap{width:100%;height:auto;max-height:none;
overflow:visible;padding:0;margin-bottom:0.5rem;box-sizing:border-box;}
table.pasila-departures{width:100%;height:auto;border-collapse:collapse;border:0;
table-layout:fixed;font-size:clamp(0.92rem,1.85vh,1.28rem);}
table.pasila-departures th,table.pasila-departures td{border:0;
padding:clamp(0.48rem,1.7vh,0.95rem) 0.55rem;line-height:1.5;
min-height:2.4em;}
table.pasila-departures .col-linja{width:6.8rem;text-align:left;white-space:nowrap;
padding-left:0.35rem;}
table.pasila-departures .linja-with-logo{display:inline-flex;align-items:center;
justify-content:flex-start;gap:0.3rem;vertical-align:middle;}
table.pasila-departures .hsl-logo{height:1.15em;width:auto;display:block;flex-shrink:0;}
table.pasila-departures .col-dest{text-align:left;}
table.pasila-departures .col-lahto{width:6.8rem;text-align:right;white-space:nowrap;}
table.pasila-departures .col-raide{width:4.2rem;text-align:center;white-space:nowrap;}
table.pasila-departures .col-leave{width:8.8rem;text-align:right;white-space:nowrap;
padding-left:0.6rem;}
table.pasila-departures th:last-child,table.pasila-departures td:last-child{
padding-right:0.35rem;}
@media (max-width:700px){
.pasila-table-wrap{height:auto!important;max-height:none!important;overflow:visible!important;}
table.pasila-departures{table-layout:auto;font-size:0.82rem;}
table.pasila-departures th,table.pasila-departures td{
padding:0.42rem 0.28rem;min-height:0;}
table.pasila-departures .col-dest{white-space:normal;}
table.pasila-departures .col-linja{width:auto;padding-left:0.15rem;}
table.pasila-departures .col-lahto{width:auto;}
table.pasila-departures .col-raide{width:auto;}
table.pasila-departures .col-leave{width:auto;white-space:normal;padding-left:0.35rem;}
}
"""


def departures_table_html(frame: pd.DataFrame) -> str:
    """HTML-taulu, jossa vaakaviivat ovat solujen varjossa (Streamlit ei nollaa niitä)."""
    visible_names = _visible_column_names(frame)
    cancelled = frame["_cancelled"].to_list()
    delayed = frame["_delayed"].to_list()
    missed = (
        frame["_missed"].to_list()
        if "_missed" in frame.columns
        else [False] * len(frame)
    )
    fills = [
        _row_fill(cancelled[index], missed[index], delayed[index])
        for index in range(len(frame))
    ]
    return _html_table(frame, visible_names, row_fills=fills)


def _html_table(
    frame: pd.DataFrame,
    columns: list[str],
    *,
    row_fills: list[str] | None = None,
) -> str:
    header_cells = "".join(
        f'<th class="{_column_class(name)}" style="{_HEADER_LINE}font-weight:600">'
        f"{html.escape(name)}</th>"
        for name in columns
    )
    body_rows = []
    for index, row in frame.iterrows():
        row_index = int(index)
        fill = row_fills[row_index] if row_fills else ""
        cells = "".join(
            f'<td class="{_column_class(name)}" style="{_ROW_LINE}{fill}">'
            f"{_cell_html(name, row[name])}</td>"
            for name in columns
        )
        body_rows.append(f"<tr>{cells}</tr>")
    body = "".join(body_rows)
    return (
        f"<style>{_TABLE_CSS}</style>"
        '<div class="pasila-table-wrap">'
        '<table class="pasila-departures">'
        f"<thead><tr>{header_cells}</tr></thead>"
        f"<tbody>{body}</tbody>"
        "</table></div>"
    )


def _column_class(name: str) -> str:
    return _COLUMN_CLASS.get(name, "col-dest")


def _cell_html(name: str, value: object) -> str:
    text = html.escape(str(value))
    if name != "Linja" or not _HSL_LOGO_SRC:
        return text
    return (
        '<span class="linja-with-logo">'
        f'<img class="hsl-logo" src="{_HSL_LOGO_SRC}" alt="" />'
        f"{text}</span>"
    )


def _visible_column_names(frame: pd.DataFrame) -> list[str]:
    names = list(VISIBLE_COLUMNS)
    if LEAVE_HOME_COLUMN in frame.columns:
        names.append(LEAVE_HOME_COLUMN)
    return names


def _row_fill(cancelled: bool, missed: bool, delayed: bool) -> str:
    if cancelled:
        return f"{CANCELLED_STYLE};"
    if missed:
        return f"{MISSED_STYLE};"
    if delayed:
        return f"{DELAYED_STYLE};"
    return ""
