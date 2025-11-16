import os
import sqlite3

import altair as alt
import pandas as pd
import streamlit as st

# ---------------------
# Paths (relative to this file)
# ---------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "learning_mvp.db")
CRED_FILE = os.path.join(BASE_DIR, ".admin_creds.txt")  # username,password as plain text

st.set_page_config(page_title="Admin Dashboard - Learning MVP", layout="wide")
st.title("🔒 Admin Dashboard - Learning MVP")

DEFAULT_USER = "admin"
DEFAULT_PWD = "Project"  # initial password


# ---------------------
# Credential utilities
# ---------------------
def init_creds_file():
    """Create a default credential file if it does not exist yet."""
    if not os.path.exists(CRED_FILE):
        with open(CRED_FILE, "w", encoding="utf-8") as f:
            f.write(f"{DEFAULT_USER},{DEFAULT_PWD}\n")


def load_creds():
    """Return (username, password) from text file. Create default if missing."""
    init_creds_file()
    try:
        with open(CRED_FILE, "r", encoding="utf-8") as f:
            line = f.readline().strip()
            if "," in line:
                u, p = line.split(",", 1)
                return u, p
    except Exception:
        pass

    # fallback – recreate defaults
    with open(CRED_FILE, "w", encoding="utf-8") as f:
        f.write(f"{DEFAULT_USER},{DEFAULT_PWD}\n")
    return DEFAULT_USER, DEFAULT_PWD


def save_creds(username: str, password: str):
    """Overwrite the credential file with a single user."""
    with open(CRED_FILE, "w", encoding="utf-8") as f:
        f.write(f"{username},{password}\n")


STORED_USER, STORED_PWD = load_creds()

# ---------------------
# Auth state
# ---------------------
if "admin_authenticated" not in st.session_state:
    st.session_state.admin_authenticated = False

if "admin_username" not in st.session_state:
    st.session_state.admin_username = ""

# ---------------------
# Sidebar login / logout
# ---------------------
with st.sidebar:
    st.header("🔐 Admin Login")

    if not st.session_state.admin_authenticated:
        input_user = st.text_input("Username")
        input_pwd = st.text_input("Password", type="password")

        if st.button("Login"):
            if input_user != STORED_USER:
                st.error("User name wrong")
            elif input_pwd != STORED_PWD:
                st.error("Password incorrect")
            else:
                st.session_state.admin_authenticated = True
                st.session_state.admin_username = STORED_USER
                st.success("Login successful")
    else:
        st.success(f"Logged in as: {st.session_state.admin_username}")
        if st.button("Logout"):
            st.session_state.admin_authenticated = False
            st.session_state.admin_username = ""

# ---------------------
# Block main UI if not logged in
# ---------------------
if not st.session_state.admin_authenticated:
    st.info("Please log in to access the dashboard.")
    st.stop()

# ---------------------
# Sidebar: change credentials
# ---------------------
with st.sidebar.expander("Admin settings (change username/password)", expanded=False):
    st.markdown("To change credentials, confirm your **current password** first.")

    current_pwd = st.text_input("Current password", type="password")
    new_user = st.text_input("New username", value=STORED_USER)
    new_pwd = st.text_input("New password", type="password")
    new_pwd_confirm = st.text_input("Confirm new password", type="password")

    if st.button("Update credentials"):
        if current_pwd != STORED_PWD:
            st.error("Current password incorrect. Cannot update credentials.")
        elif not new_user:
            st.error("Username cannot be empty.")
        elif not new_pwd:
            st.error("New password cannot be empty.")
        elif new_pwd != new_pwd_confirm:
            st.error("New passwords do not match.")
        else:
            save_creds(new_user, new_pwd)
            STORED_USER, STORED_PWD = new_user, new_pwd
            st.success("Credentials updated. Use new username/password next login.")


# ---------------------
# DB helpers
# ---------------------
def connect_db():
    if not os.path.exists(DB_PATH):
        return None
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def get_all_users(con):
    cur = con.cursor()
    cur.execute("SELECT id, name, created_at FROM users ORDER BY id")
    return [dict(r) for r in cur.fetchall()]


def get_scores_per_session(con):
    cur = con.cursor()
    cur.execute(
        """
        SELECT s.id AS session_id,
               s.user_id,
               s.topic,
               COUNT(DISTINCT q.id) AS total_questions,
               SUM(
                   CASE
                       WHEN r.is_correct IS NULL THEN 0
                       WHEN r.is_correct = 1 THEN 1
                       ELSE 0
                   END
               ) AS correct_answers,
               s.created_at
        FROM sessions s
        LEFT JOIN questions q ON q.session_id = s.id
        LEFT JOIN responses r ON r.session_id = s.id AND r.question_id = q.id
        GROUP BY s.id
        ORDER BY s.created_at DESC
        """
    )
    return [dict(r) for r in cur.fetchall()]


def get_responses(con, session_id):
    cur = con.cursor()
    cur.execute(
        """
        SELECT id, question_id, selected, is_correct, created_at
        FROM responses
        WHERE session_id = ?
        ORDER BY id
        """,
        (session_id,),
    )
    return [dict(r) for r in cur.fetchall()]


# ---------------------
# Load data
# ---------------------
con = connect_db()
if con is None:
    st.warning("Database not found. Create sessions first via the learner UI.")
    st.stop()

users = get_all_users(con)
scores_rows = get_scores_per_session(con)

users_df = pd.DataFrame(users) if users else pd.DataFrame(
    columns=["id", "name", "created_at"]
)

