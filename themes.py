"""
themes.py - système de thèmes du site : un thème = une ambiance de pays (guerrier, animal ou folklore).

Les thèmes suivent le PDF « Thèmes combattants par pays » : 29 pays, 46 thèmes, 4 avatars par pays.

Un thème change :
  - les COULEURS de tout le site (3 variantes par thème : classique, nuit, éclat) : fond, boutons, titres, cadres,
    champs, barre du haut... Toutes ces couleurs sont des variables CSS (--bg1, --red, --gold...) définies par
    navbar.py (look japonais par défaut) puis REMPLACÉES ici quand un thème est choisi ;
  - le FOND de la page (3 emplacements : dashboard, room, game) -> assets/themes/<id>/<emplacement>.jpg (facultatif) ;
  - les AVATARS proposés en premier (les 4 avatars du pays du thème) ;
  - le sceau de la barre de navigation.

Utilisation :
    from themes import apply_theme, theme_picker
    apply_theme(user, slot="dashboard")     # dans main.py, APRÈS render_navbar()
    theme_picker(user)                      # dans la page « Mon profil »

Aucun thème choisi (None) = le look japonais rouge et or d'origine, sans aucun changement.
Le thème est enregistré dans la base (colonne `theme`, ex. "viking:nuit"). La page de connexion reste standard.

POUR AJOUTER UN THÈME : une ligne dans THEMES (id en lettres minuscules seulement, 1 à 20 ; le pays doit exister dans
COUNTRIES). POUR AJOUTER UN PAYS : une entrée dans COUNTRIES (nom en 3 langues, drapeau, 4 avatars).
"""
import base64
import html
from pathlib import Path

import streamlit as st

from authentifications import get_avatar, get_theme, set_avatar, set_theme
from i18n import get_lang

ASSETS = Path(__file__).parent / "assets" / "themes"
SLOTS = ("dashboard", "room", "game")                  # 3 fonds par thème (la page de connexion reste standard)
VARIANTS = ("classique", "nuit", "eclat")              # 3 variantes de couleur par thème
DEFAULT_VARIANT = "classique"
LANG_INDEX = {"fr": 0, "en": 1, "ar": 2}               # position de la langue dans les noms (fr, en, ar)

