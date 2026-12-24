import streamlit as st

st.set_page_config(page_title="Question Paper Generator", layout="wide")
st.title("📝 Question Paper Generator")
st.write("Grade 4 to 7 - Question papers and memorandums for all subjects")

subjects = {
    4: ["English HL", "Afrikaans FAL", "Mathematics", "Natural Sciences and Technology", "Social Sciences", "Life Skills"],
    5: ["English HL", "Afrikaans FAL", "Mathematics", "Natural Sciences and Technology", "Social Sciences", "Life Skills"],
    6: ["English HL", "Afrikaans FAL", "Mathematics", "Natural Sciences and Technology", "Social Sciences", "Life Skills"],
    7: ["English HL", "Afrikaans FAL", "Mathematics", "Natural Sciences", "Social Sciences", "Life Orientation", "EMS", "Technology", "Creative Arts"],
}

col1, col2 = st.columns(2)
with col1:
    school = st.text_input("School name", "Laerskool Ivypark")
    grade = st.selectbox("Grade", [4, 5, 6, 7])
    subject = st.selectbox("Subject", subjects[grade])
with col2:
    topic = st.text_input("Topic", "Electricity")
    total = st.selectbox("Total marks", [20, 30, 40, 50, 60, 75, 100])
    term = st.selectbox("Term", [1, 2, 3, 4])

if st.button("Generate Question Paper", type="primary"):
    a = total // 5
    b = total // 5
    c = total // 5
    d = total - a - b - c

    paper = f"""{school.upper()}
{subject} - GRADE {grade}
Term {term} | Topic: {topic} | Total: {total} marks
Name: ______________________ Class: _______ Date: __________

INSTRUCTIONS: Answer all questions. Write neatly.

SECTION A: MULTIPLE CHOICE ({a} marks)
Choose the correct answer. Write only the letter.

1.1 Which statement best describes {topic}? (1)
A. Option A  B. Option B  C. Option C  D. Option D
1.2 Which term is linked to {topic}? (1)
A. Option A  B. Option B  C. Option C  D. Option D
[Add {a-2} more multiple choice questions on {topic}]

SECTION B: MATCHING AND TRUE/FALSE ({b} marks)
2.1 Match Column A with Column B on {topic}. ({b//2})
2.2 Say if each statement about {topic} is True or False. Give a reason. ({b-b//2})

SECTION C: SHORT QUESTIONS ({c} marks)
3.1 Define the key words for {topic}. (4)
3.2 Explain in your own words how {topic} works / why it is important. (4)
3.3 Give two examples of {topic} in daily life. (2)
[Adjust questions to total {c} marks]

SECTION D: LONGER QUESTIONS / APPLICATION ({d} marks)
4.1 Read the case study / look at the diagram about {topic} and answer. ({d//2})
4.2 Discuss {topic}. Give reasons and examples. ({d-d//2})

TOTAL: {total} marks
"""

    memo = f"""{school.upper()} - MEMORANDUM
{subject} - GRADE {grade} | Term {term} | Topic: {topic} | Total: {total}

SECTION A ({a} marks): 1.1 - [correct letter] (1), 1.2 - [correct letter] (1)
SECTION B ({b} marks): Accept correct matches. True/False must have a reason.
SECTION C ({c} marks): Award marks for correct definitions, explanation and examples.
SECTION D ({d} marks): Award marks for application, discussion, reasons and examples.
Use your professional judgement. Accept alternative correct answers.

TOTAL: {total} marks
"""

    st.session_state["paper"] = paper
    st.session_state["memo"] = memo

if "paper" in st.session_state:
    st.subheader("Question Paper - you can edit it here")
    paper = st.text_area("Paper", st.session_state["paper"], height=500)
    st.download_button("Download Question Paper", paper, "question_paper.txt")

    st.subheader("Memorandum - you can edit it here")
    memo = st.text_area("Memo", st.session_state["memo"], height=300)
    st.download_button("Download Memorandum", memo, "memorandum.txt")
