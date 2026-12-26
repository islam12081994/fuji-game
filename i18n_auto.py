"""
i18n_auto.py - ajoute de nombreuses langues à l'application.
Français, anglais et arabe restent écrits à la main. Les autres sont traduites par l'IA (Groq) au premier
choix, puis gardées dans locales/<code>.json (tu peux corriger ces fichiers à la main).
Pour ajouter une langue : une ligne dans AUTRES, avec « code|nom natif|nom anglais ».
"""
import json
import os
import re
import time
from pathlib import Path

import streamlit as st

import themes
import xp
from i18n import DEFAUT, LANGUES, LANGUES_IA, TEXTES, get_lang
from user import questions_ai

DOSSIER = Path(__file__).parent / "locales"
LOT = 40

AUTRES = """
es|Español|Spanish;de|Deutsch|German;it|Italiano|Italian;pt|Português|Portuguese;nl|Nederlands|Dutch
ca|Català|Catalan;sv|Svenska|Swedish;no|Norsk|Norwegian;da|Dansk|Danish;fi|Suomi|Finnish;is|Íslenska|Icelandic
pl|Polski|Polish;cs|Čeština|Czech;sk|Slovenčina|Slovak;hu|Magyar|Hungarian;ro|Română|Romanian
bg|Български|Bulgarian;el|Ελληνικά|Greek;sr|Српски|Serbian;hr|Hrvatski|Croatian;sl|Slovenščina|Slovenian
sq|Shqip|Albanian;uk|Українська|Ukrainian;ru|Русский|Russian;lt|Lietuvių|Lithuanian;lv|Latviešu|Latvian
et|Eesti|Estonian;ga|Gaeilge|Irish;tr|Türkçe|Turkish;az|Azərbaycanca|Azerbaijani;kk|Қазақша|Kazakh
uz|Oʻzbekcha|Uzbek;hy|Հայերեն|Armenian;ka|ქართული|Georgian;he|עברית|Hebrew;fa|فارسی|Persian;ur|اردو|Urdu
ps|پښتو|Pashto;ku|Kurdî|Kurdish;ber|ⵜⴰⵎⴰⵣⵉⵖⵜ|Tamazight in Tifinagh script;hi|हिन्दी|Hindi;bn|বাংলা|Bengali
pa|ਪੰਜਾਬੀ|Punjabi;gu|ગુજરાતી|Gujarati;mr|मराठी|Marathi;ta|தமிழ்|Tamil;te|తెలుగు|Telugu;kn|ಕನ್ನಡ|Kannada
ml|മലയാളം|Malayalam;ne|नेपाली|Nepali;si|සිංහල|Sinhala;th|ไทย|Thai;lo|ລາວ|Lao;my|မြန်မာ|Burmese
km|ខ្មែរ|Khmer;vi|Tiếng Việt|Vietnamese;id|Bahasa Indonesia|Indonesian;ms|Bahasa Melayu|Malay
tl|Filipino|Filipino;zh|简体中文|Simplified Chinese;zh-TW|繁體中文|Traditional Chinese;ja|日本語|Japanese
ko|한국어|Korean;mn|Монгол|Mongolian;sw|Kiswahili|Swahili;am|አማርኛ|Amharic;so|Soomaali|Somali;ha|Hausa|Hausa
yo|Yorùbá|Yoruba;ig|Igbo|Igbo;zu|isiZulu|Zulu;af|Afrikaans|Afrikaans
"""

for entree in AUTRES.replace("\n", ";").split(";"):
    if entree.strip():
        code, natif, anglais = entree.split("|")
        LANGUES[code] = natif
        LANGUES_IA[code] = f"{anglais} ({natif})"


def _sources() -> dict:
    """Tous les textes français de l'interface."""
    s = {f"t:{k}": v for k, v in TEXTES[DEFAUT].items()}
    s.update({f"ui:{k}": v for k, v in themes.UI[DEFAUT].items() if isinstance(v, str)})
    s.update({f"xp:{k}": v for k, v in xp.TXT[DEFAUT].items()})
    return s


def _marques(texte: str) -> list:
    """Variables {nom} et balises HTML : la traduction doit les garder à l'identique."""
    return sorted(re.findall(r"\{[^{}]*\}|<[^<>]+>", texte))


def _traduire(lot: dict, langue: str) -> dict:
    reponse = questions_ai._client().chat.completions.create(
        model=questions_ai.MODEL,
        messages=[
            {"role": "system", "content": f"Translate the values of this JSON from French to {langue}. They are "
             "user interface texts of a quiz game. Keep the keys, every {placeholder}, HTML tag, emoji and "
             "Markdown mark unchanged. Reply with JSON only."},
            {"role": "user", "content": json.dumps(lot, ensure_ascii=False)},
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
    )
    resultat = json.loads(reponse.choices[0].message.content)
    bons = {k: v for k, v in resultat.items()
            if k in lot and isinstance(v, str) and _marques(v) == _marques(lot[k])}
    if "xp:jours" in bons and len(bons["xp:jours"].split()) != 7:
        del bons["xp:jours"]
    return bons


def activer() -> None:
    """À appeler au début de chaque exécution : charge (ou crée) la traduction de la langue choisie."""
    lang = get_lang()
    if lang in ("fr", "en", "ar"):
        return
    fichier = DOSSIER / f"{lang}.json"
    try:
        deja = json.loads(fichier.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        deja = {}
    sources = _sources()
    manquantes = [k for k in sources if k not in deja]
    # Après un échec (ou des textes refusés), on attend 2 minutes avant de redemander à l'IA.
    if manquantes and time.time() >= st.session_state.get(f"trad_apres_{lang}", 0):
        barre = st.progress(0.0, text=f"🌐 {LANGUES[lang]}…")
        try:
            DOSSIER.mkdir(exist_ok=True)
            for i in range(0, len(manquantes), LOT):
                deja.update(_traduire({k: sources[k] for k in manquantes[i:i + LOT]}, LANGUES_IA[lang]))
                temporaire = fichier.with_suffix(f".{os.getpid()}.tmp")
                temporaire.write_text(json.dumps(deja, ensure_ascii=False, indent=1), encoding="utf-8")
                os.replace(temporaire, fichier)
                barre.progress(min(1.0, (i + LOT) / len(manquantes)))
        except Exception as erreur:                       # quota Groq, réseau...
            st.warning(f"Traduction incomplète, nouvel essai plus tard. ({erreur})")
        st.session_state[f"trad_apres_{lang}"] = time.time() + 120
        barre.empty()

    def partie(prefixe):
        return {k[len(prefixe):]: v for k, v in deja.items() if k.startswith(prefixe)}

    TEXTES[lang] = partie("t:")
    themes.UI[lang] = {**themes.UI[DEFAUT], **partie("ui:")}
    themes.LANG_INDEX[lang] = 1                           # noms des thèmes en anglais
    xp.TXT[lang] = {**xp.TXT[DEFAUT], **partie("xp:")}