# --------------------------------------------------------------------------- #
# Les pays : nom (fr, en, ar), drapeau, 4 avatars (emoji, nom) - d'après le PDF
# --------------------------------------------------------------------------- #
COUNTRIES = {
    # ---- Asie
    "japon": dict(nom=("Japon", "Japan", "اليابان"), flag="🇯🇵",
                  avatars=[("⚔️", "Samouraï"), ("🥷", "Ninja"), ("🦊", "Kitsune"), ("👹", "Oni")]),
    "chine": dict(nom=("Chine", "China", "الصين"), flag="🇨🇳",
                  avatars=[("🛡️", "Général des Trois Royaumes"), ("🥋", "Moine shaolin"), ("🏹", "Hua Mulan"), ("🐉", "Dragon chinois")]),
    "inde": dict(nom=("Inde", "India", "الهند"), flag="🇮🇳",
                 avatars=[("⚔️", "Guerrier rajput"), ("🐎", "Cavalier maratha"), ("🐘", "Éléphant de guerre"), ("🐅", "Tigre du Bengale")]),
    "coree": dict(nom=("Corée", "Korea", "كوريا"), flag="🇰🇷",
                  avatars=[("🏹", "Archer coréen"), ("🐢", "Amiral du navire tortue"), ("🐯", "Tigre coréen"), ("🦁", "Haetae")]),
    "mongolie": dict(nom=("Mongolie", "Mongolia", "منغوليا"), flag="🇲🇳",
                     avatars=[("🏹", "Cavalier archer"), ("👑", "Khan"), ("🐎", "Cheval mongol"), ("🦅", "Aigle de chasse")]),
    # ---- Maghreb, Égypte, Moyen-Orient
    "tunisie": dict(nom=("Tunisie", "Tunisia", "تونس"), flag="🇹🇳",
                    avatars=[("⚔️", "Général carthaginois (Hannibal)"), ("🐘", "Éléphant de guerre"), ("⛵", "Marin phénicien"), ("👑", "Reine Élyssa")]),
    "algerie": dict(nom=("Algérie", "Algeria", "الجزائر"), flag="🇩🇿",
                    avatars=[("🐎", "Cavalier numide"), ("👑", "Reine berbère guerrière (la Kahina)"), ("🗡️", "Guerrier touareg"), ("🦊", "Fennec")]),
    "maroc": dict(nom=("Maroc", "Morocco", "المغرب"), flag="🇲🇦",
                  avatars=[("🐎", "Cavalier almoravide"), ("🏔️", "Guerrier de l'Atlas"), ("🦁", "Lion de l'Atlas"), ("🦅", "Faucon")]),
    "egypte": dict(nom=("Égypte", "Egypt", "مصر"), flag="🇪🇬",
                   avatars=[("👑", "Pharaon sur son char"), ("🏹", "Archer égyptien"), ("🐺", "Chacal (Anubis, mythologie)"), ("🦅", "Faucon (Horus, mythologie)")]),
    "perse": dict(nom=("Perse (Iran)", "Persia (Iran)", "بلاد فارس (إيران)"), flag="🇮🇷",
                  avatars=[("🛡️", "Immortel perse"), ("🏹", "Archer perse"), ("🦚", "Simorgh (oiseau mythique)"), ("🦁", "Lion de Persépolis")]),
    "turquie": dict(nom=("Turquie", "Türkiye", "تركيا"), flag="🇹🇷",
                    avatars=[("⚔️", "Janissaire"), ("🐎", "Cavalier seldjoukide"), ("⚓", "Marin ottoman"), ("🦅", "Aigle")]),
    "arabe": dict(nom=("Monde arabe", "Arab world", "العالم العربي"), flag="🏜️",
                  avatars=[("🏜️", "Cavalier bédouin"), ("🦅", "Faucon"), ("🐎", "Cheval arabe"), ("🦁", "Lion du désert")]),
    # ---- Afrique subsaharienne
    "afriquesud": dict(nom=("Afrique du Sud (Zoulou)", "South Africa (Zulu)", "جنوب أفريقيا (الزولو)"), flag="🇿🇦",
                       avatars=[("🛡️", "Guerrier zoulou"), ("🔱", "Chef de régiment"), ("🐆", "Léopard"), ("🦁", "Lion")]),
    "ghana": dict(nom=("Ghana (Ashanti)", "Ghana (Ashanti)", "غانا (الأشانتي)"), flag="🇬🇭",
                  avatars=[("⚔️", "Guerrier ashanti"), ("🛡️", "Porteur de bouclier"), ("🕷️", "Anansi"), ("🦅", "Aigle")]),
    "mali": dict(nom=("Mali", "Mali", "مالي"), flag="🇲🇱",
                 avatars=[("🏹", "Chasseur mandingue"), ("🐎", "Cavalier du Sahel"), ("🦁", "Lion du Mali"), ("🥁", "Griot-guerrier")]),
    # ---- Europe
    "france": dict(nom=("France", "France", "فرنسا"), flag="🇫🇷",
                   avatars=[("⚔️", "Guerrier gaulois"), ("🏰", "Chevalier"), ("🤺", "Mousquetaire"), ("🐓", "Coq gaulois")]),
    "grece": dict(nom=("Grèce", "Greece", "اليونان"), flag="🇬🇷",
                  avatars=[("🛡️", "Hoplite spartiate"), ("🏛️", "Stratège d'Athènes"), ("🐂", "Minotaure"), ("🦄", "Pégase")]),
    "italie": dict(nom=("Italie (Rome)", "Italy (Rome)", "إيطاليا (روما)"), flag="🇮🇹",
                   avatars=[("🛡️", "Légionnaire"), ("⚔️", "Gladiateur"), ("🪖", "Centurion"), ("🐺", "Louve capitoline")]),
    "scandinavie": dict(nom=("Scandinavie", "Scandinavia", "الدول الإسكندنافية"), flag="🇳🇴",
                        avatars=[("⚔️", "Guerrier viking"), ("🪓", "Berserker"), ("⚡", "Valkyrie"), ("🐺", "Loup Fenrir")]),
    "irlande": dict(nom=("Irlande et Écosse", "Ireland & Scotland", "أيرلندا واسكتلندا"), flag="🇮🇪",
                    avatars=[("🏔️", "Highlander"), ("⚔️", "Guerrier celte"), ("🗡️", "Cú Chulainn"), ("🐕", "Chien-loup irlandais")]),
    "angleterre": dict(nom=("Angleterre et Pays de Galles", "England & Wales", "إنجلترا وويلز"), flag="🇬🇧",
                       avatars=[("🏰", "Chevalier de la Table ronde"), ("🏹", "Archer anglais"), ("🐉", "Dragon gallois"), ("🦁", "Lion")]),
    "espagne": dict(nom=("Espagne", "Spain", "إسبانيا"), flag="🇪🇸",
                    avatars=[("⚔️", "Chevalier du Cid"), ("🐎", "Cavalier andalou"), ("🐂", "Taureau ibérique"), ("🦅", "Aigle impérial")]),
    "russie": dict(nom=("Russie", "Russia", "روسيا"), flag="🇷🇺",
                   avatars=[("🛡️", "Bogatyr"), ("🐎", "Cosaque"), ("🐻", "Ours russe"), ("🔥", "Oiseau de feu")]),
    # ---- Amériques et Océanie
    "mexique": dict(nom=("Mexique", "Mexico", "المكسيك"), flag="🇲🇽",
                    avatars=[("🦅", "Guerrier aigle"), ("🐆", "Guerrier jaguar"), ("🗿", "Guerrier maya"), ("🐍", "Serpent à plumes")]),
    "perou": dict(nom=("Pérou", "Peru", "بيرو"), flag="🇵🇪",
                  avatars=[("🛡️", "Guerrier inca"), ("🦅", "Condor"), ("🐆", "Puma"), ("🦙", "Lama de montagne")]),
    "etatsunis": dict(nom=("États-Unis", "United States", "الولايات المتحدة"), flag="🇺🇸",
                      avatars=[("🤠", "Cowboy"), ("⭐", "Shérif"), ("🦬", "Bison"), ("🦅", "Aigle à tête blanche")]),
    "bresil": dict(nom=("Brésil", "Brazil", "البرازيل"), flag="🇧🇷",
                   avatars=[("🥋", "Capoeiriste"), ("🐆", "Jaguar"), ("🌳", "Curupira"), ("🐬", "Boto")]),
    "caraibes": dict(nom=("Caraïbes", "Caribbean", "الكاريبي"), flag="🏴‍☠️",
                     avatars=[("🏴‍☠️", "Pirate"), ("🗡️", "Corsaire"), ("⚓", "Capitaine"), ("🦜", "Perroquet de bord")]),
    "polynesie": dict(nom=("Polynésie", "Polynesia", "بولينيزيا"), flag="🌺",
                      avatars=[("🗡️", "Guerrier polynésien"), ("🦈", "Requin gardien"), ("🗿", "Tiki gardien"), ("🐢", "Tortue de mer")]),
    # ---- Brain : le laboratoire du savant fou (thème de l'application Brain)
    "brain": dict(nom=("Laboratoire Brain", "Brain Lab", "مختبر برين"), flag="🧠",
                  avatars=[("🧑‍🔬", "Professeur fou"), ("🧠", "Cerveau"), ("🤖", "Assistant robot"), ("⚡", "Éclair")]),
}


