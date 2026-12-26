"""
navbar.py
Thème global (texte clair et bien lisible) + barre de navigation en haut de la page,
dans la même ambiance que la page de connexion (rouge, or, sanctuaire japonais).
Toutes les couleurs sont des variables CSS (:root) : themes.py les remplace quand le joueur choisit un thème.

Utilisation (dans main.py, une fois l'utilisateur connecté) :
    from navbar import render_navbar
    page = render_navbar(user, role, ["dashboard", "profile", "admin"])
"""
import html

import streamlit as st

from authentifications import get_avatar
from avatar import avatar_html
from i18n import language_selector, t
from interface_auth import logout_button
from themes import seal_for

ICONS = {"dashboard": "🧠", "quests": "⭐", "profile": "👤", "admin": "🛡️"}

# Couleurs : texte crème très clair (#FFF6E0) sur fond sombre, or clair (#F0CF8A) pour les accents
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@600;800&family=Nunito:wght@400;600;700;800&family=Cairo:wght@400;600;700&display=swap');

:root {
    /* Couleurs par défaut = look japonais rouge et or. themes.py les REMPLACE quand le joueur choisit un thème. */
    --txt: #FFF6E0;  --txt-soft: #E6D9BD;  --gold: #F0CF8A;  --gold2: #c9a063;
    --red: #a3121c;  --red-bright: #d42a2f;  --red-deep: #86101a;
    --bg1: #3a0a10;  --bg2: #14090b;  --field: #20100f;  --bar1: #2a0a0f;  --bar2: #170809;
    --red-rgb: 163,18,28;  --red-bright-rgb: 212,42,47;  --gold-rgb: 240,207,138;  --gold2-rgb: 201,160,99;
    --red-dark-rgb: 70,0,10;
}

/* ===================== Page ===================== */
.stApp {
    background: radial-gradient(circle at 20% 0%, var(--bg1) 0%, var(--bg2) 55%);
    font-family: 'Nunito', 'Cairo', 'Segoe UI', sans-serif;
}
.stApp, .stApp p, .stApp li { font-size: 1.04rem; }
h1, h2, h3 { font-family: 'Cinzel', 'Cairo', serif; color: var(--gold) !important; letter-spacing: .02em; }
[data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] p,
[data-testid="stWidgetLabel"] p, label, label p { color: var(--txt) !important; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color: var(--txt-soft) !important; }

/* champs de saisie : fond sombre, texte clair, bordure dorée */
.stTextInput input, .stTextArea textarea, .stNumberInput input {
    background: var(--field) !important; color: var(--txt) !important;
    border: 1px solid rgba(var(--gold-rgb),.55) !important; border-radius: 10px;
}
.stTextInput input::placeholder, .stTextArea textarea::placeholder { color: #bfae8b !important; }
[data-baseweb="select"] > div {
    background: var(--field) !important; border: 1px solid rgba(var(--gold-rgb),.55) !important; border-radius: 10px;
}
[data-baseweb="select"] div, [data-baseweb="select"] span { color: var(--txt) !important; }

/* cartes, formulaires, statistiques */
div[data-testid="stForm"], div[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(0,0,0,.30); border: 1px solid rgba(var(--gold-rgb),.35) !important; border-radius: 14px;
}
div[data-testid="stMetric"] {
    background: rgba(0,0,0,.35); border: 1px solid rgba(var(--gold-rgb),.35); border-radius: 12px; padding: .8rem 1rem;
}
div[data-testid="stMetricLabel"] p { color: var(--txt-soft) !important; }
div[data-testid="stMetricValue"] { color: var(--gold); }

/* onglets */
.stTabs [data-baseweb="tab"] p { color: var(--txt-soft) !important; font-weight: 700; }
.stTabs [aria-selected="true"] p { color: var(--gold) !important; }
.stTabs [data-baseweb="tab-highlight"] { background: var(--red-bright); }

/* boutons */
.stButton button, [data-testid="stFormSubmitButton"] button {
    border-radius: 10px; font-weight: 700; color: var(--txt);
    border: 1px solid rgba(var(--gold-rgb),.6); background: rgba(0,0,0,.45);
}
.stButton button:hover, [data-testid="stFormSubmitButton"] button:hover {
    border-color: var(--gold); background: rgba(var(--red-rgb),.45); color: #fff;
}
.stButton button[kind="primary"], [data-testid="stFormSubmitButton"] button[kind="primary"] {
    background: linear-gradient(100deg, var(--red-deep), var(--red-bright)); border-color: var(--gold);
}

/* ===================== Barre de navigation (en haut) ===================== */
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] { display: none !important; }
.block-container { padding-top: 4rem !important; max-width: 1300px !important; }
.st-key-topbar {
    background: linear-gradient(180deg, var(--bar1) 0%, var(--bar2) 100%);
    border: 1px solid rgba(var(--gold-rgb),.35); border-bottom: 2px solid var(--red);
    border-radius: 14px; padding: .55rem 1rem; margin-bottom: 1.4rem;
    box-shadow: 0 6px 24px rgba(0,0,0,.5);
}
.st-key-topbar [data-testid="stHorizontalBlock"] { align-items: center; gap: .8rem; }

