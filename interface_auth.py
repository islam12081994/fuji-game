"""
interface_auth.py
Interface de connexion / inscription de Brain (Streamlit).

Design : laboratoire du savant fou
  - fond : le laboratoire (assets/themes/brain/dashboard.webp) sous un voile sombre
  - panneau bleu nuit à bordure métallique et halo cyan, fiole verte avec éclairs et atome
  - titre vert fluo, champs à bordure bleue avec icônes, bouton « Se connecter » vert avec fusée
  - bouton « Créer un compte » contour cyan avec flèche

Utilisation dans ton app principale (app.py) :

    from interface_auth import require_auth, logout_button

    user = require_auth()          # bloque l'app tant que l'utilisateur n'est pas connecté
    logout_button()                # optionnel : bouton de déconnexion (sidebar)
    st.write(f"Bienvenue {user['username']} !")

Nécessite Streamlit >= 1.39 (st.container(key=...)).
"""

import base64
from pathlib import Path

import streamlit as st

# Adapte ce nom de module : c'est le fichier qui contient ton code SQLite/bcrypt.
from authentifications import get_user_id, get_user_role, init_db, login_user, register_user
from loader import loading_screen
from i18n import language_selector, t, tm

# ====================== PHOTO DE FOND ======================
BACKGROUND_IMAGE = Path("assets/themes/brain/dashboard.webp")
BACKGROUND_SIZE = "cover"        # "cover", "contain", "100% 100%", "auto"...
BACKGROUND_POSITION = "center"
CARD_WIDTH = 440                 # largeur du panneau en px
# ===========================================================

MIN_USERNAME = 3
MIN_PASSWORD = 6

MIME_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600;700&family=Nunito:wght@600;700;800&display=swap');

:root {
    --lime: #8de63a;
    --lime-dark: #3f8f12;
    --green-glow: #39ff14;
    --cyan: #4fd3ff;
    --steel: #9fb2c2;
    --navy: #0b2238;
    --navy-2: #0f3050;
    --txt: #f2fbff;

    /* icônes (SVG intégrés) */
    --ico-user: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='%23f3e6c8'><circle cx='12' cy='8' r='4.5'/><path d='M3.5 21c0-4.7 3.8-8 8.5-8s8.5 3.3 8.5 8z'/></svg>");
    --ico-lock: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'><rect x='5' y='10.5' width='14' height='10.5' rx='2' fill='%23f0c75e'/><path d='M8 10.5V8a4 4 0 0 1 8 0v2.5' fill='none' stroke='%23f0c75e' stroke-width='2'/></svg>");
    --ico-rocket: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='%230d2a12'><path d='M12 1.5c3.2 2.2 5.2 6 5.2 10.2l-2.2 3.3H9l-2.2-3.3C6.8 7.5 8.8 3.7 12 1.5z'/><circle cx='12' cy='9' r='2' fill='%23ffffff'/><path d='M8.6 14.2l-3.4 3.4 1.2 3.6 3.2-2.4zM15.4 14.2l3.4 3.4-1.2 3.6-3.2-2.4z'/></svg>");
    --ico-userplus: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%236fd8ff' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'><circle cx='9' cy='8' r='3.6'/><path d='M2.5 20c0-3.8 2.9-6.4 6.5-6.4s6.5 2.6 6.5 6.4M19 8v6M16 11h6'/></svg>");
    --ico-atom: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64' fill='none' stroke='%234fd3ff' stroke-width='2.4'><ellipse cx='32' cy='32' rx='27' ry='10.5'/><ellipse cx='32' cy='32' rx='27' ry='10.5' transform='rotate(60 32 32)'/><ellipse cx='32' cy='32' rx='27' ry='10.5' transform='rotate(120 32 32)'/><circle cx='32' cy='32' r='4' fill='%234fd3ff'/></svg>");
}