def _t(pays, fr, en, ar, type_, fond, clair, fort):
    """Un thème : pays, nom (fr, en, ar), type (guerrier / animal / folklore), 3 couleurs (fond sombre, accent clair, accent fort)."""
    return dict(pays=pays, nom=(fr, en, ar), type=type_, couleurs=(fond, clair, fort))


# id (lettres minuscules seulement) -> thème
THEMES = {
    # ---- Asie
    "samourai": _t("japon", "Samouraï et Ninja", "Samurai & Ninja", "الساموراي والنينجا", "guerrier", "#14090b", "#F0CF8A", "#a3121c"),
    "yokai": _t("japon", "Yokai", "Yokai", "اليوكاي", "folklore", "#2a0f06", "#ffb067", "#e8590c"),
    "generalchine": _t("chine", "Général impérial", "Imperial General", "القائد الإمبراطوري", "guerrier", "#2b1606", "#f2c14e", "#c0392b"),
    "dragonchine": _t("chine", "Dragon chinois", "Chinese Dragon", "التنين الصيني", "folklore", "#2a0508", "#f0cf8a", "#d42a2f"),
    "rajput": _t("inde", "Guerrier rajput", "Rajput Warrior", "المحارب الراجبوتي", "guerrier", "#2a0f0a", "#ffb347", "#e4572e"),
    "elephantinde": _t("inde", "Éléphant et tigre", "Elephant & Tiger", "الفيل والنمر", "animal", "#0a2a2a", "#f4d35e", "#ee6c4d"),
    "joseon": _t("coree", "Guerrier Joseon", "Joseon Warrior", "محارب جوسون", "guerrier", "#0d1b33", "#f4efe4", "#cd2e3a"),
    "haetae": _t("coree", "Haetae et tigre", "Haetae & Tiger", "الهيتاي والنمر", "folklore", "#1a1a2e", "#ffd166", "#0047a0"),
    "mongol": _t("mongolie", "Cavalier mongol", "Mongol Horseman", "الفارس المغولي", "guerrier", "#0f1d2c", "#f0e0b0", "#2b7bb9"),
    # ---- Maghreb, Égypte, Moyen-Orient
    "carthage": _t("tunisie", "Carthage", "Carthage", "قرطاج", "guerrier", "#1f0a1f", "#e8c15a", "#8e2f8f"),
    "numide": _t("algerie", "Numide et Touareg", "Numidian & Tuareg", "النوميدي والطارقي", "guerrier", "#1b1409", "#e6c07b", "#2f5aa8"),
    "almoravide": _t("maroc", "Almoravide", "Almoravid", "المرابطي", "guerrier", "#1d0b0b", "#e9d8a6", "#c1272d"),
    "lionatlas": _t("maroc", "Lion de l'Atlas", "Atlas Lion", "أسد الأطلس", "animal", "#14210f", "#e9c46a", "#1a8a4a"),
    "pharaon": _t("egypte", "Pharaon guerrier", "Warrior Pharaoh", "الفرعون المحارب", "guerrier", "#1c1608", "#f0d27a", "#1e6fb5"),
    "anubis": _t("egypte", "Animaux sacrés d'autrefois", "Sacred Animals of Old", "الحيوانات المقدسة قديمًا", "folklore", "#0a0a0a", "#d4af37", "#1fa6a0"),
    "immortels": _t("perse", "Immortels", "The Immortals", "الخالدون", "guerrier", "#082a30", "#f0e0a0", "#1fa6a0"),
    "simorgh": _t("perse", "Simorgh", "Simorgh", "السيمرغ", "folklore", "#14102a", "#ffd166", "#5b3fa8"),
    "janissaire": _t("turquie", "Janissaire et Seldjoukide", "Janissary & Seljuk", "الإنكشاري والسلجوقي", "guerrier", "#2a0a0a", "#f0e0c0", "#c8102e"),
    "bedouin": _t("arabe", "Cavalier du désert", "Desert Rider", "فارس الصحراء", "guerrier", "#2a1b0a", "#f0d28a", "#c27c2c"),
    # ---- Afrique subsaharienne
    "zoulou": _t("afriquesud", "Guerrier zoulou", "Zulu Warrior", "المحارب الزولوي", "guerrier", "#1d1009", "#f2b45a", "#c1440e"),
    "ashanti": _t("ghana", "Guerrier ashanti", "Ashanti Warrior", "المحارب الأشانتي", "guerrier", "#1a0f05", "#f6c453", "#1f8a4c"),
    "anansi": _t("ghana", "Anansi", "Anansi", "أنانسي", "folklore", "#14101f", "#f6c453", "#7a3db8"),
    "mandingue": _t("mali", "Chasseur-guerrier mandingue", "Mandinka Hunter-Warrior", "الصياد المحارب من الماندينغ", "guerrier", "#1d1408", "#e8b04a", "#8a3b12"),
    # ---- Europe
    "chevalier": _t("france", "Chevalier et Mousquetaire", "Knight & Musketeer", "الفارس والمسكيتير", "guerrier", "#0a1230", "#f0d78c", "#2a4fb0"),
    "coqgaulois": _t("france", "Coq gaulois", "Gallic Rooster", "الديك الغالي", "animal", "#0b1530", "#f1ece0", "#d6202a"),
    "spartiate": _t("grece", "Spartiate", "Spartan", "الإسبرطي", "guerrier", "#1a0a0a", "#e0b36a", "#a4161a"),
    "minotaure": _t("grece", "Mythes grecs", "Greek Myths", "أساطير اليونان", "folklore", "#14213d", "#f2e8cf", "#b5651d"),
    "legionnaire": _t("italie", "Légion romaine", "Roman Legion", "الفيلق الروماني", "guerrier", "#2c0a0c", "#d9b44a", "#b02a30"),
    "louve": _t("italie", "Louve romaine", "Roman She-Wolf", "الذئبة الرومانية", "animal", "#1c1f26", "#c9b48a", "#8c2f39"),
    "viking": _t("scandinavie", "Viking", "Viking", "الفايكنغ", "guerrier", "#0e1a22", "#bcd0dc", "#b5651d"),
    "fenrir": _t("scandinavie", "Mythes nordiques", "Norse Myths", "أساطير الشمال", "folklore", "#0b0f14", "#9fb7c9", "#4a6fa5"),
    "celte": _t("irlande", "Celte et Highlander", "Celt & Highlander", "السلتي والمرتفعات", "guerrier", "#0b1f14", "#cfe0b8", "#2f7a4a"),
    "arthur": _t("angleterre", "Chevalier d'Arthur", "Arthur's Knight", "فارس الملك آرثر", "guerrier", "#101828", "#e5e0d0", "#9b1c1c"),
    "dragongallois": _t("angleterre", "Dragon gallois", "Welsh Dragon", "التنين الويلزي", "folklore", "#0a1f12", "#f1e9d2", "#c8102e"),
    "cid": _t("espagne", "Chevalier du Cid", "Knight of El Cid", "فارس السيد", "guerrier", "#2a0a0a", "#f2c75c", "#aa151b"),
    "taureau": _t("espagne", "Taureau", "Bull", "الثور", "animal", "#150f0a", "#f2c75c", "#c60b1e"),
    "cosaque": _t("russie", "Cosaque", "Cossack", "القوزاقي", "guerrier", "#14100a", "#e2c27a", "#8b1e1e"),
    "bogatyr": _t("russie", "Bogatyr", "Bogatyr", "البوغاتير", "folklore", "#220e0e", "#d4af37", "#b22222"),
    # ---- Amériques et Océanie
    "aztec": _t("mexique", "Aztèque et Maya", "Aztec & Maya", "الأزتيك والمايا", "guerrier", "#0b2a22", "#f0c75e", "#c8452d"),
    "inca": _t("perou", "Guerrier inca", "Inca Warrior", "محارب الإنكا", "guerrier", "#1d1209", "#f0c75e", "#b3392b"),
    "condorpuma": _t("perou", "Condor et puma", "Condor & Puma", "الكوندور والبوما", "animal", "#0f1d2a", "#f1e6c8", "#8a5a2b"),
    "farwest": _t("etatsunis", "Far West", "Wild West", "الغرب الأمريكي", "guerrier", "#25140a", "#e8c590", "#b5651d"),
    "capoeira": _t("bresil", "Capoeira", "Capoeira", "الكابويرا", "guerrier", "#06221a", "#f7e04a", "#1b6ec2"),
    "curupira": _t("bresil", "Curupira", "Curupira", "كوروبيرا", "folklore", "#0a2a12", "#b6e36a", "#c8452d"),
    "pirates": _t("caraibes", "Pirates", "Pirates", "القراصنة", "guerrier", "#0b1c2c", "#e9d8a6", "#9b2226"),
    "polynesien": _t("polynesie", "Guerrier des îles", "Island Warrior", "محارب الجزر", "guerrier", "#06242a", "#f2d4a0", "#1aa6b0"),
    # ---- Brain
    "brain": _t("brain", "Savant fou", "Mad Scientist", "العالم المجنون", "science", "#0e1a1c", "#9cf06b", "#7c3aed"),
}


