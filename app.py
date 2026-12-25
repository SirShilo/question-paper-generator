import streamlit as st
import urllib.request, urllib.parse, textwrap, re, time, random

st.set_page_config(page_title="Question Paper Generator", layout="wide")
st.title("📝 Question Paper Generator")
st.write("Grade 4 to 7 - Real question papers and memorandums")
st.caption("Mathematics: Coming Soon")
st.caption("Tap Start, then Generate A, B, C, D. Each section saves.")
subjects = {
    4: ["English HL", "Afrikaans FAL", "Natural Sciences and Technology", "Social Sciences", "Life Skills"],
    5: ["English HL", "Afrikaans FAL", "Natural Sciences and Technology", "Social Sciences", "Life Skills"],
    6: ["English HL", "Afrikaans FAL", "Natural Sciences and Technology", "Social Sciences", "Life Skills"],
    7: ["English HL", "Afrikaans FAL", "Natural Sciences", "Social Sciences", "Life Orientation", "EMS", "Technology", "Creative Arts"],
}
col1, col2 = st.columns(2)
with col1:
    school = st.text_input("School name", "Mananga Primary School")
    grade = st.selectbox("Grade", [4, 5, 6, 7], index=2)
    subject = st.selectbox("Subject", subjects[grade], index=2)
with col2:
    topic = st.text_input("Topic", "Electricity")
    total = st.selectbox("Total marks", [20, 30, 40, 50, 60, 75, 100], index=2)
    term = st.selectbox("Term", [1, 2, 3, 4])
split = {20:(5,5,5,5),30:(8,7,8,7),40:(10,10,10,10),50:(10,10,15,15),60:(15,15,15,15),75:(15,15,20,25),100:(20,20,30,30)}

def clean(t):
    t = t.replace("**", "").replace("*", "").replace("###", "").replace("##", "").replace("#", "")
    t = re.sub(r"Here are.*?:", "", t, flags=re.I)
    return re.sub(r"\n{3,}", "\n\n", t.replace("–", "-").replace("—", "-").replace("’", "'")).strip()

def make_pdf(text):
    lines = []
    for p in clean(text).split("\n"): lines.extend(textwrap.wrap(p, 95) or [""])
    pages = [lines[i:i+45] for i in range(0, len(lines), 45)] or [[""]]
    objs = []
    def add(o): objs.append(o.encode("latin-1", "replace")); return len(objs)
    fid = add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"); cids = []
    for page in pages:
        s = "BT /F1 11 Tf 50 800 Td 14 TL\n"
        for line in page: s += f"({line.replace(chr(92), chr(92)*2).replace('(', chr(92)+'(').replace(')', chr(92)+')')}) Tj T*\n"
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
    for attempt in range(5):
        try:
            url = "https://text.pollinations.ai/" + urllib.parse.quote(prompt[:2400], safe="") + f"?model=openai-fast&seed={random.randint(1,999999)}"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=70) as r:
                txt = r.read().decode("utf-8", errors="ignore")
                if len(txt.strip()) > 250: return txt
        except Exception:
            time.sleep(6 + attempt * 4)
    raise Exception("failed")
def ask(prompt):
    import json
    key = st.secrets["GEMINI_API_KEY"]
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent"
    data = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()
    last = ""
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", "x-goog-api-key": key})
            with urllib.request.urlopen(req, timeout=90) as r:
                out = json.loads(r.read().decode())
            txt = "".join(p.get("text", "") for p in out["candidates"][0]["content"]["parts"])
            if len(txt.strip()) > 250:
                return txt
            last = "too short"
        except Exception as e:
            last = str(e)
            time.sleep(4 + attempt * 4)
    raise Exception(last)
def section_prompt(letter, m, g, subj, top, trm):
    base = f"CAPS Grade {g} {subj} Term {trm} topic {top}. Plain text only. No answers. Heading SECTION {letter} ({m} marks). "
    if letter == "A":
        return base + f"Write {m} multiple choice questions, 1 mark each. Each question full sentence, options A B C D on separate lines. Number 1 to {m}."
    if letter == "B":
        return base + f"Write {m} True or False statements, 1 mark each. IMPORTANT write the full statement, example: 1. A battery provides energy in a circuit. (True/False). Do NOT write only blanks. Number 1 to {m}."
    if letter == "C":
        n = max(2, m // 2)
        return base + f"Write {n} short questions worth 2 marks each, total {m} marks. Write (2) at end of each question. Questions must need explanation, not one word. Number 1 to {n}."
    n = max(2, m // 5) if m >= 10 else 2
    return base + f"Write {n} application scenario questions. Each question describes a real life situation and asks learner to explain or solve. Marks per question must add to {m}, write marks like (5) at end. Number 1 to {n}."

if st.button("Start New Paper", type="primary"):
    st.session_state["next"] = 0
    st.session_state["paper_parts"] = [f"{school.upper()}\n{subject} GRADE {grade}\nTerm {term} Topic: {topic} Total: {total} marks\nName: __________ Class: ______ Date: __________"]
    st.session_state["memo_parts"] = [f"MEMORANDUM\n{subject} GRADE {grade} Topic: {topic} Total: {total} marks"]
    st.session_state["settings"] = (grade, subject, topic, total, term)

if "next" in st.session_state and st.session_state["next"] < 4:
    letter = "ABCD"[st.session_state["next"]]
    if st.button(f"Generate Section {letter}"):
        g, subj, top, tot, trm = st.session_state["settings"]
        m = split[tot][st.session_state["next"]]
        try:
            with st.spinner(f"Writing Section {letter}... do not tap again"):
                sec = clean(ask(section_prompt(letter, m, g, subj, top, trm)))
                if sec.count("____") > 5 and letter == "B": raise Exception("bad")
            time.sleep(6)
            with st.spinner(f"Writing Memo Section {letter}..."):
                memo = clean(ask(f"MEMORANDUM Section {letter} only. Answers only with marks, example 1. True (1). Do not repeat questions. Plain text. Questions: {sec[:1700]}"))
            st.session_state["paper_parts"].append(sec)
            st.session_state["memo_parts"].append(f"SECTION {letter} ({m} marks)\n" + memo)
            st.session_state["next"] += 1
            st.rerun()
        except Exception as e:
            st.error(f"Section {letter} failed or was poor quality. Wait 1 minute, tap again. Previous sections saved.Error:{e}")

if "paper_parts" in st.session_state and len(st.session_state["paper_parts"]) > 1:
    st.subheader("Question Paper - you can edit it here")
    paper = st.text_area("Paper", "\n\n".join(st.session_state["paper_parts"]), height=600)
    c1, c2 = st.columns(2)
    c1.download_button("Download Paper PDF", make_pdf(paper), "question_paper.pdf", "application/pdf")
    c2.download_button("Download Paper TXT", clean(paper), "question_paper.txt")
    st.subheader("Memorandum - you can edit it here")
    memo = st.text_area("Memo", "\n\n".join(st.session_state["memo_parts"]), height=400)
    c3, c4 = st.columns(2)
    c3.download_button("Download Memo PDF", make_pdf(memo), "memorandum.pdf", "application/pdf")
    c4.download_button("Download Memo TXT", clean(memo), "memorandum.txt")
