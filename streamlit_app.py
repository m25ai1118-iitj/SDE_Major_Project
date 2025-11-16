import streamlit as st
import requests

# ------------------------------------------------------------
# Config
# ------------------------------------------------------------
# You can override this in .streamlit/secrets.toml if you want
API_BASE = "http://localhost:8000"

st.set_page_config(page_title="Learning MVP - Learner UI", layout="centered")
st.title("📚 Learning Pipeline MVP – Learner")

# ------------------------------------------------------------
# Session state
# ------------------------------------------------------------
if "session_id" not in st.session_state:
    st.session_state.session_id = None

if "questions" not in st.session_state:
    st.session_state.questions = None

if "user_name" not in st.session_state:
    st.session_state.user_name = "student1"

if "topic" not in st.session_state:
    st.session_state.topic = "math"

if "num_questions" not in st.session_state:
    st.session_state.num_questions = 6


# ------------------------------------------------------------
# Helper functions
# ------------------------------------------------------------
def start_new_session(user_name: str, topic: str, num_questions: int):
    """Call backend to start a new session and store questions."""
    if not user_name:
        user_name = "student1"

    payload = {
        "user_name": user_name,
        "topic": topic,
        "num_questions": num_questions,
    }

    resp = requests.post(f"{API_BASE}/start-session", json=payload, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    session_id = data.get("session_id")
    st.session_state.session_id = session_id

    # Fetch generated questions
    qresp = requests.get(f"{API_BASE}/session/{session_id}", timeout=15)
    qresp.raise_for_status()
    questions = qresp.json()

    st.session_state.questions = questions

def submit_answers(answers_dict):
    """Submit answers for current session to backend."""
    payload = {
        "session_id": st.session_state.session_id,
        "answers": [
            {"question_id": int(qid), "selected": ans}
            for qid, ans in answers_dict.items()
        ],
    }
    resp = requests.post(f"{API_BASE}/submit", json=payload, timeout=15)
    resp.raise_for_status()
    return resp.json()


# ------------------------------------------------------------
# Controls – Topic & Question count
# ------------------------------------------------------------
st.subheader("Start / Reset Session")

# user name field
user_name = st.text_input("User name", value=st.session_state.user_name)

col1, col2 = st.columns(2)
with col1:
    topic = st.text_input("Topic", value=st.session_state.topic)
with col2:
    num_questions = st.number_input(
        "Number of questions",
        min_value=1,
        max_value=20,
        value=st.session_state.num_questions,
    )

if st.button("Start new session"):
    try:
        st.session_state.user_name = user_name.strip() or "student1"
        st.session_state.topic = topic.strip()
        st.session_state.num_questions = int(num_questions)

        start_new_session(
            st.session_state.user_name,
            st.session_state.topic,
            st.session_state.num_questions,
        )

        st.success(
            f"Session started for user '{st.session_state.user_name}' "
            f"(ID = {st.session_state.session_id})"
        )
    except requests.exceptions.RequestException as e:
        st.error(f"Error contacting backend: {e}")
    except Exception as e:
        st.error(f"Unexpected error starting session: {e}")

st.markdown("---")

# ------------------------------------------------------------
# Question Display & Submission
# ------------------------------------------------------------
questions = st.session_state.questions

if not questions:
    st.info("No active session yet. Click **Start new session** above.")
    st.stop()

st.subheader("Answer the questions")

answers = {}

for idx, q in enumerate(questions, start=1):
    # Safe access to fields returned by backend
    q_id = q.get("id")
    q_text = q.get("text", "")

    option_a = q.get("option_a")
    option_b = q.get("option_b")
    option_c = q.get("option_c")
    option_d = q.get("option_d")

    # Display Q1, Q2, ... instead of DB id
    st.markdown(f"### Q{idx}: {q_text}")

    # Build an ordered dict of options
    opts_map = {
        "A": option_a,
        "B": option_b,
        "C": option_c,
        "D": option_d,
    }

    # Labels for radio (only not-None options)
    labels = [f"{key}: {val}" for key, val in opts_map.items() if val is not None]

    # Add placeholder to avoid auto-selecting A
    placeholder = "-- Select an answer --"
    radio_options = [placeholder] + labels

    selected = st.radio(
        f"Select answer for question {idx}",
        radio_options,
        key=f"q_{q_id}",
    )

    if selected and selected != placeholder:
        # Extract just "A" / "B" / "C" / "D"
        choice_letter = selected.split(":", 1)[0].strip()
        answers[q_id] = choice_letter

st.markdown("---")

if st.button("Submit Answers"):
    if not answers:
        st.warning("You have not selected any answers yet.")
    else:
        try:
            result = submit_answers(answers)
            inserted = result.get("inserted", 0)
            st.success(
                f"Answers submitted successfully for user '{st.session_state.user_name}'. "
                f"{inserted} responses stored."
            )
            # If you don't want raw JSON, remove the next line
            # st.json(result)
        except requests.exceptions.RequestException as e:
            st.error(f"Error submitting answers: {e}")
        except Exception as e:
            st.error(f"Unexpected error when submitting: {e}")