# --------------------------------------------------------------------------- #
# Couleurs : 3 couleurs de base -> toutes les couleurs du site, pour chaque variante
# --------------------------------------------------------------------------- #
def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _hex(c):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v))) for v in c)


def _mix(a, b, k):
    """Mélange a (1-k) + b (k)."""
    ra, rb = _rgb(a), _rgb(b)
    return _hex([x * (1 - k) + y * k for x, y in zip(ra, rb)])


def _luminance(h):
    r, g, b = [v / 255 for v in _rgb(h)]
    f = lambda c: c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4
    return .2126 * f(r) + .7152 * f(g) + .0722 * f(b)


def _contraste(a, b):
    """Rapport de contraste WCAG entre deux couleurs (1 = identiques, 21 = noir sur blanc)."""
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + .05) / (lo + .05)


def _assez_sombre(couleur, texte="#FFFFFF", mini=4.0):
    """Assombrit la couleur jusqu'à ce que le texte clair posé dessus (boutons) reste lisible."""
    while _contraste(couleur, texte) < mini:
        couleur = _mix(couleur, "#000000", .08)
    return couleur


def _triplet(h):
    """'#a3121c' -> '163,18,28' (pour rgba(var(--red-rgb), .4) dans le CSS)."""
    return ",".join(str(v) for v in _rgb(h))


