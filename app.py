import streamlit as st
import urllib.request, textwrap, re, time, json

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
    school = st.text_input("School name", "Mananga Primary School")
    grade = st.selectbox("Grade", [4, 5, 6, 7], index=2)
    subject = st.selectbox("Subject", subjects[grade], index=3)
with col2:
    topic = st.text_input("Topic", "Electricity")
    total = st.selectbox("Total marks", [20, 30, 40, 50, 60, 75, 100], index=4)
    term = st.selectbox("Term", [1, 2, 3, 4])

split = {20:(5,5,5,5),30:(8,7,8,7),40:(10,10,10,10),50:(10,10,15,15),60:(15,15,15,15),75:(15,15,20,25),100:(20,20,30,30)}

def clean(t):
    t = t.replace("**","").replace("*","").replace("###","").replace("##","").replace("#","")
    t = re.sub(r"^\s*[-.]{3,}\s*$","",t,flags=re.M)
    t = t.replace("–","-").replace("—","-").replace("’","'")
    # remove leaked thinking lines
    lines = [l for l in t.split("\n") if not any(x in l.lower() for x in ["marks allocated","let's make","wait total","i need to","thinking:"])]
    return re.sub(r"\n{3,}","\n\n","\n".join(lines)).strip()

def make_pdf(text):
    lines = []
    for p in clean(text).split("\n"): lines.extend(textwrap.wrap(p, 95) or [""])
    pages = [lines[i:i+45] for i in range(0, len(lines), 45)] or [[""]]
    objs = []
    def add(o): objs.append(o.encode("latin-1","replace")); return len(objs)
    fid = add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    cids = []
    for page in pages:
        s = "BT /F1 11 Tf 50 800 Td 14 TL\n"
        for line in page:
            s += f"({line.replace(chr(92), chr(92)*2).replace('(', chr(92)+'(').replace(')', chr(92)+')')}) Tj T*\n"
        s += "ET"; cids.append(add(f"<< /Length {len(s)} >>\nstream\n{s}\nendstream"))
    ph = len(objs) + len(pages) + 1
    pids = [add(f"<< /Type /Page /Parent {ph} 0 R /MediaBox [0 0 595 842] /Contents {c} 0 R /Resources << /Font << /F1 {fid} 0 R >> >> >>") for c in cids]
    pages_id = add(f"<< /Type /Pages /Kids [{' '.join(f'{p} 0 R' for p in pids)}] /Count {len(pids)} >>")
    cat = add(f"<< /Type /Catalog /Pages {pages_id} 0 R >>")
    pdf = b"%PDF-1.4\n"; offs = []
    for i, o in enumerate(objs, 1): offs.append(len(pdf)); pdf += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    x = len(pdf); pdf += f"xref\n0 {len(objs)+1}\n0000000000 65535 f \n".encode()
    for o in offs: pdf += f"{o:010d} 00000 n \n".encode()
    return pdf + f"trailer\n<< /Size {len(objs)+1} /Root {cat} 0 R >>\nstartxref\n{x}\n%%EOF".encode()

