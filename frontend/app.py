
import streamlit as st
import tempfile
from pathlib import Path
from datetime import datetime

from backend.ingestion.pipeline import ingest_pdf
from backend.generation.answer_generator import answer_question
from backend.generation.quiz_service import create_quiz, submit_quiz


# ---------------- CONFIG ----------------

st.set_page_config(
    page_title="StudyPilot | AI Learning",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

USER_ID = "student_001"  # Temporary development ID


# ---------------- SESSION STATE ----------------

defaults = {
    "page": "Dashboard",
    "quiz": None,
    "quiz_result": None,
    "chat_history": [],
    "uploaded_documents": [],
    "total_quizzes": 0
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ---------------- CUSTOM DESIGN ----------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root {
    --primary: #7563E8;
    --primary-dark: #5C4BC4;
    --ink: #20213A;
    --muted: #85869A;
    --surface: #FFFFFF;
    --canvas: #F7F7FB;
    --border: #EBEAF2;
}

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background: var(--canvas);
}

header[data-testid="stHeader"] {
    background: transparent;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1450px;
}

section[data-testid="stSidebar"] {
    background: #211E38;
    border-right: 1px solid #34304D;
}

section[data-testid="stSidebar"] * {
    color: #F7F5FF;
}

section[data-testid="stSidebar"] [data-testid="stRadio"] label {
    padding: 10px 12px;
    border-radius: 10px;
    font-weight: 500;
}

section[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background: #34304F;
}

section[data-testid="stSidebar"] hr {
    border-color: #45415C;
}

.brand {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 25px;
    font-weight: 800;
    letter-spacing: -1px;
    color: white;
}

.brand span {
    color: #A99BFF;
}

.sidebar-subtitle {
    font-size: 12px;
    color: #B6B1CB;
    margin-top: -5px;
}

.page-title {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 34px;
    font-weight: 800;
    letter-spacing: -1.4px;
    color: var(--ink);
    margin-bottom: 3px;
}

.page-subtitle {
    color: var(--muted);
    font-size: 14px;
    margin-bottom: 25px;
}

.hero {
    background: linear-gradient(120deg, #302A55 0%, #51418E 55%, #7867D9 100%);
    padding: 32px;
    border-radius: 22px;
    color: white;
    margin: 12px 0 25px 0;
    box-shadow: 0 12px 35px rgba(64, 49, 120, 0.15);
}

.hero h2 {
    color: white;
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 27px;
    font-weight: 800;
    margin-bottom: 8px;
}

.hero p {
    color: #E3DEFF;
    font-size: 14px;
}

.metric-card {
    background: white;
    border: 1px solid var(--border);
    border-radius: 17px;
    padding: 20px;
    min-height: 125px;
}

.metric-label {
    font-size: 12px;
    color: var(--muted);
    font-weight: 600;
}

.metric-value {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 29px;
    font-weight: 800;
    color: var(--ink);
    margin-top: 8px;
}

.metric-icon {
    font-size: 21px;
}

.panel {
    background: white;
    border: 1px solid var(--border);
    border-radius: 18px;
    padding: 23px;
    margin-bottom: 18px;
}

.panel-title {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-weight: 700;
    font-size: 17px;
    color: var(--ink);
}

.panel-description {
    color: var(--muted);
    font-size: 13px;
}

div[data-testid="stButton"] button {
    border-radius: 10px;
    min-height: 43px;
    font-weight: 700;
    border: 1px solid #E6E2FA;
    transition: all 0.2s ease;
}

div[data-testid="stButton"] button[kind="primary"] {
    background: var(--primary);
    border: none;
    color: white;
}

div[data-testid="stButton"] button[kind="primary"]:hover {
    background: var(--primary-dark);
    border: none;
}

div[data-testid="stTextInput"] input,
div[data-testid="stTextArea"] textarea {
    border-radius: 11px;
    border: 1px solid #E6E5EF;
}

div[data-testid="stFileUploader"] {
    background: white;
    border: 1px dashed #B9AFE9;
    border-radius: 16px;
    padding: 15px;
}

div[data-testid="stAlert"] {
    border-radius: 12px;
}

div[data-testid="stExpander"] {
    background: white;
    border: 1px solid var(--border);
    border-radius: 12px;
}

.small-muted {
    color: var(--muted);
    font-size: 12px;
}

div[data-testid="stProgress"] > div > div {
    background: var(--primary);
}

footer {
    visibility: hidden;
}

@media(max-width: 768px) {
    .page-title { font-size: 27px; }
    .hero { padding: 22px; }
}
</style>
""", unsafe_allow_html=True)


# ---------------- HELPERS ----------------

def navigate(page):
    st.session_state.page = page
    st.rerun()


def page_header(title, subtitle):
    st.markdown(f"""
    <div class="page-title">{title}</div>
    <div class="page-subtitle">{subtitle}</div>
    """, unsafe_allow_html=True)


def metric_card(icon, label, value):
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-icon">{icon}</div>
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}</div>
    </div>
    """, unsafe_allow_html=True)


# ---------------- SIDEBAR ----------------

with st.sidebar:
    st.markdown("""
    <div style="padding: 12px 5px 25px 5px;">
        <div class="brand">Study<span>Pilot</span> 🎓</div>
        <div class="sidebar-subtitle">Your AI learning companion</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.caption("WORKSPACE")

    pages = [
        "Dashboard",
        "My Materials",
        "AI Assistant",
        "Practice Quiz"
    ]

    selected_page = st.radio(
        "Navigation",
        pages,
        index=pages.index(st.session_state.page),
        label_visibility="collapsed"
    )

    if selected_page != st.session_state.page:
        st.session_state.page = selected_page
        st.rerun()

    st.markdown("---")
    st.caption("ACCOUNT")
    st.markdown("👤  Student Workspace")
    st.markdown(
        '<div class="sidebar-subtitle">Development account</div>',
        unsafe_allow_html=True
    )

    st.markdown("---")
    st.markdown(
        '<div class="sidebar-subtitle">StudyPilot AI · Development</div>',
        unsafe_allow_html=True
    )


# ---------------- DASHBOARD ----------------

if st.session_state.page == "Dashboard":

    page_header(
        "Dashboard",
        "Your personal learning workspace. Learn smarter, every day."
    )

    st.markdown("""
    <div class="hero">
        <div style="font-size:12px;font-weight:700;letter-spacing:1.5px;color:#C8BEFF;">
            YOUR LEARNING JOURNEY
        </div>
        <h2>Turn your study notes into knowledge.</h2>
        <p>Upload your materials, ask questions, and practice with AI-powered quizzes.</p>
    </div>
    """, unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)

    with c1:
        metric_card("📚", "Documents uploaded", len(st.session_state.uploaded_documents))

    with c2:
        metric_card("🧠", "Quizzes generated", st.session_state.total_quizzes)

    with c3:
        metric_card("💬", "Questions asked", len(st.session_state.chat_history))

    st.write("")

    left, right = st.columns([1.35, 1])

    with left:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown('<div class="panel-title">Get started</div>', unsafe_allow_html=True)
        st.markdown('<div class="panel-description">Choose what you want to do next.</div><br>', unsafe_allow_html=True)

        if st.button("📄  Upload study materials", use_container_width=True):
            navigate("My Materials")

        if st.button("💬  Ask your AI assistant", use_container_width=True):
            navigate("AI Assistant")

        if st.button("📝  Practice a quiz", use_container_width=True):
            navigate("Practice Quiz")

        st.markdown('</div>', unsafe_allow_html=True)

    with right:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown('<div class="panel-title">Recent materials</div>', unsafe_allow_html=True)

        if st.session_state.uploaded_documents:
            for document in reversed(st.session_state.uploaded_documents[-5:]):
                st.markdown(f"📕 **{document}**")
        else:
            st.info("Your study library is empty. Upload your first PDF to get started.")

        st.markdown('</div>', unsafe_allow_html=True)


# ---------------- MATERIALS ----------------

elif st.session_state.page == "My Materials":

    page_header(
        "My Materials",
        "Build your personal library of study documents."
    )

    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown('<div class="panel-title">Upload a document</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="panel-description">Upload PDF notes to make them searchable by your AI study assistant.</div><br>',
        unsafe_allow_html=True
    )

    uploaded_file = st.file_uploader(
        "Choose your study PDF",
        type=["pdf"],
        key="study_pdf"
    )

    if uploaded_file:
        st.success(f"Selected: {uploaded_file.name}")

        if st.button("Process document", type="primary", use_container_width=True):
            try:
                with st.spinner("Extracting, chunking and indexing your document..."):
                    with tempfile.TemporaryDirectory() as temp_dir:
                        pdf_path = Path(temp_dir) / Path(uploaded_file.name).name
                        pdf_path.write_bytes(uploaded_file.getvalue())

                        result = ingest_pdf(
                            pdf_path=str(pdf_path),
                            user_id=USER_ID
                        )

                if uploaded_file.name not in st.session_state.uploaded_documents:
                    st.session_state.uploaded_documents.append(uploaded_file.name)

                st.success("Your document has been processed successfully.")
                st.json(result)

            except Exception as error:
                st.error(f"Document processing failed: {error}")

    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown('<div class="panel-title">Your document library</div>', unsafe_allow_html=True)

    if st.session_state.uploaded_documents:
        for name in st.session_state.uploaded_documents:
            st.markdown(f"📕 **{name}**")
    else:
        st.info("No documents uploaded in this session yet.")

    st.markdown('</div>', unsafe_allow_html=True)


# ---------------- AI ASSISTANT ----------------

elif st.session_state.page == "AI Assistant":

    page_header(
        "AI Study Assistant",
        "Ask questions and get answers grounded in your uploaded study materials."
    )

    st.markdown('<div class="panel">', unsafe_allow_html=True)

    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    question = st.chat_input("Ask anything about your study materials...")

    if question:
        st.session_state.chat_history.append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            with st.spinner("Searching your documents and preparing an answer..."):
                try:
                    answer = answer_question(
                        user_id=USER_ID,
                        question=question
                    )
                    st.markdown(answer)

                    st.session_state.chat_history.append({
                        "role": "assistant",
                        "content": answer
                    })

                except Exception as error:
                    st.error(f"Unable to generate answer: {error}")

    st.markdown('</div>', unsafe_allow_html=True)


# ---------------- PRACTICE QUIZ ----------------

elif st.session_state.page == "Practice Quiz":

    page_header(
        "Practice Quiz",
        "Challenge yourself with AI-generated questions from your study materials."
    )

    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown('<div class="panel-title">Create a new quiz</div>', unsafe_allow_html=True)

    with st.form("quiz_generator_form"):
        topic = st.text_input(
            "Study topic",
            placeholder="Example: Decision Trees"
        )

        number = st.select_slider(
            "Number of questions",
            options=[3, 5, 7, 10],
            value=5
        )

        generate = st.form_submit_button(
            "✨ Generate my quiz",
            type="primary",
            use_container_width=True
        )

    if generate:
        if not topic.strip():
            st.warning("Please enter a topic.")
        else:
            try:
                with st.spinner("Creating your personalized quiz..."):
                    quiz = create_quiz(
                        user_id=USER_ID,
                        topic=topic,
                        num_questions=number
                    )

                st.session_state.quiz = quiz
                st.session_state.quiz_result = None
                st.session_state.total_quizzes += 1
                st.success("Your quiz is ready!")

            except Exception as error:
                st.error(f"Quiz generation failed: {error}")

    st.markdown('</div>', unsafe_allow_html=True)

    if st.session_state.quiz:
        questions = st.session_state.quiz

        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown('<div class="panel-title">Your quiz</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="panel-description">{len(questions)} questions · Multiple choice</div>',
            unsafe_allow_html=True
        )

        if st.session_state.quiz_result is None:
            with st.form("quiz_answer_form"):
                answers = {}

                for index, question in enumerate(questions):
                    st.progress((index + 1) / len(questions))
                    st.markdown(f"**Question {index + 1}**")
                    st.markdown(question["question"])

                    answers[str(index)] = st.radio(
                        "Choose your answer",
                        options=["A", "B", "C", "D"],
                        format_func=lambda option, opts=question["options"]: (
                            f"{option}. {opts[option]}"
                        ),
                        key=f"answer_{index}",
                        index=None
                    )

                    st.divider()

                submitted = st.form_submit_button(
                    "Submit my answers",
                    type="primary",
                    use_container_width=True
                )

            if submitted:
                if any(value is None for value in answers.values()):
                    st.warning("Please answer every question before submitting.")
                else:
                    st.session_state.quiz_result = submit_quiz(
                        questions=questions,
                        student_answers=answers
                    )
                    st.rerun()

        else:
            result = st.session_state.quiz_result

            st.markdown("### Your performance")

            a, b = st.columns(2)

            with a:
                st.metric(
                    "Your score",
                    f"{result['score']} / {result['total_questions']}"
                )

            with b:
                st.metric(
                    "Percentage",
                    f"{result['percentage']}%"
                )

            st.progress(result["percentage"] / 100)

            st.markdown("### Answer review")

            for index, item in enumerate(result["results"]):
                with st.expander(
                    f"{'✅' if item['is_correct'] else '❌'} Question {index + 1}",
                    expanded=not item["is_correct"]
                ):
                    st.markdown(f"**{item['question']}**")
                    st.write(f"Your answer: {item['selected_answer']}")
                    st.write(f"Correct answer: {item['correct_answer']}")
                    st.info(item["explanation"])

            if st.button("Create another quiz", type="primary"):
                st.session_state.quiz = None
                st.session_state.quiz_result = None
                st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)


# ---------------- FOOTER ----------------

st.markdown("""
<div style="text-align:center;padding:35px 0 5px;color:#9998AA;font-size:12px;">
    StudyPilot AI · Learn smarter. Understand deeper.
</div>
""", unsafe_allow_html=True)