def palette(theme_id: str, variant: str = DEFAULT_VARIANT) -> dict:
    """Couleurs du site : bg_from, bg_to, ink (champs), txt, txt_soft, gold (accent clair), gold2 (cadres),
    red (accent fort), red_bright, red_deep, red_dark, bar_from, bar_to."""
    fond, clair, fort = THEMES[theme_id]["couleurs"]
    if variant == "nuit":                       # plus sombre
        fond = _mix(fond, "#000000", .45)
    elif variant == "eclat":                    # accents plus lumineux
        clair, fort = _mix(clair, "#ffffff", .25), _mix(fort, "#ffffff", .18)
    fort = _assez_sombre(fort, "#FFFFFF", 4.0)  # accent des boutons : le texte blanc reste lisible (même en variante éclat)
    bg_from, bg_to = _mix(fond, fort, .35), fond
    return {
        "bg_from": bg_from, "bg_to": bg_to, "ink": _mix(fond, "#000000", .35),
        "txt": "#FFF6E0", "txt_soft": _mix("#FFF6E0", clair, .15),      # texte toujours très clair (lisibilité)
        "gold": clair, "gold2": _mix(clair, fond, .2),
        "red": fort, "red_bright": _assez_sombre(_mix(fort, "#ffffff", .22), "#FFFFFF", 3.2),
        "red_deep": _mix(fort, "#000000", .18), "red_dark": _mix(fort, "#000000", .55),
        "bar_from": _mix(bg_from, "#000000", .28), "bar_to": _mix(bg_to, "#000000", .15),
    }


