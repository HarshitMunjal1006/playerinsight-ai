# PlayerInsight AI
Turns player preferences into game concepts, collects feedback on them and tracks
whether changes help. Built with Python, Streamlit, Gemini (or OpenAI) and SQLite.

## Result so far
The first batch of concepts kept reusing themes, because repeats were only checked
within one player's ideas. Prompt v2 also shows the model ideas made for other players.

| Prompt | Concepts sharing a main theme |
|---|---|
| v1 | 4 of 5 |
| v2 | 2 of 5 |

**Limits:** one run, judged by hand with AI suggestions, not blind. No real-player
ratings yet. v2 also hides a player's v1 ideas, so one old idea largely came back.

![Game concept](docs/screenshots/idea.png)
![Player insights](docs/screenshots/profile.png)

## Features
- Player profiling into motivations, interests and frustrations
- Structured game concepts with a repeat check
- Ratings labelled as real, practice or simulated
- A change is accepted only if real-tester scores improve
- Offline demo mode, clearly labelled

## Architecture
```mermaid
flowchart LR
  UI[Streamlit UI] --> S[Insights, ideas, feedback]
  S --> E[Evaluation] --> I[Improvement] --> S
  S --> L[LLM client: Gemini, OpenAI or demo]
  S --> D[(SQLite)]
```

## Run it (macOS, Python 3.10+)
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env
    pytest
    streamlit run app.py

Add `GEMINI_API_KEY` to `.env` for real AI; without a key it runs in demo mode.
Never commit `.env`. Free-tier prompts may be used by Google, so enter no personal details.

## More
Method and limits: `docs/EVALUATION.md`. Sample data in `samples/` is simulated.
Built with AI assistance.