/* marque : sceau + nom */
.nav-brand { display: flex; align-items: center; gap: .7rem; }
.nav-seal {
    flex: 0 0 auto; width: 44px; height: 44px; border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    background: radial-gradient(circle, #111 55%, #2a060b 100%);
    border: 3px solid var(--red); outline: 1px solid rgba(var(--red-rgb),.6); outline-offset: 2px;
    font-size: 1.4rem; color: var(--txt); line-height: 1;
}
.nav-title { font-family: 'Cinzel', 'Cairo', serif; font-weight: 800; font-size: .85rem;
             color: var(--gold); line-height: 1.2; }

/* utilisateur */
.nav-user { display: flex; align-items: center; gap: .6rem; justify-content: flex-end; }
.nav-user-name { font-size: 1rem; font-weight: 800; color: var(--txt); word-break: break-word; line-height: 1.1; }
.nav-role { display: inline-block; margin-top: .2rem; padding: 0 .6rem; border-radius: 999px;
            background: var(--red); color: #fff; font-size: .75rem; font-weight: 700; letter-spacing: .03em; }

/* menu de navigation : boutons radio transformés en rubans, alignés horizontalement */
.st-key-topbar [data-testid="stRadio"] [role="radiogroup"] { gap: .5rem; flex-wrap: nowrap; justify-content: center; }
.st-key-topbar [data-testid="stRadioOption"] {
    padding: .5rem .9rem; border-radius: 10px; cursor: pointer;
    background: rgba(0,0,0,.40); border: 1px solid rgba(var(--gold-rgb),.35);
    transition: background .12s ease, border-color .12s ease;
}
.st-key-topbar [data-testid="stRadioOption"] > div > div:first-child { display: none; }   /* cache le rond */
.st-key-topbar [data-testid="stRadioOption"] p { font-size: 1rem; font-weight: 700; color: var(--txt) !important; }
.st-key-topbar [data-testid="stRadioOption"]:hover { border-color: var(--gold); background: rgba(var(--red-rgb),.35); }
.st-key-topbar [data-testid="stRadioOption"]:has(input:checked) {
    background: linear-gradient(100deg, var(--red-deep), var(--red-bright));
    border-color: var(--gold); box-shadow: 0 4px 14px rgba(var(--red-rgb),.5);
}
.st-key-topbar [data-testid="stRadioOption"]:has(input:checked) p { color: #fff !important; }

/* déconnexion */
.st-key-logout_btn button {
    width: 100%; min-height: 2.6rem; background: rgba(0,0,0,.45); color: var(--txt);
    border: 1px solid rgba(var(--gold-rgb),.7); border-radius: 8px; font-weight: 700;
}
.st-key-logout_btn button:hover { border-color: var(--gold); background: rgba(var(--red-rgb),.45); color: #fff; }
</style>
"""


def render_navbar(user: dict, role: str, pages: list[str]) -> str:
    """Applique le thème, dessine la barre de navigation EN HAUT de la page et retourne la page choisie
    ("dashboard", "profile", "admin")."""
    st.markdown(CSS, unsafe_allow_html=True)

    with st.container(key="topbar"):
        c_marque, c_menu, c_langue, c_user, c_sortir = st.columns([2.3, 5, 1.7, 2.2, 1.8], vertical_alignment="center")
        c_marque.markdown(
            f'<div class="nav-brand"><div class="nav-seal">{html.escape(seal_for(user))}</div>'
            f'<div class="nav-title">{html.escape(t("app_name"))}</div></div>', unsafe_allow_html=True)
        with c_menu:
            page = st.radio(
                t("navigation"), pages, horizontal=True,
                format_func=lambda p: f"{ICONS.get(p, '•')}  {t('nav_' + p)}",
                label_visibility="collapsed", key="nav_page",
            )
        with c_langue:
            language_selector(where="main", key="lang_widget", compact=True)
        c_user.markdown(
            f'<div class="nav-user">{avatar_html(get_avatar(user["username"]), user["username"], 44)}'
            f'<div><div class="nav-user-name">{html.escape(user["username"])}</div>'
            f'<span class="nav-role">{html.escape(t("role_" + role))}</span></div></div>',
            unsafe_allow_html=True)
        with c_sortir:
            logout_button()
    return page