# --------------------------------------------------------------------------- #
# Avatars
# --------------------------------------------------------------------------- #
def avatar_presets() -> dict:
    """Avatars de tous les pays, au format de avatar.PRESETS : {"japon_1": (emoji, couleur 1, couleur 2)}."""
    out = {}
    for pays, info in COUNTRIES.items():
        premier = next(tid for tid, th in THEMES.items() if th["pays"] == pays)
        fond, _clair, fort = THEMES[premier]["couleurs"]
        for i, (emoji, _nom) in enumerate(info["avatars"], 1):
            out[f"{pays}_{i}"] = (emoji, fort, _mix(fond, "#000000", .3))
    return out


def theme_avatar_ids(user: dict) -> list:
    """Avatars du pays du thème choisi (affichés en premier dans « Mon avatar »). Sans thème choisi : ceux du laboratoire Brain."""
    load_user_theme(user)
    tid, _ = get_choice()
    if tid is None:
        tid = DEFAULT_THEME                      # thème standard : les avatars du laboratoire
    pays = THEMES[tid]["pays"]
    return [f"{pays}_{i}" for i in range(1, len(COUNTRIES[pays]["avatars"]) + 1)]


def seal_for(user: dict) -> str:
    """Sceau de la barre de navigation : « 🧠 » pour le thème standard (Brain), « 侍 » pour le thème samouraï,
    sinon le 1er avatar du pays."""
    load_user_theme(user)
    tid, _ = get_choice()
    if tid is None or tid == DEFAULT_THEME:
        return "🧠"
    if tid == "samourai":
        return "侍"
    return COUNTRIES[THEMES[tid]["pays"]]["avatars"][0][0]


# --------------------------------------------------------------------------- #
# Fonds d'écran et CSS du thème
# --------------------------------------------------------------------------- #
def background_path(theme_id: str, slot: str):
    for ext in ("webp", "jpg", "jpeg", "png"):
        p = ASSETS / theme_id / f"{slot}.{ext}"
        if p.exists():
            return p
    return None


DEFAULT_THEME = "brain"        # thème standard de l'application (laboratoire du savant fou)
MAX_BG_WIDTH = 1280          # largeur maximale de l'image envoyée au navigateur
MAX_BG_BYTES = 400 * 1024    # au-delà, l'image est réduite automatiquement


def _light_image(p: Path) -> tuple:
    """(octets, type MIME) de l'image de fond. Une image trop lourde (plusieurs Mo) est réduite avant d'être intégrée
    à la page : sinon le CSS devient énorme et le navigateur n'affiche pas le fond."""
    mime = {"webp": "image/webp", "png": "image/png"}.get(p.suffix[1:], "image/jpeg")
    data = p.read_bytes()
    if len(data) <= MAX_BG_BYTES:
        return data, mime
    try:
        import io
        from PIL import Image
        im = Image.open(io.BytesIO(data)).convert("RGB")
        if im.width > MAX_BG_WIDTH:
            im = im.resize((MAX_BG_WIDTH, round(im.height * MAX_BG_WIDTH / im.width)), Image.LANCZOS)
        for q in (80, 72, 64, 56):
            buf = io.BytesIO()
            im.save(buf, "WEBP", quality=q, method=4)
            if buf.tell() <= MAX_BG_BYTES or q == 56:
                return buf.getvalue(), "image/webp"
    except Exception:                       # Pillow absent ou image illisible : on garde l'image d'origine
        pass
    return data, mime


