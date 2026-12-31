"""The Improve and Dashboard tabs."""
import pandas as pd
import plotly.express as px
import streamlit as st

from . import database, evaluation, improvement
from .feedback import SOURCES, list_feedback
from .llm import LLMError


def improve_tab(client, path):
    concepts = {c["id"]: c for c in database.list_all_concepts(path)}
    if not concepts:
        st.write("Generate and rate a concept first.")
        return
    cid = st.selectbox(
        "Concept to improve", list(concepts), key="improve",
        format_func=lambda i: f"{concepts[i]['data']['title']} (idea {i})")
    rows = evaluation.evidence(path, concepts[cid])
    if not rows:
        st.warning("No real evidence yet, so this is a dry run using all feedback.")
        rows = list_feedback(path, cid)
    if st.button("Summarise feedback") and rows:
        try:
            st.session_state[f"themes-{cid}"] = evaluation.themes(client, rows)
        except LLMError as error:
            st.error(str(error))
    found = st.session_state.get(f"themes-{cid}")
    if found:
        st.text(f"Praise: {', '.join(found.praise)}")
        st.text(f"Complaints: {', '.join(found.complaints)}")
    change = st.text_input("Change to try", found.suggested_change if found else "")
    if st.button("Generate improved concept"):
        players = {p["id"]: p for p in database.list_players(path)}
        reason = ", ".join(found.complaints) if found else "Entered by hand"
        try:
            improvement.propose(client, path, players[concepts[cid]["player_id"]],
                                concepts[cid], change, reason)
            st.success("Saved. Now collect feedback on the new concept.")
        except (LLMError, ValueError) as error:
            st.error(str(error))


def dashboard_tab(path):
    players = database.list_players(path)
    concepts = database.list_all_concepts(path)
    a, b = st.columns(2)
    a.metric("Players", len(players))
    b.metric("Concepts", len(concepts))
    source = st.radio("Feedback source", SOURCES, horizontal=True)
    if source != "real":
        st.warning(f"Showing {source} data. It is not evidence about players.")
    table = []
    for concept in reversed(concepts):
        rows = [r for r in list_feedback(path, concept["id"]) if r["source"] == source]
        if rows and not (source == "real" and concept["is_demo"]):
            table.append({"concept": f"Idea {concept['id']}",
                          **evaluation.metrics(rows)})
    if table:
        frame = pd.DataFrame(table)
        st.plotly_chart(px.bar(
            frame, x="concept", y=list(evaluation.RATINGS), barmode="group",
            range_y=[0, 5], title="Average ratings"))
        st.plotly_chart(px.line(
            frame, x="concept", y="overall", markers=True, range_y=[0, 5],
            title="Overall score across ideas"))
        st.dataframe(frame, hide_index=True)
    else:
        st.write("No feedback from this source yet.")
    st.subheader("Improvement history")
    history = database.list_experiments(path)
    for experiment in history:
        improvement.decide(path, experiment)
    if history:
        st.dataframe(database.list_experiments(path), hide_index=True)
        st.caption(f"Decided once both versions have {evaluation.MIN_RESPONSES} real "
                   f"ratings. Accepted needs a gain of {evaluation.MIN_GAIN}.")
    else:
        st.write("No experiments yet.")
