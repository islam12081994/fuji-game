"""
xp.py - points d'expérience, niveaux, tâches du jour et calendrier.
Une seule table (xp_log) : tout le reste est calculé à partir d'elle.
"""
import calendar
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone

import streamlit as st

from authentifications import DB_PATH, get_user_id
from i18n import get_lang

TUNIS = timezone(timedelta(hours=1))        # la « journée » change à minuit, heure de Tunis
# (clé, objectif, bonus XP) : modifie ici pour changer les tâches
TACHES = (("parties", 1, 20), ("reponses", 10, 30), ("justes", 5, 40))

TXT = {
    "fr": {"titre": "Mes quêtes", "niveau": "Niveau {n}", "suite": "{a} / {b} XP vers le niveau suivant",
           "jour": "Tâches du jour", "parties": "Terminer une partie", "reponses": "Répondre à 10 questions",
           "justes": "Réussir 5 questions", "legende": "★ = une tâche terminée ce jour-là",
           "jours": "Lu Ma Me Je Ve Sa Di"},
    "en": {"titre": "My quests", "niveau": "Level {n}", "suite": "{a} / {b} XP to the next level",
           "jour": "Today's tasks", "parties": "Finish one game", "reponses": "Answer 10 questions",
           "justes": "Get 5 questions right", "legende": "★ = one task completed that day",
           "jours": "Mo Tu We Th Fr Sa Su"},
    "ar": {"titre": "مهامي", "niveau": "المستوى {n}", "suite": "{a} / {b} نقطة خبرة للمستوى التالي",
           "jour": "مهام اليوم", "parties": "أنهِ لعبة واحدة", "reponses": "أجب عن 10 أسئلة",
           "justes": "أجب بشكل صحيح عن 5 أسئلة", "legende": "★ = مهمة منجزة في ذلك اليوم",
           "jours": "إثن ثلا أرب خمي جمع سبت أحد"},
}


def _db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.execute("""CREATE TABLE IF NOT EXISTS xp_log (
        user_id INTEGER NOT NULL, game TEXT NOT NULL, question_id TEXT NOT NULL,
        day TEXT NOT NULL, pct REAL NOT NULL,
        PRIMARY KEY (user_id, game, question_id))""")
    return conn


def aujourdhui():
    return datetime.now(TUNIS).date()


def record(username: str, game: str, answers: dict) -> None:
    """Enregistre les réponses d'une partie terminée. Sans doublon, même si la page se recharge.
    Si l'hôte corrige un score, il est mis à jour (le jour d'origine est gardé)."""
    uid = get_user_id(username)
    lignes = [(uid, game, str(qid), aujourdhui().isoformat(), float(a.get("score") or 0))
              for qid, a in answers.items()
              if a.get("choice", -1) != -1 or a.get("text")]      # sans réponse = pas d'XP
    if uid is None or not lignes:
        return
    with closing(_db()) as conn:
        conn.executemany(
            "INSERT INTO xp_log VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT (user_id, game, question_id) DO UPDATE SET pct = excluded.pct", lignes)
        conn.commit()


def stats(user_id: int):
    """(XP total, {jour: progression}). Par réponse : 2 XP + 1 XP par tranche de 10 %, plus les bonus des tâches."""
    jours, parties, total = {}, {}, 0
    with closing(_db()) as conn:
        rows = conn.execute("SELECT day, game, pct FROM xp_log WHERE user_id = ?", (user_id,)).fetchall()
    for day, game, pct in rows:
        j = jours.setdefault(day, {"parties": 0, "reponses": 0, "justes": 0})
        j["reponses"] += 1
        j["justes"] += pct > 50
        parties.setdefault(day, set()).add(game)
        total += 2 + round(pct / 10)
    for day, j in jours.items():
        j["parties"] = len(parties[day])
        total += sum(bonus for cle, but, bonus in TACHES if j[cle] >= but)
    return total, jours


def niveau(total: int):
    """(niveau, XP dans le niveau, XP nécessaires). Niveau 1 -> 2 : 100 XP, puis 200, 300..."""
    n = 1
    while total >= n * 100:
        total -= n * 100
        n += 1
    return n, total, n * 100


def _calendrier(jours: dict, annee: int, mois: int, entetes: list) -> str:
    cases = "".join(f"<th>{e}</th>" for e in entetes)
    html_ = f'<table class="xp-cal"><tr>{cases}</tr>'
    for semaine in calendar.Calendar().monthdayscalendar(annee, mois):
        html_ += "<tr>"
        for d in semaine:
            if not d:
                html_ += "<td></td>"
                continue
            date = f"{annee}-{mois:02d}-{d:02d}"
            faites = sum(jours.get(date, {}).get(c, 0) >= but for c, but, _ in TACHES)
            classe = " ".join(filter(None, ["on" if faites else "", "now" if date == aujourdhui().isoformat() else ""]))
            html_ += f'<td class="{classe}">{d}<br><span>{"★" * faites or "&nbsp;"}</span></td>'
        html_ += "</tr>"
    return html_ + "</table>"


CSS = """<style>
.xp-cal{width:100%;table-layout:fixed;border-collapse:separate;border-spacing:4px;direction:ltr}
.xp-cal th,.xp-cal td{text-align:center;border:0;padding:.35rem 0;color:var(--txt,#FFF6E0)}
.xp-cal td{background:rgba(0,0,0,.55);border-radius:8px}
.xp-cal td.on{background:rgba(var(--red-rgb,200,30,45),.55)}
.xp-cal td.now{outline:2px solid var(--gold,#F0CF8A)}
.xp-cal span{color:var(--gold,#F0CF8A);font-size:.8rem}
</style>"""


def quests_page(user: dict) -> None:
    tx = TXT.get(get_lang(), TXT["fr"])
    total, jours = stats(get_user_id(user["username"]))
    n, a, b = niveau(total)
    st.title(tx["titre"])
    st.subheader(f'{tx["niveau"].format(n=n)} ({total} XP)')
    st.progress(a / b, text=tx["suite"].format(a=a, b=b))

    st.subheader(tx["jour"])
    du_jour = jours.get(aujourdhui().isoformat(), {})
    for cle, but, bonus in TACHES:
        fait = min(du_jour.get(cle, 0), but)
        st.progress(fait / but, text=f'{"✅" if fait >= but else "⬜"} {tx[cle]} : {fait}/{but} (+{bonus} XP)')

    today = aujourdhui()
    decalage = st.session_state.get("xp_mois", 0)
    annee, mois = divmod(today.year * 12 + today.month - 1 + decalage, 12)
    gauche, milieu, droite = st.columns([1, 3, 1])
    gauche.button("◀", key="xp_prev", on_click=st.session_state.__setitem__, args=("xp_mois", decalage - 1))
    milieu.markdown(f"**{mois + 1:02d} / {annee}**")
    droite.button("▶", key="xp_next", disabled=decalage >= 0,
                  on_click=st.session_state.__setitem__, args=("xp_mois", decalage + 1))
    st.markdown(CSS + _calendrier(jours, annee, mois + 1, tx["jours"].split()), unsafe_allow_html=True)
    st.caption(tx["legende"])