/* ---------- Page ---------- */
.stApp { background: #0a1626; font-family: 'Nunito', sans-serif; }
header[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }
.block-container {
    width: 100% !important;
    max-width: 760px !important;
    margin-left: auto !important;
    margin-right: auto !important;
    padding-top: 12vh;
}

/* ---------- Panneau principal : écran bleu nuit, bordure métallique, halo cyan ---------- */
.st-key-auth_card {
    position: relative;
    overflow: visible;
    margin: 3.4rem auto 0;
    padding: 0 2.2rem 2.2rem;
    background:
        radial-gradient(circle at 50% 0%, rgba(79,211,255,.16), transparent 60%),
        linear-gradient(180deg, var(--navy-2), var(--navy));
    border: 4px solid var(--steel);
    border-radius: 26px;
    box-shadow:
        inset 0 0 0 2px #2a3b4a,
        inset 0 0 22px rgba(79,211,255,.35),
        0 0 0 3px #3a4a58,
        0 0 30px rgba(79,211,255,.55),
        0 24px 70px rgba(0,0,0,.7);
}
/* atome en haut à droite du panneau */
.st-key-auth_card::after {
    content: "";
    position: absolute;
    top: 14px; right: 18px;
    width: 52px; height: 52px;
    background: var(--ico-atom) no-repeat center / contain;
    opacity: .85;
    pointer-events: none;
}
.st-key-auth_card [data-testid="stForm"] { background: transparent; border: none; padding: 0; }
.st-key-auth_card [data-testid="stVerticalBlock"] { gap: .8rem; }

/* ---------- Fiole + titre ---------- */
.flask-wrap { display: flex; justify-content: center; margin-top: -4.6rem; position: relative; z-index: 2; }
.flask-wrap svg { width: 92px; height: auto; filter: drop-shadow(0 0 10px rgba(141,230,58,.75)); }
.lab-title-wrap { display: flex; justify-content: center; margin: .2rem 0 0; }
.lab-title {
    margin: 0;
    font-family: 'Fredoka', sans-serif;
    font-weight: 700;
    font-size: var(--fs, 2.6rem);
    line-height: 1.1;
    color: #c9ff8a;
    -webkit-text-stroke: 1.2px #0a4a1c;
    text-shadow: 0 0 14px rgba(57,255,20,.65), 0 3px 0 #0a3d18;
    text-align: center;
}
.auth-sub {
    margin: .2rem 0 .9rem;
    text-align: center;
    font-family: 'Nunito', sans-serif;
    font-weight: 700;
    font-size: 1.1rem;
    color: var(--txt);
}

/* ---------- Champs ---------- */
.st-key-auth_card [data-testid="stTextInput"] [data-baseweb="input"] {
    background-color: rgba(7,24,44,.9);
    background-repeat: no-repeat;
    background-position: .95rem center;
    background-size: 1.3rem;
    border: 1.5px solid #3fa7d6;
    border-radius: 14px;
    min-height: 3.2rem;
    box-shadow: inset 0 0 12px rgba(79,211,255,.18);
}
.st-key-auth_card [data-testid="stTextInput"] [data-baseweb="input"]:focus-within {
    border-color: var(--cyan);
    box-shadow: 0 0 0 2px rgba(79,211,255,.35), inset 0 0 12px rgba(79,211,255,.25);
}
.st-key-auth_card [data-testid="stTextInput"] [data-baseweb="base-input"] { background: transparent; }
.st-key-login_user [data-baseweb="input"],
.st-key-reg_user [data-baseweb="input"] { background-image: var(--ico-user); }
.st-key-login_pwd [data-baseweb="input"],
.st-key-reg_pwd [data-baseweb="input"],
.st-key-reg_confirm [data-baseweb="input"] { background-image: var(--ico-lock); }
.st-key-auth_card [data-testid="stTextInput"] input {
    padding-left: 2.8rem;
    background: transparent !important;
    color: var(--txt) !important;
    -webkit-text-fill-color: var(--txt);
    caret-color: var(--cyan);
    font-family: 'Nunito', sans-serif;
    font-size: 1.1rem;
    font-weight: 700;
}
/* remplissage automatique du navigateur : garde le fond sombre et le texte clair */
.st-key-auth_card [data-testid="stTextInput"] input:-webkit-autofill {
    -webkit-text-fill-color: var(--txt);
    transition: background-color 9999s ease-in-out 0s;
}
.st-key-auth_card [data-testid="stTextInput"] input::placeholder { color: rgba(190,225,245,.75); -webkit-text-fill-color: rgba(190,225,245,.75); }
.st-key-auth_card [data-testid="stTextInput"] button { color: #bfe6f7; background: transparent; }

/* zone de saisie : toujours sombre (jamais blanche), quel que soit le thème Streamlit */
.st-key-auth_card [data-testid="stTextInput"] [data-baseweb="input"],
.st-key-auth_card [data-testid="stTextInputRootElement"] {
    background-color: rgba(7,24,44,.9) !important;
    color-scheme: dark;
}
.st-key-auth_card [data-testid="stTextInput"] [data-baseweb="base-input"],
.st-key-auth_card [data-testid="stTextInput"] input,
.st-key-auth_card [data-testid="stTextInput"] button {
    background: transparent !important;
    background-color: transparent !important;
}

/* ---------- Case « Se souvenir de moi » ---------- */
.st-key-auth_card [data-testid="stCheckbox"] label span:first-child {
    background: rgba(7,24,44,.9) !important;
    border-color: #3fa7d6 !important;
}
.st-key-auth_card [data-testid="stCheckbox"] p {
    color: var(--txt);
    font-family: 'Nunito', sans-serif;
    font-size: 1.02rem;
    font-weight: 700;
}

/* ---------- Bouton principal : vert fluo avec fusée ---------- */
.st-key-auth_card .stElementContainer:has([data-testid="stFormSubmitButton"]),
.st-key-auth_card [data-testid="stFormSubmitButton"] > div { width: 100% !important; }
.st-key-auth_card [data-testid="stFormSubmitButton"] {
    display: flex;
    width: 100%;
    justify-content: center;
}
.st-key-auth_card [data-testid="stFormSubmitButton"] button {
    flex: 0 0 auto;
    width: 92%;
    margin: 0 auto;
    min-height: 3.4rem;
    padding: 0 1.5rem 0 3.4rem;
    border: 2px solid var(--lime-dark);
    border-radius: 14px;
    background:
        var(--ico-rocket) no-repeat 22% center / 1.8rem,
        linear-gradient(180deg, #b6f35a, var(--lime) 55%, #5cc21f);
    box-shadow: 0 4px 0 #2f6a10, 0 0 20px rgba(141,230,58,.55);
    color: #0d2a12;
    font-family: 'Fredoka', sans-serif;
    font-weight: 700;
    font-size: 1.45rem;
    text-align: center;
    transition: filter .12s ease, transform .12s ease;
}
.st-key-auth_card [data-testid="stFormSubmitButton"] button:hover { filter: brightness(1.08); transform: translateY(-1px); }
.st-key-auth_card [data-testid="stFormSubmitButton"] button:active { transform: translateY(3px); box-shadow: 0 1px 0 #2f6a10, 0 0 14px rgba(141,230,58,.5); }
.st-key-auth_card [data-testid="stFormSubmitButton"] button p {
    font-family: 'Fredoka', sans-serif; font-weight: 700; font-size: 1.45rem; color: #0d2a12;
}

/* ---------- Bouton « Créer un compte » ---------- */
.st-key-switch_mode { width: 92%; margin: .2rem auto 0; }
.st-key-switch_mode button {
    position: relative;
    width: 100%;
    min-height: 3rem;
    padding: 0 2.4rem;
    background: rgba(7,24,44,.9) var(--ico-userplus) no-repeat 1.1rem center / 1.3rem;
    border: 1.5px solid #3fa7d6;
    border-radius: 14px;
    box-shadow: inset 0 0 12px rgba(79,211,255,.18);
    color: var(--txt);
    font-family: 'Nunito', sans-serif;
    font-size: 1.1rem;
    font-weight: 800;
}
.st-key-switch_mode button::after {
    content: "→";
    position: absolute;
    right: 1.1rem;
    top: 50%;
    transform: translateY(-52%);
    color: var(--cyan);
    font-size: 1.3rem;
}
.st-key-switch_mode button:hover { border-color: var(--cyan); color: #fff; background-color: rgba(79,211,255,.14); }

.st-key-auth_card [data-testid="stAlert"] { border-radius: 12px; padding: .5rem .75rem; }

@media (max-width: 640px) {
    .st-key-auth_card { padding: 0 1rem 2rem; }
    .st-key-auth_card::after { width: 40px; height: 40px; }
}
@media (prefers-reduced-motion: reduce) {
    .st-key-auth_card [data-testid="stFormSubmitButton"] button { transition: none; }
}

/* ---------- Sélecteur de langue (en haut à droite) ---------- */
.st-key-lang_bar { position: fixed; top: .9rem; right: 1.2rem; width: 175px; z-index: 1000; }
.st-key-lang_bar [data-baseweb="select"] > div {
    background: rgba(7,24,44,.85); border: 1.5px solid #3fa7d6; border-radius: 12px;
}
.st-key-lang_bar [data-baseweb="select"] div,
.st-key-lang_bar [data-baseweb="select"] span { color: var(--txt) !important; font-weight: 700; }
.st-key-lang_bar svg { fill: var(--cyan); }
</style>
"""


FLASK_SVG = '''<svg viewBox="0 0 96 112" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
<path d="M6 40l16-8 10 14 12-18 10 20 12-16 8 12" fill="none" stroke="#8de63a" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>
<path d="M36 6h24v6h-4v26l28 52c5 10-2 20-13 20H25C14 110 7 100 12 90l28-52V12h-4z" fill="rgba(190,239,255,.22)" stroke="#d6f6ff" stroke-width="3" stroke-linejoin="round"/>
<path d="M23 78h50l12 22c4 8-1 12-9 12H20c-8 0-13-4-9-12z" fill="#8de63a"/>
<circle cx="38" cy="92" r="4" fill="#d9ff9e"/><circle cx="56" cy="86" r="3" fill="#d9ff9e"/><circle cx="62" cy="98" r="4.5" fill="#d9ff9e"/>
</svg>'''


# --------------------------------------------------------------------------- #
# Utilitaires
# --------------------------------------------------------------------------- #
@st.cache_resource
def _setup_db() -> bool:
    init_db()
    return True


@st.cache_data(show_spinner=False)
def _data_uri(path_str: str, mtime: float) -> str:
    """Encode une image en data URI (mtime rafraîchit le cache si le fichier change)."""
    path = Path(path_str)
    data = path.read_bytes()
    mime = MIME_TYPES.get(path.suffix.lower(), "image/jpeg")
    # le vrai format est lu dans le contenu du fichier (une photo JPEG renommée en .webp reste affichable)
    if data[:2] == b"\xff\xd8":
        mime = "image/jpeg"
    elif data[:8] == b"\x89PNG\r\n\x1a\n":
        mime = "image/png"
    elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        mime = "image/webp"
    elif data[:4] == b"GIF8":
        mime = "image/gif"
    return f"data:{mime};base64,{base64.b64encode(data).decode()}"


def _background_css() -> str:
    """Photo de fond de la page + largeur du panneau."""
    css = f".st-key-auth_card {{ width: min({CARD_WIDTH}px, 100%); }}"
    if BACKGROUND_IMAGE.exists():
        uri = _data_uri(str(BACKGROUND_IMAGE), BACKGROUND_IMAGE.stat().st_mtime)
        css += f"""
        .stApp {{
            background-color: #0a1626;
            background-image: linear-gradient(rgba(4,10,22,.30), rgba(4,10,22,.55)), url("{uri}");
            background-size: {BACKGROUND_SIZE};
            background-position: {BACKGROUND_POSITION};
            background-repeat: no-repeat;
            background-attachment: fixed;
        }}"""
    return f"<style>{css}</style>"


def _header(title: str, subtitle: str) -> None:
    """Fiole verte avec éclairs, titre vert fluo, sous-titre."""
    size = min(2.6, 30 / len(title))  # les titres longs rétrécissent pour tenir dans le panneau
    st.markdown(
        '<div class="flask-wrap">%s</div>'
        '<div class="lab-title-wrap"><h1 class="lab-title" style="--fs:%.2frem">%s</h1></div>'
        '<p class="auth-sub">%s</p>' % (FLASK_SVG, size, title, subtitle),
        unsafe_allow_html=True,
    )


def _init_state() -> None:
    st.session_state.setdefault("authenticated", False)
    st.session_state.setdefault("user", None)
    st.session_state.setdefault("auth_page", "login")
    st.session_state.setdefault("auth_flash", None)


def _switch_to(page: str) -> None:
    st.session_state.auth_page = page


# --------------------------------------------------------------------------- #
# Écrans
# --------------------------------------------------------------------------- #
def _login_view() -> None:
    _header(t("auth_welcome_title"), t("auth_welcome_sub"))

    if st.session_state.auth_flash:
        st.success(tm(st.session_state.auth_flash) + " " + t("can_login"))
        st.session_state.auth_flash = None

    with st.form("login_form"):
        username = st.text_input(
            t("auth_username"), placeholder=t("auth_username"),
            label_visibility="collapsed", key="login_user",
        )
        password = st.text_input(
            t("auth_password"), type="password", placeholder=t("auth_password"),
            label_visibility="collapsed", key="login_pwd",
        )
        st.checkbox(t("auth_remember"), key="remember_me")
        submitted = st.form_submit_button(t("auth_login"))

    if submitted:
        username = username.strip()
        if not username or not password:
            st.error(t("auth_fill"))
        else:
            ok, message = login_user(username, password)
            if ok:
                st.session_state.authenticated = True
                st.session_state.user = {"id": get_user_id(username), "username": username,
                                         "role": get_user_role(username)}
                st.session_state["login_loading"] = True      # GIF de chargement (affiché hors du panneau)
                st.rerun()
            else:
                st.error(tm(message))

    st.button(t("auth_create_account"), key="switch_mode", on_click=_switch_to, args=("register",))


def _register_view() -> None:
    _header(t("reg_title"), t("reg_sub"))

    with st.form("register_form"):
        username = st.text_input(
            t("auth_username"), placeholder=t("auth_username"),
            label_visibility="collapsed", key="reg_user",
        )
        password = st.text_input(
            t("auth_password"), type="password", placeholder=t("auth_password"),
            label_visibility="collapsed", key="reg_pwd",
        )
        confirm = st.text_input(
            t("reg_confirm"), type="password",
            placeholder=t("reg_confirm"),
            label_visibility="collapsed", key="reg_confirm",
        )
        submitted = st.form_submit_button(t("reg_submit"))

    if submitted:
        username = username.strip()
        if len(username) < MIN_USERNAME:
            st.error(t("reg_username_min", n=MIN_USERNAME))
        elif len(password) < MIN_PASSWORD:
            st.error(t("reg_pwd_min", n=MIN_PASSWORD))
        elif password != confirm:
            st.error(t("reg_mismatch"))
        else:
            ok, message = register_user(username, password)
            if ok:
                st.session_state.auth_flash = message
                st.session_state.auth_page = "login"
                st.rerun()
            else:
                st.error(tm(message))

    st.button(t("reg_have_account"), key="switch_mode", on_click=_switch_to, args=("login",))


# --------------------------------------------------------------------------- #
# API publique
# --------------------------------------------------------------------------- #
def render_auth() -> bool:
    """Affiche l'écran de connexion/inscription. Retourne True si connecté."""
    try:
        st.set_page_config(page_title="Brain", page_icon="🧠", layout="centered")
    except st.errors.StreamlitAPIException:
        pass  # déjà défini par l'app principale

    _setup_db()
    _init_state()

    if st.session_state.authenticated:
        if st.session_state.pop("login_loading", False):
            loading_screen(text=t("loading"))            # GIF plein écran pendant 5 secondes après la connexion
            st.rerun()
        return True

    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(_background_css(), unsafe_allow_html=True)

    with st.container(key="lang_bar"):
        language_selector(where="main", key="lang_widget_login", compact=True)

    with st.container(key="auth_card"):
        if st.session_state.auth_page == "register":
            _register_view()
        else:
            _login_view()
    return False


def require_auth() -> dict:
    """À appeler en haut de l'app : stoppe l'exécution tant que l'utilisateur n'est pas connecté.
    Retourne {"id": ..., "username": ..., "role": "admin" ou "user"}."""
    if not render_auth():
        st.stop()
    return st.session_state.user


_APP_KEYS = ("dash_page", "dash_flash", "room_code", "q_mode", "q_proposals", "manual_n",
             "solo", "admin_flash", "restored_for", "pending_room", "app_url", "manual_check",
             "manual_unverified")


def logout_button(label: str | None = None, zone=None) -> None:
    """Bouton de déconnexion (dans la barre de navigation du haut, ou dans `zone`)."""
    if (zone or st).button(label or t("logout"), key="logout_btn", use_container_width=True):
        utilisateur = st.session_state.get("user")
        if utilisateur:                               # se déconnecter = quitter automatiquement ses rooms
            try:
                from user import rooms
                rooms.leave_all_rooms(utilisateur["id"])
            except Exception:
                pass
        st.session_state.authenticated = False
        st.session_state.user = None
        st.session_state.auth_page = "login"
        # On vide l'état de navigation : à la reconnexion on arrive sur l'ACCUEIL, pas dans une room
        for cle in list(st.session_state.keys()):
            if cle in _APP_KEYS or cle.startswith("game_last"):
                del st.session_state[cle]
        st.rerun()


if __name__ == "__main__":
    user = require_auth()
    logout_button()
    st.title(f"Bienvenue sur Brain, {user['username']} 🧠")