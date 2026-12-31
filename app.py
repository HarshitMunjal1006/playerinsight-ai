import streamlit as st

from playerinsight.config import load_settings
from playerinsight.database import add_player, init_db, list_all_concepts, list_concepts, list_players
from playerinsight import dashboard, feedback
from playerinsight.ideas import generate
from playerinsight.insights import analyse, validate
from playerinsight.llm import LLMClient, LLMError

st.set_page_config(page_title="PlayerInsight AI", layout="centered")
settings = load_settings()
init_db(settings.database_path)

st.markdown("""<style>
h1 {background: linear-gradient(90deg, #8B7CF6, #4FD1C5);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;}
.stButton button, .stFormSubmitButton button {border-radius: 999px; padding: 0.4rem 1.4rem;}
[data-testid="stExpander"], [data-testid="stForm"] {border-radius: 16px;}
</style>""", unsafe_allow_html=True)
st.title("PlayerInsight AI")
st.caption("Discover player interests → generate game ideas → test → improve")

if settings.demo_mode:
    st.warning("🚧 Work in progress. Demo mode: results are samples, not AI output.")
else:
    st.caption(f"AI model: {settings.model}")

client = LLMClient(settings)
path = settings.database_path


def run_analysis(player_id, answers):
    try:
        with st.spinner("Analysing answers"):
            analyse(client, path, player_id, answers)
        st.success("Saved. Open the Player profiles tab to see the insights.")
    except LLMError as error:
        st.error(f"{error}. The profile is saved; retry it in Player profiles.")


new_tab, profiles_tab, ideas_tab, test_tab, improve, board = st.tabs(
    ["New player", "Player profiles", "Game ideas", "Test a concept",
     "Improve", "Dashboard"])

with new_tab, st.form("onboarding"):
    if settings.demo_mode:
        st.caption("Shared demo: others may see what you type. Use made-up details.")
    nickname = st.text_input("Nickname (not your real name)", max_chars=40)
    answers = {
        "favourite_games": st.text_input("Favourite games"),
        "genres": st.multiselect("Genres you enjoy", [
            "Action", "Adventure", "RPG", "Strategy", "Puzzle", "Simulation",
            "Sports", "Racing", "Shooter", "Horror"]),
        "reasons": st.multiselect("Why do you play?", [
            "Challenge", "Story", "Competition", "Time with friends",
            "Exploration", "Creativity", "Relaxation"]),
        "platform": st.selectbox("Main platform", ["Mobile", "PC", "Console"]),
        "hours_per_week": st.slider("Hours played per week", 0, 60, 7),
        "frustrations": st.text_area("What frustrates you in games?"),
        "expectations": st.text_area("What would your ideal game feel like?"),
    }
    consent = st.checkbox(
        "I agree that my answers are stored and, when AI is on, sent to the AI provider (OpenAI or Google).")
    if st.form_submit_button("Save and analyse"):
        try:
            if not consent:
                raise ValueError("Tick the agreement box to continue.")
            validate(nickname, answers)
        except ValueError as error:
            st.error(str(error))
        else:
            run_analysis(add_player(path, nickname.strip(), answers), answers)

with profiles_tab:
    players = list_players(path)
    if not players:
        st.write("No players yet. Add one in the New player tab.")
    for player in players:
        with st.expander(f"{player['nickname']} (player {player['id']})"):
            found = player["insights"]
            if found:
                if player["is_demo"]:
                    st.warning("Demo insights, not AI analysis.")
                st.write(found["summary"])
                for key, values in found.items():
                    if key != "summary":
                        st.subheader(key.replace("_", " ").capitalize())
                        st.text(", ".join(values) or "Nothing found")
            st.caption("Original answers")
            st.json(player["answers"], expanded=False)
            if st.button("Analyse again", key=f"again-{player['id']}"):
                run_analysis(player["id"], player["answers"])
                st.button("Refresh profiles", key=f"refresh-{player['id']}")

with ideas_tab:
    ready = {p["id"]: p for p in list_players(path) if p["insights"]}
    if not ready:
        st.write("Save and analyse a player first.")
    else:
        chosen = st.selectbox(
            "Player", list(ready),
            format_func=lambda i: f"{ready[i]['nickname']} (player {i})")
        if st.button("Generate game idea"):
            try:
                with st.spinner("Designing a concept"):
                    generate(client, path, ready[chosen])
            except (LLMError, ValueError) as error:
                st.error(str(error))
        for concept in reversed(list_concepts(path, chosen)):
            data = concept["data"]
            with st.expander(f"{data['title']} (idea {concept['id']})", expanded=concept["id"] == list_concepts(path, chosen)[-1]["id"]):
                if concept["is_demo"]:
                    st.warning("Demo template, not an AI idea.")
                for key, value in data.items():
                    if key != "title":
                        st.markdown(f"**{key.replace('_', ' ').capitalize()}**")
                        st.text("\n".join(value) if isinstance(value, list) else value)
                st.caption(f"Model: {concept['model']}. Prompt: {concept['prompt_version']}")

with test_tab:
    concepts = {c["id"]: c for c in list_all_concepts(path)}
    if not concepts:
        st.write("Generate a game idea first.")
    else:
        picked = st.selectbox(
            "Concept", list(concepts),
            format_func=lambda i: f"{concepts[i]['data']['title']} (idea {i})")
        concept = concepts[picked]
        if concept["is_demo"]:
            st.warning("Demo template: ratings only check that the app works.")
        for key, value in concept["data"].items():
            if key not in ("title", "why_it_matches"):
                st.markdown(f"**{key.replace('_', ' ').capitalize()}**")
                st.text("\n".join(value) if isinstance(value, list) else value)
        labels = {
            "A real tester giving their own opinion": "real",
            "Me, just trying out the app": "practice",
        }
        with st.form("feedback"):
            who = st.radio("Who is filling this in?", list(labels), index=None)
            tester = st.text_input("Tester nickname", max_chars=40)
            ratings = {
                name: st.radio(
                    f"{name.capitalize()} (1 is low, 5 is high)", [1, 2, 3, 4, 5],
                    index=None, horizontal=True)
                for name in feedback.RATINGS
            }
            liked = st.text_area("What did you like?")
            disliked = st.text_area("What would you change?")
            agreed = st.checkbox("I agree that this feedback is stored for analysis.")
            if st.form_submit_button("Send feedback"):
                try:
                    if not agreed:
                        raise ValueError("Tick the agreement box to continue.")
                    feedback.save(path, picked, tester, labels.get(who),
                                  ratings, liked, disliked)
                    st.success("Feedback saved.")
                except ValueError as error:
                    st.error(str(error))
        saved = feedback.list_feedback(path, picked)
        counts = {s: sum(r["source"] == s for r in saved) for s in feedback.SOURCES}
        st.write(", ".join(f"{s}: {n}" for s, n in counts.items()))

with improve:
    dashboard.improve_tab(client, path)

with board:
    dashboard.dashboard_tab(path)
