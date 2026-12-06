"""Streamlit-ulkoasu: yläpalkki ja taulun tiivis asettelu."""

from __future__ import annotations

import html

import streamlit as st

from pasila_board.config import Settings
from pasila_board.storage import UserProfile

_PAGE_CSS = """
<style>
    html, body, [data-testid="stAppViewContainer"], .stApp, .stMain {
        height: 100dvh;
        max-height: 100dvh;
        overflow: hidden;
    }
    .stMain, [data-testid="stMain"] {
        overflow: hidden;
    }
    .block-container {
        padding-top: 0.6rem;
        padding-bottom: 1.4rem;
        padding-left: 0.8rem;
        padding-right: 0.8rem;
        max-width: 100%;
        height: 100dvh;
        max-height: 100dvh;
        overflow: hidden;
    }
    [data-testid="stHtml"] {
        padding: 0 !important;
        margin: 0 !important;
        overflow: visible !important;
        height: auto !important;
        max-height: none !important;
    }
    @media (max-height: 950px) {
        html, body, [data-testid="stAppViewContainer"], .stApp, .stMain,
        [data-testid="stMain"], .block-container,
        [data-testid="stMainBlockContainer"] {
            height: auto !important;
            max-height: none !important;
            overflow-x: hidden !important;
            overflow-y: auto !important;
        }
    }
    [data-testid="stVerticalBlock"] {
        gap: 0.35rem;
    }
    footer, [data-testid="stBottomBlockContainer"],
    .stAppDeployButton {
        display: none !important;
    }
    [data-testid="stCaptionContainer"] {
        position: relative;
        z-index: 2;
        margin-top: 0.85rem !important;
        padding-bottom: 0.35rem;
    }
    [data-testid="stCaptionContainer"] p {
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        font-size: 0.75rem;
        margin: 0;
    }
    @media (max-width: 700px) {
        html, body, [data-testid="stAppViewContainer"], .stApp, .stMain,
        [data-testid="stMain"], .block-container,
        [data-testid="stMainBlockContainer"] {
            height: auto !important;
            max-height: none !important;
            overflow-x: hidden !important;
            overflow-y: auto !important;
            min-height: 100dvh;
            -webkit-overflow-scrolling: touch;
        }
        .block-container {
            padding-top: 0.45rem;
            padding-bottom: 1.25rem;
            padding-left: 0.55rem;
            padding-right: 0.55rem;
        }
        [data-testid="stCaptionContainer"] p {
            white-space: normal;
        }
        [data-testid="stHorizontalBlock"] {
            flex-wrap: wrap;
            gap: 0.25rem 0;
        }
        [data-testid="stHorizontalBlock"] > div {
            min-width: min(100%, 12rem);
        }
        .st-key-pasila_dir_up,
        .st-key-pasila_dir_down {
            width: auto !important;
            max-width: 100%;
        }
        .st-key-pasila_dir_up button,
        .st-key-pasila_dir_down button {
            white-space: normal !important;
            height: auto !important;
            min-height: 2rem !important;
        }
    }
    .st-key-pasila_top_bar [data-testid="stHorizontalBlock"] {
        flex-wrap: nowrap !important;
        align-items: center;
        width: 100%;
    }
    .st-key-pasila_top_bar [data-testid="stHorizontalBlock"] > div {
        min-width: 0 !important;
    }
    .st-key-pasila_top_bar [data-testid="stHorizontalBlock"] > div:first-child {
        flex: 1 1 auto !important;
    }
    .st-key-pasila_top_bar [data-testid="stHorizontalBlock"] > div:last-child {
        flex: 0 0 auto !important;
        width: auto !important;
        max-width: none !important;
        display: flex !important;
        justify-content: flex-end !important;
        margin-left: auto !important;
    }
    .st-key-pasila_top_bar [data-testid="stPopover"] {
        display: flex;
        justify-content: flex-end;
    }
    .pasila-top-main {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 0.75rem;
        min-width: 0;
    }
    .pasila-top-user {
        min-width: 0;
        text-align: right;
    }
    .pasila-app-name {
        font-size: clamp(1.15rem, 1rem + 1vw, 1.7rem);
        font-weight: 650;
        margin: 0;
        line-height: 1.25;
    }
    .pasila-station {
        margin: 0.15rem 0 0 0;
        color: #444;
        line-height: 1.3;
        font-size: clamp(0.9rem, 0.8rem + 0.4vw, 1.1rem);
    }
    .pasila-user-name {
        font-weight: 600;
        text-align: right;
        margin: 0;
        line-height: 1.25;
        overflow-wrap: anywhere;
    }
    .pasila-user-address {
        text-align: right;
        margin: 0.15rem 0 0 0;
        color: #444;
        font-size: clamp(0.8rem, 0.75rem + 0.3vw, 0.95rem);
        line-height: 1.3;
        overflow-wrap: anywhere;
    }
    @media (max-width: 700px) {
        .pasila-user-name,
        .pasila-user-address {
            text-align: right;
        }
        .pasila-app-name,
        .pasila-station {
            padding-right: 0.25rem;
        }
    }
    .pasila-profile-hint {
        color: inherit;
        opacity: 0.65;
        font-size: 0.85rem;
        line-height: 1.35;
        margin: 0.75rem 0 0 0;
        display: flex;
        gap: 0.4rem;
        align-items: flex-start;
    }
    .pasila-profile-hint svg {
        flex-shrink: 0;
        margin-top: 0.12rem;
    }
    .pasila-direction-label {
        display: block !important;
        font-size: 0.85rem;
        font-weight: 600;
        margin: 0 0 0 0.10rem !important;
        line-height: 1.2;
        white-space: nowrap;
        position: relative;
        z-index: 1;
    }
    [data-testid="stMarkdownContainer"]:has(.pasila-direction-label) {
        margin-bottom: 0.45rem !important;
        padding-bottom: 0.1rem;
    }
    .st-key-pasila_dir_up,
    .st-key-pasila_dir_down {
        position: relative;
        z-index: 0;
        width: auto !important;
        flex: 0 0 auto !important;
    }
    .st-key-pasila_dir_up button,
    .st-key-pasila_dir_down button {
        min-height: 1.7rem !important;
        height: 1.7rem !important;
        font-size: 0.78rem !important;
        line-height: 1.2 !important;
    }
    [data-testid="stSidebar"],
    [data-testid="stSidebarCollapsedControl"] {
        display: none !important;
        visibility: hidden;
    }
</style>
"""