def _background_css(p) -> str:
    """CSS du fond d'écran (image sombre par-dessus pour garder le texte lisible) ; chaîne vide s'il n'y a pas d'image."""
    if p is None:
        return ""
    data, mime = _light_image(p)
    uri = f"data:{mime};base64," + base64.b64encode(data).decode()
    # Le fond est dessiné sur un calque fixe de la taille de la FENÊTRE (et non sur .stApp : sur une page longue,
    # .stApp est plus haut que l'écran et l'image devenait énorme et décentrée).
    return (".stApp{isolation:isolate;}"
            ".stApp::before{content:'';position:fixed;top:0;left:0;width:100vw;height:100vh;height:100dvh;"
            "z-index:-1;pointer-events:none;"
            f"background:linear-gradient(rgba(0,0,0,.55),rgba(0,0,0,.70)),url({uri}) center center/cover no-repeat,var(--bg2);}}"
            # fenêtre plus haute que 16:9 (écran étroit, téléphone) : toute la largeur de l'image, sans l'agrandir
            "@media (max-aspect-ratio: 16/9){.stApp::before{background-size:100% 100%,100% auto,auto;"
            "background-position:0 0,center center,0 0;}}")


@st.cache_data(show_spinner=False)
def _theme_css(theme_id: str, variant: str, slot: str, mtime: float) -> str:
    """CSS du thème : redéfinit les variables de couleurs de navbar.py (donc tout le site change) + image de fond."""
    c = palette(theme_id, variant)
    variables = (f"--bg1:{c['bg_from']};--bg2:{c['bg_to']};--field:{c['ink']};"
                 f"--txt:{c['txt']};--txt-soft:{c['txt_soft']};--gold:{c['gold']};--gold2:{c['gold2']};"
                 f"--red:{c['red']};--red-bright:{c['red_bright']};--red-deep:{c['red_deep']};"
                 f"--red-rgb:{_triplet(c['red'])};--red-bright-rgb:{_triplet(c['red_bright'])};"
                 f"--gold-rgb:{_triplet(c['gold'])};--gold2-rgb:{_triplet(c['gold2'])};"
                 f"--red-dark-rgb:{_triplet(c['red_dark'])};--bar1:{c['bar_from']};--bar2:{c['bar_to']};")
    css = f":root{{{variables}}}"
    css += _background_css(background_path(theme_id, slot))
    return f"<style>{css}</style>"


def load_user_theme(user: dict) -> None:
    """Charge le thème enregistré du compte connecté (une fois par compte : un autre compte ne voit jamais ce thème)."""
    if st.session_state.get("theme_user") == user["id"]:
        return
    tid, _, var = (get_theme(user["username"]) or "").partition(":")
    st.session_state["theme_id"] = tid if tid in THEMES else None
    st.session_state["theme_variant"] = var if var in VARIANTS else DEFAULT_VARIANT
    st.session_state["theme_user"] = user["id"]


def slot_for_page(page: str) -> str:
    """Fond à afficher : salle d'attente (room), partie (game) ou tableau de bord. La page de connexion n'a pas de thème."""
    if page == "dashboard":
        return {"lobby": "room", "game": "game"}.get(st.session_state.get("dash_page"), "dashboard")
    return "dashboard"


def get_choice() -> tuple:
    """(thème, variante) choisis, lus dans st.session_state (chargés depuis la base par load_user_theme)."""
    tid = st.session_state.get("theme_id")
    var = st.session_state.get("theme_variant", DEFAULT_VARIANT)
    return (tid if tid in THEMES else None), (var if var in VARIANTS else DEFAULT_VARIANT)


