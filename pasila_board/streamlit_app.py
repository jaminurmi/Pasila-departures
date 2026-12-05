"""Streamlit-näkymä: Pasilan automaattisesti päivittyvä lähtötaulu."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st

from pasila_board.board import load_departure_board
from pasila_board.client import DigitrafficClient, DigitrafficError
from pasila_board.config import SETTINGS
from pasila_board.layout import (
    apply_page_chrome,
    render_direction_filter,
    render_top_bar,
)
from pasila_board.stations import StationDirectory
from pasila_board.storage import DepartureStore, UserProfile
from pasila_board.travel import DigitransitClient, TravelError, resolve_travel_seconds
from pasila_board.web_table import departures_frame, departures_table_html


@st.cache_resource
def _client() -> DigitrafficClient:
    return DigitrafficClient(SETTINGS)


@st.cache_resource
def _stations(display_key: str) -> StationDirectory:
    return StationDirectory(_client(), SETTINGS.station_display_names)


def _station_directory() -> StationDirectory:
    display_key = "|".join(
        f"{code}:{name}"
        for code, name in sorted(SETTINGS.station_display_names.items())
    )
    return _stations(display_key)


@st.cache_resource
def _store(schema_version: int = 4) -> DepartureStore:
    return DepartureStore(SETTINGS.database_path)


@st.cache_resource
def _travel_client() -> DigitransitClient:
    return DigitransitClient(SETTINGS)


def main() -> None:
    """Piirrä sivu: yläpalkki pysyy, taulu päivittyy fragmentissa."""
    apply_page_chrome(SETTINGS)
    store = _store(4)
    profile = store.load_profile()
    updated = render_top_bar(
        profile,
        app_name=SETTINGS.app_name,
        station_name=SETTINGS.station_display_names.get(
            SETTINGS.station_code,
            SETTINGS.station_code,
        ),
    )
    if updated is not None:
        store.save_profile(updated)
        profile = updated
    direction_code = render_direction_filter(profile, SETTINGS)
    if direction_code != profile.direction_code:
        profile = UserProfile(
            given_name=profile.given_name,
            family_name=profile.family_name,
            address=profile.address,
            direction_code=direction_code,
        )
        store.save_profile(profile)
    travel_seconds, travel_error = _travel_seconds_or_error(store, profile)
    via_station: str | None = None
    via_exclude = False
    if direction_code == SETTINGS.direction_filter_code:
        via_station = SETTINGS.direction_filter_code
    elif direction_code == SETTINGS.other_direction_code:
        via_station = SETTINGS.direction_filter_code
        via_exclude = True
    departing_board(via_station, travel_seconds, travel_error, via_exclude)
    st.caption(SETTINGS.source_attribution)


def _travel_seconds_or_error(
    store: DepartureStore,
    profile,
) -> tuple[int | None, str | None]:
    if not profile.address.strip():
        return None, None
    try:
        seconds = resolve_travel_seconds(
            store,
            _travel_client(),
            profile.address,
        )
    except TravelError as exc:
        message = str(exc)
        if _should_hide_leave_home(message):
            return None, None
        return None, message
    except Exception:
        return None, None
    return seconds, None


def _should_hide_leave_home(message: str) -> bool:
    """Osoitetta tai reittiä ei löydy: piilota sarake, älä kaada sivua."""
    hidden_markers = (
        "Osoitetta ei löytynyt",
        "Reittiä Pasilaan ei löytynyt",
        "Reititys epäonnistui",
    )
    return any(marker in message for marker in hidden_markers)


@st.fragment(run_every=SETTINGS.refresh_interval_seconds)
def departing_board(
    via_station_code: str | None,
    travel_seconds: int | None,
    travel_error: str | None,
    via_exclude: bool = False,
) -> None:
    """Päivitä taulu ilman koko sivun uudelleenajoa."""
    _render_live_table(
        via_station_code,
        travel_seconds,
        travel_error,
        via_exclude=via_exclude,
    )


def _render_live_table(
    via_station_code: str | None,
    travel_seconds: int | None,
    travel_error: str | None,
    *,
    via_exclude: bool = False,
) -> None:
    station_code = SETTINGS.station_code
    try:
        board = load_departure_board(
            _client(),
            _station_directory(),
            SETTINGS,
            station_code,
            _store(4),
            via_station_code=via_station_code,
            via_exclude=via_exclude,
        )
    except DigitrafficError as exc:
        st.error(str(exc))
        return

    if travel_error:
        st.warning(travel_error)

    if not board.departures:
        st.info("Ei lähteviä lähijunia.")
    else:
        now = datetime.now(ZoneInfo(SETTINGS.timezone_name))
        frame = departures_frame(
            board.departures,
            travel_seconds=travel_seconds,
            buffer_minutes=SETTINGS.leave_home_buffer_minutes,
            now=now if travel_seconds is not None else None,
        )
        st.html(departures_table_html(frame), width="stretch")


if __name__ == "__main__":
    main()