_INFO_ICON = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" '
    'viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
    'aria-hidden="true">'
    '<circle cx="12" cy="12" r="10"></circle>'
    '<path d="M12 16v-4"></path><path d="M12 8h.01"></path>'
    "</svg>"
)

ADDRESS_HINT = "Lisää osoite, jotta lähtöaika kotoa voidaan laskea."


def apply_page_chrome(settings: Settings) -> None:
    """Sivun leveys, otsikko ja tiiviimpi reunus."""
    st.set_page_config(
        page_title=settings.app_name,
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    st.markdown(_PAGE_CSS, unsafe_allow_html=True)


def render_top_bar(
    profile: UserProfile,
    *,
    app_name: str,
    station_name: str,
) -> UserProfile | None:
    """Yläpalkki: vasemmalla sovellus, oikealla käyttäjä ja profiilipainike."""
    full_name = " ".join(
        part for part in (profile.given_name, profile.family_name) if part
    ).strip()
    updated: UserProfile | None = None
    with st.container(key="pasila_top_bar"):
        main, action = st.columns([6.2, 1], vertical_alignment="center")
        with main:
            st.markdown(
                '<div class="pasila-top-main">'
                "<div>"
                f'<p class="pasila-app-name">{html.escape(app_name)}</p>'
                f'<p class="pasila-station">{html.escape(station_name)}</p>'
                "</div>"
                '<div class="pasila-top-user">'
                f'<p class="pasila-user-name">'
                f'{html.escape(full_name) if full_name else "Ei nimeä"}</p>'
                f'<p class="pasila-user-address">'
                f'{html.escape(profile.address) if profile.address else "Ei osoitetta"}</p>'
                "</div></div>",
                unsafe_allow_html=True,
            )
        with action:
            with st.popover("Profiili"):
                updated = render_profile_form(profile)
    st.divider()
    return updated


def render_profile_form(profile: UserProfile) -> UserProfile | None:
    """Profiililomake. Palauttaa uuden profiilin vain tallennuksessa."""
    with st.form("user_profile"):
        given_name = st.text_input("Etunimi", value=profile.given_name)
        family_name = st.text_input("Sukunimi", value=profile.family_name)
        address = st.text_input("Osoite", value=profile.address)
        submitted = st.form_submit_button("Tallenna")
        if not profile.address.strip():
            st.markdown(
                f'<p class="pasila-profile-hint">{_INFO_ICON}'
                f"<span>{html.escape(ADDRESS_HINT)}</span></p>",
                unsafe_allow_html=True,
            )
    if not submitted:
        return None
    return UserProfile(
        given_name=given_name,
        family_name=family_name,
        address=address,
        direction_code=profile.direction_code,
    )


_DIRECTION_KEY = "pasila_direction_code"


def render_direction_filter(profile: UserProfile, settings: Settings) -> str:
    """Suuntapainikkeet taulun yläpuolella. Kumpikin voidaan jättää pois päältä."""
    _ = profile
    if _DIRECTION_KEY not in st.session_state:
        st.session_state[_DIRECTION_KEY] = settings.all_trains_direction_code

    current = st.session_state[_DIRECTION_KEY]
    st.markdown(
        '<p class="pasila-direction-label">Suunta</p>',
        unsafe_allow_html=True,
    )
    up_col, down_col, _spacer = st.columns([1.35, 1.2, 4.4], gap="small")
    with up_col:
        up_clicked = st.button(
            f":material/arrow_upward: {settings.direction_filter_label}",
            key="pasila_dir_up",
            type="primary"
            if current == settings.direction_filter_code
            else "secondary",
            help="Näytä junat kohti päärautatieasemaa.",
        )
    with down_col:
        down_clicked = st.button(
            f":material/arrow_downward: {settings.direction_other_label}",
            key="pasila_dir_down",
            type="primary"
            if current == settings.other_direction_code
            else "secondary",
            help="Näytä muut lähdöt.",
        )
    if up_clicked:
        if current == settings.direction_filter_code:
            st.session_state[_DIRECTION_KEY] = settings.all_trains_direction_code
        else:
            st.session_state[_DIRECTION_KEY] = settings.direction_filter_code
        st.rerun()
    if down_clicked:
        if current == settings.other_direction_code:
            st.session_state[_DIRECTION_KEY] = settings.all_trains_direction_code
        else:
            st.session_state[_DIRECTION_KEY] = settings.other_direction_code
        st.rerun()
    return st.session_state[_DIRECTION_KEY]