scores_df = pd.DataFrame(scores_rows) if scores_rows else pd.DataFrame(
    columns=["session_id", "user_id", "topic", "total_questions",
             "correct_answers", "created_at"]
)

if not scores_df.empty:
    scores_df["total_questions"] = scores_df["total_questions"].fillna(0).astype(int)
    scores_df["correct_answers"] = scores_df["correct_answers"].fillna(0).astype(int)

    scores_df["score_pct"] = scores_df.apply(
        lambda r: (r["correct_answers"] / r["total_questions"] * 100)
        if r["total_questions"] > 0
        else 0,
        axis=1,
    )
else:
    scores_df["score_pct"] = []

if not scores_df.empty:
    user_agg = (
        scores_df.groupby("user_id")
        .agg(
            sessions_count=("session_id", "count"),
            total_questions=("total_questions", "sum"),
            total_correct=("correct_answers", "sum"),
            avg_score_pct=("score_pct", "mean"),
        )
        .reset_index()
    )
else:
    user_agg = pd.DataFrame(
        columns=["user_id", "sessions_count", "total_questions",
                 "total_correct", "avg_score_pct"]
    )

if not users_df.empty and not user_agg.empty:
    user_agg = user_agg.merge(
        users_df[["id", "name"]],
        left_on="user_id",
        right_on="id",
        how="left",
    )
    user_agg = user_agg.rename(columns={"name": "user"})
    user_agg = user_agg[
        ["user_id", "user", "sessions_count",
         "total_questions", "total_correct", "avg_score_pct"]
    ]
else:
    if "user" not in user_agg.columns:
        user_agg["user"] = ""


# ---------------------
# Dashboard layout
# ---------------------
st.markdown("## Overview")
col1, col2 = st.columns([3, 2])

with col1:
    st.markdown("### Users' aggregated scores")
    if user_agg.empty:
        st.info("No score data available yet.")
    else:
        disp = user_agg.copy()
        disp["avg_score_pct"] = disp["avg_score_pct"].round(2)
        st.dataframe(
            disp.sort_values("avg_score_pct", ascending=False).reset_index(drop=True),
            use_container_width=True,
        )

with col2:
    st.markdown("### Top-level metrics")
    total_users = len(user_agg)
    avg_all = round(user_agg["avg_score_pct"].mean(), 2) if not user_agg.empty else 0
    total_sessions = scores_df["session_id"].nunique() if not scores_df.empty else 0

    st.metric("Total users", total_users)
    st.metric("Avg score (all users %)", f"{avg_all}%")
    st.metric("Total sessions", total_sessions)

st.markdown("---")
st.subheader("Score by user (all users)")

if user_agg.empty:
    st.info("No data to chart yet.")
else:
    chart_df = user_agg.copy()
    chart_df = chart_df.sort_values("avg_score_pct", ascending=False)
    chart_df["avg_score_pct"] = chart_df["avg_score_pct"].round(2)

    chart = (
        alt.Chart(chart_df)
        .mark_bar()
        .encode(
            x=alt.X(
                "user:N",
                sort=alt.EncodingSortField(field="avg_score_pct", order="descending"),
                title="User",
            ),
            y=alt.Y("avg_score_pct:Q", title="Average Score (%)"),
            color=alt.Color("avg_score_pct:Q", title="Avg Score"),
            tooltip=["user", "avg_score_pct", "sessions_count",
                     "total_questions", "total_correct"],
        )
        .properties(width="container", height=400)
        .interactive()
    )
    st.altair_chart(chart, use_container_width=True)

st.markdown("---")
st.subheader("Per-session details (recent first)")

if scores_df.empty:
    st.info("No sessions / scores available yet.")
else:
    sessions_display = scores_df.merge(
        users_df[["id", "name"]],
        left_on="user_id",
        right_on="id",
        how="left",
    )
    sessions_display = sessions_display.rename(columns={"name": "user"})
    sessions_display = sessions_display[
        ["session_id", "user", "topic",
         "total_questions", "correct_answers", "score_pct", "created_at"]
    ]
    sessions_display = sessions_display.sort_values("created_at", ascending=False)
    sessions_display["score_pct"] = sessions_display["score_pct"].round(2)

    st.dataframe(sessions_display, use_container_width=True)

    st.markdown("### Inspect a session's questions & responses")
    sid = st.selectbox(
        "Session ID",
        options=list(sessions_display["session_id"].astype(str)),
        index=0,
    )

    if sid:
        sid_int = int(sid)

        qcur = con.cursor()
        qcur.execute(
            """
            SELECT id, text, option_a, option_b, option_c, option_d, correct
            FROM questions
            WHERE session_id = ?
            ORDER BY id
            """,
            (sid_int,),
        )

        qrows = qcur.fetchall()
        if qrows:
            st.markdown("**Questions:**")
            for qr in qrows:
                st.markdown(f"Q{qr[0]}: {qr[1]}")
                st.write(
                    f"A: {qr[2]}  B: {qr[3]}  C: {qr[4]}  D: {qr[5]} (correct: {qr[6]})"
                )
        else:
            st.info("No questions found for this session.")

        resp_rows = get_responses(con, sid_int)
        if resp_rows:
            st.markdown("**Responses:**")
            for rr in resp_rows:
                st.write(
                    f"Response {rr['id']}: question={rr['question_id']} "
                    f"selected={rr['selected']} correct={rr['is_correct']} "
                    f"at {rr['created_at']}"
                )
        else:
            st.info("No responses submitted for this session yet.")