def ask(prompt):
    for attempt in range(3):
        try:
            data = json.dumps({"messages":[{"role":"user","content":prompt}],"model":"openai"}).encode()
            req = urllib.request.Request("https://text.pollinations.ai/", data=data, headers={"Content-Type":"application/json","User-Agent":"Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read().decode("utf-8", errors="ignore")
        except Exception:
            time.sleep(3)
    raise Exception("failed")

def breakdown(m):
    # exact list summing to m, e.g. 15 -> [2,2,2,2,2,2,3]
    parts = []
    while m >= 5:
        parts.append(2); m -= 2
    if m: parts.append(m)
    return parts

RULES = """RULES: Final paper only. No thinking, no planning, no explaining marks.
Do not repeat a question or fact from another section. Plain text only.
Wrong options must be plausible and belong to the topic. No silly options, no modern objects in history topics.
Never divide by zero. Check every calculation."""

def section_plan(letter, m):
    lang = subject in ("English HL", "Afrikaans FAL")
    parts = breakdown(m)
    if lang:
        if letter == "A":
            return f"Comprehension. First write a passage of 150-200 words suitable for Grade {grade} about {topic}, with a title. Then questions with marks exactly {parts} in that order, total {m}. Mix literal, vocabulary and inference (Why do you think...). Show marks in brackets."
        if letter == "B":
            return f"Visual text. Write a short advertisement or notice in a box made of text lines, about {topic}. Then {m} questions, 1 mark each, about the advertisement. No true/false."
        if letter == "C":
            return f"Language structures. Exactly {m} questions, 1 mark each: nouns, verbs, adjectives, plurals, past tense, punctuation, synonyms, antonyms, pronouns. Give a sentence for each."
        return f"Writing and thinking. Questions with marks exactly {parts} in that order, total {m}. Include: write a paragraph of 5-6 sentences, and short opinion questions with reasons. Show marks in brackets."
    if letter == "A":
        return f"Multiple Choice. Exactly {m} questions, 1 mark each, options A-D. IMPORTANT: shuffle correct answers, roughly equal numbers of A, B, C and D. Never make all answers the same letter. All 4 options plausible."
    if letter == "B":
        match = m // 2; tf = m - match
        return f"Two parts. Part 1 Matching Column: {match} items in Column A numbered 1-{match}, Column B lettered A-{chr(64+match)} shuffled, 1 mark each. Part 2 True/False: {tf} statements numbered continuing after matching, 1 mark each, about half True and half False. Total {m} marks."
    if letter == "C":
        extra = "Include unlike denominators and mixed numbers if fractions." if "fraction" in topic.lower() else ""
        return f"Short Questions. Exactly {len(parts)} questions with marks exactly {parts} in that order, total {m}. Show marks in brackets after each question. {extra} Proper Grade {grade} difficulty, not too easy."
    return f"Application / Source Questions. Exactly 2 scenarios. Question 1 sub-questions (a) 2 marks (b) 3 marks (c) 3 marks = 8. Question 2 sub-questions (a) 2 marks (b) 3 marks (c) {m-13} marks. Total exactly {m} marks. Show marks in brackets. If a diagram is needed write: [Draw and label here]"

if st.button("Generate Question Paper", type="primary"):
    try:
        marks = split[total]
        paper_parts = [f"{school.upper()}\n{subject} GRADE {grade}\nTerm {term}  Topic: {topic}  Total: {total} marks\nName: __________  Class: ______  Date: __________"]
        memo_parts = [f"MEMORANDUM\n{subject} GRADE {grade}  Topic: {topic}  Total: {total} marks"]
        done = []
        for i, (letter, m) in enumerate(zip("ABCD", marks)):
            with st.spinner(f"Writing Section {letter} ({m} marks)... {i+1} of 8"):
                sec = ask(f"CAPS teacher. Write ONLY Section {letter}. {section_plan(letter, m)} Grade {grade} {subject} Term {term} topic {topic}. Heading: SECTION {letter} ({m} marks). Number from 1. No answers. Do not repeat these earlier sections: {' '.join(done)[:1500]}\n{RULES}")
            sec = clean(sec); done.append(sec)
            paper_parts.append(sec)
            with st.spinner(f"Writing Memo Section {letter}..."):
                memo = ask(f"MEMORANDUM ONLY for Section {letter}. Answers only, do not repeat questions. Like 1. B (1). For matching give number-letter. For 2-3 mark questions give 1 point per mark. Check calculations and that marks total {m}. Plain text.\n\n{sec}")
            memo_parts.append(f"SECTION {letter} ({m} marks)\n" + clean(memo))
        st.session_state["paper"] = "\n\n".join(paper_parts)
        st.session_state["memo"] = "\n\n".join(memo_parts)
    except Exception:
        st.error("Connection failed halfway. Tap Generate again.")

if "paper" in st.session_state:
    st.subheader("Question Paper - you can edit it here")
    paper = st.text_area("Paper", st.session_state["paper"], height=600)
    c1, c2 = st.columns(2)
    c1.download_button("Download Paper PDF", make_pdf(paper), "question_paper.pdf", "application/pdf")
    c2.download_button("Download Paper TXT", clean(paper), "question_paper.txt")
    st.subheader("Memorandum - you can edit it here")
    memo = st.text_area("Memo", st.session_state["memo"], height=400)
    c3, c4 = st.columns(2)
    c3.download_button("Download Memo PDF", make_pdf(memo), "memorandum.pdf", "application/pdf")
    c4.download_button("Download Memo TXT", clean(memo), "memorandum.txt")
