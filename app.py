import streamlit as st
import urllib.request
import urllib.parse

st.set_page_config(page_title="Question Paper Generator", layout="wide")
st.title("📝 Question Paper Generator")
st.write("Grade 4 to 7 - Real question papers and memorandums")

subjects = {
    4: ["English HL", "Afrikaans FAL", "Mathematics", "Natural Sciences and Technology", "Social Sciences", "Life Skills"],
    5: ["English HL", "Afrikaans FAL", "Mathematics", "Natural Sciences and Technology", "Social Sciences", "Life Skills"],
    6: ["English HL", "Afrikaans FAL", "Mathematics", "Natural Sciences and Technology", "Social Sciences", "Life Skills"],
    7: ["English HL", "Afrikaans FAL", "Mathematics", "Natural Sciences", "Social Sciences", "Life Orientation", "EMS", "Technology", "Creative Arts"],
}

col1, col2 = st.columns(2)
with col1:
    school = st.text_input("School name", "Primary School")
    grade = st.selectbox("Grade", [4, 5, 6, 7], index=2)
    subject = st.selectbox("Subject", subjects[grade], index=3)
with col2:
    topic = st.text_input("Topic", "Electricity")
    total = st.selectbox("Total marks", [20, 30, 40, 50, 60, 75, 100], index=3)
    term = st.selectbox("Term", [1, 2, 3, 4])

def generate():
    prompt = f"""You are a South African CAPS teacher. Write a complete Grade {grade} {subject} test for Term {term} on the topic: {topic}. Total marks: {total}.

Write Section A Multiple Choice, Section B Matching and True/False, Section C Short Questions, Section D Longer/Application Questions.
Marks for each question must add up to exactly {total}. Show marks in brackets.
Use simple language for Grade {grade}. No placeholders like Option A. Write real questions with real options.
Start with: {school.upper()} / {subject} GRADE {grade} / Term {term} Topic: {topic} Total: {total} marks / Name: ______ Class: ______ Date: ______
After the paper write exactly ===MEMO=== then write the full memorandum with answers for every question and marks adding to {total}."""
    url = "https://text.pollinations.ai/" + urllib.parse.quote(prompt)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.read().decode("utf-8", errors="ignore")

if st.button("Generate Question Paper", type="primary"):
    with st.spinner("Writing your paper... wait 30-60 seconds"):
        try:
            text = generate()
            if "===MEMO===" in text:
                paper, memo = text.split("===MEMO===", 1)
            else:
                paper, memo = text, "Memo was not separated. Generate again."
            st.session_state["paper"] = paper.strip()
            st.session_state["memo"] = memo.strip()
        except Exception as e:
            st.error("It failed to connect. Tap Generate again.")
            st.write(e)

if "paper" in st.session_state:
    st.subheader("Question Paper - you can edit it here")
    paper = st.text_area("Paper", st.session_state["paper"], height=600)
    st.download_button("Download Question Paper", paper, "question_paper.txt")
    st.subheader("Memorandum - you can edit it here")
    memo = st.text_area("Memo", st.session_state["memo"], height=400)
    st.download_button("Download Memorandum", memo, "memorandum.txt")