def apply_theme(user: dict | None = None, slot: str = "dashboard") -> None:
    """Applique les couleurs et le fond du thème choisi. Sans thème choisi, c'est le thème standard de Brain (le laboratoire).
    À appeler après render_navbar()."""
    if user is not None:
        load_user_theme(user)
    tid, var = get_choice()
    if tid is None:
        tid, var = DEFAULT_THEME, DEFAULT_VARIANT
    p = background_path(tid, slot)
    st.markdown(_theme_css(tid, var, slot, p.stat().st_mtime if p else 0.0), unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Écran de choix (page « Mon profil ») et textes
# --------------------------------------------------------------------------- #
UI = {
    "fr": dict(title="Thème du site", none="Standard (laboratoire Brain)", country="Pays", theme="Thème",
               variant="Couleurs", apply="Appliquer le thème", applied="Thème enregistré : {name}.",
               avatars_first="Les avatars de ton thème sont affichés en premier.",
               avatars_pick="Avatars de ce pays (clique pour en prendre un)", avatar_saved="Avatar enregistré : {name}.",
               variants=dict(classique="Classique", nuit="Nuit", eclat="Éclat"),
               types=dict(guerrier="Guerrier", animal="Animal", folklore="Folklore", science="Science")),
    "en": dict(title="Site theme", none="Standard (Brain lab)", country="Country", theme="Theme",
               variant="Colors", apply="Apply theme", applied="Theme saved: {name}.",
               avatars_first="The avatars of your theme are shown first.",
               avatars_pick="Avatars of this country (click to pick one)", avatar_saved="Avatar saved: {name}.",
               variants=dict(classique="Classic", nuit="Night", eclat="Bright"),
               types=dict(guerrier="Warrior", animal="Animal", folklore="Folklore", science="Science")),
    "ar": dict(title="سمة الموقع", none="القياسي (مختبر برين)", country="البلد", theme="السمة",
               variant="الألوان", apply="تطبيق السمة", applied="تم حفظ السمة: {name}.",
               avatars_first="صور سمتك الرمزية تظهر أولًا.",
               avatars_pick="الصور الرمزية لهذا البلد (اضغط لاختيار واحدة)", avatar_saved="تم حفظ الصورة الرمزية: {name}.",
               variants=dict(classique="كلاسيكي", nuit="ليلي", eclat="لامع"),
               types=dict(guerrier="محارب", animal="حيوان", folklore="فولكلور", science="علم")),
}


def ui_text(key: str):
    """Texte de l'interface des thèmes dans la langue choisie (ex. ui_text("avatars_first"))."""
    return UI.get(get_lang(), UI["fr"])[key]


def theme_picker(user: dict) -> None:
    load_user_theme(user)
    lang = get_lang() if get_lang() in UI else "fr"
    ui, li = UI[lang], LANG_INDEX[lang]
    st.subheader(ui["title"])

    flash = st.session_state.pop("theme_flash", None)
    if flash:
        (st.success if flash[0] else st.error)(flash[1])

    tid, var = get_choice()
    pays_actuel = THEMES[tid]["pays"] if tid and tid != DEFAULT_THEME else None     # Brain = le thème standard
    options = [None] + [c for c in COUNTRIES if c != DEFAULT_THEME]
    pays = st.selectbox(ui["country"], options, index=options.index(pays_actuel),
                        format_func=lambda p: ui["none"] if p is None else f"{COUNTRIES[p]['flag']} {COUNTRIES[p]['nom'][li]}",
                        key="theme_pick_country")
    if pays is None:
        choix, variante = None, DEFAULT_VARIANT
    else:
        ids = [k for k, v in THEMES.items() if v["pays"] == pays]
        choix = st.radio(ui["theme"], ids, index=ids.index(tid) if tid in ids else 0, horizontal=True,
                         format_func=lambda k: f"{THEMES[k]['nom'][li]} · {ui['types'][THEMES[k]['type']]}",
                         key=f"theme_pick_theme_{pays}")
        variante = st.radio(ui["variant"], VARIANTS, index=VARIANTS.index(var), horizontal=True,
                            format_func=lambda v: ui["variants"][v], key="theme_pick_variant")
        c = palette(choix, variante)
        st.markdown("".join(f'<span style="display:inline-block;width:34px;height:34px;border-radius:8px;margin-right:6px;'
                            f'border:1px solid #fff4;background:{c[k]}"></span>'
                            for k in ("bg_from", "bg_to", "gold", "red", "red_bright")), unsafe_allow_html=True)
        # les 4 avatars du pays (Samouraï, Ninja, Kitsune, Oni pour le Japon...) : visibles et cliquables tout de suite,
        # sans attendre « Appliquer le thème »
        st.write(ui["avatars_pick"])
        actuel_avatar = get_avatar(user["username"])
        cols = st.columns(4)
        for i, (col, (emoji, nom_avatar)) in enumerate(zip(cols, COUNTRIES[pays]["avatars"]), 1):
            pid = f"{pays}_{i}"
            if col.button(f"{emoji} ✓" if actuel_avatar == f"preset:{pid}" else emoji, key=f"tp_av_{pid}",
                          help=nom_avatar, use_container_width=True):
                ok_av, msg_av = set_avatar(user["username"], f"preset:{pid}")
                st.session_state["theme_flash"] = (ok_av, ui["avatar_saved"].format(name=nom_avatar) if ok_av else msg_av)
                st.rerun()
            col.caption(nom_avatar)
    if st.button(ui["apply"], key="theme_apply", type="primary"):
        ok, msg = set_theme(user["username"], f"{choix}:{variante}" if choix else None)
        if ok:
            st.session_state["theme_id"], st.session_state["theme_variant"] = choix, variante
            nom = THEMES[choix]["nom"][li] if choix else ui["none"]
            st.session_state["theme_flash"] = (True, ui["applied"].format(name=nom))
        else:
            st.session_state["theme_flash"] = (False, msg)
        st.rerun()