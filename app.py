import streamlit as st
import urllib.request, urllib.parse, textwrap, re, time, random, json

st.set_page_config(page_title="Question Paper Generator", layout="wide")
st.title("📝 Question Paper Generator")
st.write("Grade 4 to 7 - Real question papers and memorandums")
st.caption("Tap Start, then Generate A, B, C, D. Each section saves.")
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
    subject = st.selectbox("Subject", subjects[grade], index=2)
with col2:
    topic = st.text_input("Topic", "Fractions")
    total = st.selectbox("Total marks", [20, 30, 40, 50, 60, 75, 100], index=2)
    term = st.selectbox("Term", [1, 2, 3, 4])
split = {20:(5,5,5,5),30:(8,7,8,7),40:(10,10,10,10),50:(10,10,15,15),60:(15,15,15,15),75:(15,15,20,25),100:(20,20,30,30)}

def clean(t):
    t = t.replace("**", "").replace("*", "").replace("###", "").replace("##", "").replace("#", "")
    t = re.sub(r"Here are.*?:", "", t, flags=re.I)
    return re.sub(r"\n{3,}", "\n\n", t.replace("–", "-").replace("—", "-").replace("’", "'")).strip()

def clean_section(t, letter):
    lines, seen_head = [], False
    for line in clean(t).split("\n"):
        if re.match(rf"(SECTION|AFDELING)\s+{letter}\b", line.strip(), re.I):
            if seen_head:
                continue
            seen_head = True
        lines.append(line)
    return "\n".join(lines).strip()

def clean_memo(t, letter):
    lines, count = [], 0
    for line in clean(t).split("\n"):
        s = line.strip()
        if re.match(r"(MEMORANDUM|SECTION [A-D]\b|AFDELING [A-D]\b)", s, re.I):
            continue
        if letter in "CD":
            line = re.sub(r"^(\d+\.\s*)(Waar|Onwaar|True|False)\.\s*", r"\1", line)
        if letter == "B" and re.match(r"(Waar|Onwaar|True|False)\b", s):
            count += 1
            line = f"{count}. {s}"
        lines.append(line)
    return "\n".join(lines).strip()

def make_pdf(text):
    lines = []
    for p in text.split("\n"):
        lines += textwrap.wrap(p, 92) or [""]
    pages = [lines[i:i+48] for i in range(0, len(lines), 48)] or [[]]
    objs = []
    def add(o):
        objs.append(o.encode("cp1252", "replace") if isinstance(o, str) else o)
        return len(objs)
    font = add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    pids = []
    for pg in pages:
        parts = []
        for l in pg:
            e = l.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            parts.append(f"({e}) Tj T*")
        s = "BT /F1 11 Tf 50 790 Td 14 TL " + " ".join(parts) + " ET"
        sb = s.encode("cp1252", "replace")
        cid = add(b"<< /Length " + str(len(sb)).encode() + b" >>\nstream\n" + sb + b"\nendstream")
        pids.append(add(f"<< /Type /Page /Parent 0 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 {font} 0 R >> >> /Contents {cid} 0 R >>"))
    pages_id = add(f"<< /Type /Pages /Kids [{' '.join(f'{p} 0 R' for p in pids)}] /Count {len(pids)} >>")
    for p in pids:
        objs[p-1] = objs[p-1].replace(b"/Parent 0 0 R", f"/Parent {pages_id} 0 R".encode())
    cat = add(f"<< /Type /Catalog /Pages {pages_id} 0 R >>")
    pdf = b"%PDF-1.4\n"; offs = []
    for i, o in enumerate(objs, 1): offs.append(len(pdf)); pdf += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    x = len(pdf); pdf += f"xref\n0 {len(objs)+1}\n0000000000 65535 f \n".encode()
    for o in offs: pdf += f"{o:010d} 00000 n \n".encode()
    return pdf + f"trailer\n<< /Size {len(objs)+1} /Root {cat} 0 R >>\nstartxref\n{x}\n%%EOF".encode()

def ask(prompt, min_len=200):
    key = st.secrets["GEMINI_API_KEY"]
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent"
    data = json.dumps({"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.7, "maxOutputTokens": 8192}}).encode()
    last = ""
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", "x-goog-api-key": key})
            with urllib.request.urlopen(req, timeout=90) as r:
                out = json.loads(r.read().decode())
            txt = "".join(p.get("text", "") for p in out["candidates"][0]["content"]["parts"])
            if len(txt.strip()) >= min_len:
                return txt
            last = f"too short ({len(txt.strip())} chars): {txt.strip()[:120]}"
        except Exception as e:
            last = str(e)
            time.sleep(4 + attempt * 4)
    for attempt in range(2):
        try:
            url2 = "https://text.pollinations.ai/" + urllib.parse.quote(prompt[:2400], safe="") + f"?model=openai-fast&seed={random.randint(1,999999)}"
            req = urllib.request.Request(url2, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=70) as r:
                txt = r.read().decode("utf-8", errors="ignore")
                if len(txt.strip()) >= min_len: return txt
                last = f"backup too short ({len(txt.strip())} chars)"
        except Exception as e:
            last = str(e)
            time.sleep(6 + attempt * 4)
    raise Exception(last)

def maths_prompt(letter, m, g, top, trm):
    base = (f"CAPS Grade {g} Mathematics Term {trm} topic {top}. Plain text only. No answers. "
            f"Write heading SECTION {letter} ({m} marks) only once. "
            "Use x for multiply, / for divide and fractions like 3/4, and R for Rand. "
            "Never refer to a diagram, shape, number line or picture that is not drawn. "
            "Every calculation must be correct, check each one. Numbers must suit the grade, not too big. ")
    if letter == "A":
        return base + f"Write {m} multiple choice calculation questions, 1 mark each. Each question is a calculation or number question, options A B C D on separate lines, only one correct, wrong options must be believable mistakes. Number 1 to {m}."
    if letter == "B":
        return base + f"Write {m} True or False statements with numbers, 1 mark each, example: 1. 3/4 is bigger than 1/2. (True/False). Mix true and false. Number 1 to {m}."
    if letter == "C":
        n = max(2, m // 2)
        return base + f"Write {n} short calculations worth 2 marks each, total {m} marks. Write 'Show your working.' in the instruction line under the heading. Write (2) at end of each question. Number 1 to {n}."
    n = max(2, m // 5) if m >= 10 else 2
    return base + f"Write {n} word problems set in real life, for example money, sharing, measuring or school situations. Each needs more than one step. Marks per question must add to {m}, write marks like (5) at end. Number 1 to {n}."

def section_prompt(letter, m, g, subj, top, trm):
    if subj == "Mathematics":
        return maths_prompt(letter, m, g, top, trm)
    is_lang = "English" in subj or "Afrikaans" in subj
    afr = "Afrikaans" in subj
    head = f"AFDELING {letter} ({m} punte)" if afr else f"SECTION {letter} ({m} marks)"
    lang = "Write EVERYTHING in Afrikaans only, with correct spelling including ë and ê. Use (Waar/Onwaar) not True/False. Afrikaans has no masculine or feminine nouns. " if afr else ""
    base = lang + f"CAPS Grade {g} {subj} Term {trm} topic {top}. Plain text only. No answers. Write the heading {head} only once. "
    base += "Never refer to a story, passage, author or character that is not written in this section. Never say underlined, bold or circled word, write the word in inverted commas instead. If you ask for a number of items, give exactly that many items in the list, and the count must match the marks. "
    if letter == "A":
        return base + f"Write {m} multiple choice questions, 1 mark each. Each question full sentence, options A B C D on separate lines. Number 1 to {m}."
    if letter == "B":
        tf = "(Waar/Onwaar)" if afr else "(True/False)"
        return base + f"Write {m} True or False statements, 1 mark each. IMPORTANT write the full statement, example: 1. A battery provides energy in a circuit. {tf}. Do NOT write only blanks. Number 1 to {m}."
    if letter == "C":
        n = max(2, m // 2)
        if is_lang:
            return base + f"First write a short passage of 6 to 8 sentences suitable for Grade {g} about {top}, headed LEESSTUK if Afrikaans or PASSAGE if English. Then write {n} comprehension and language questions worth 2 marks each, total {m} marks. Every question must be answerable from the passage, check the passage really contains what you ask for. Write (2) at end of each question. Number questions 1 to {n}."
        return base + f"Write {n} short questions worth 2 marks each, total {m} marks. Write (2) at end of each question. Questions must need explanation, not one word. Number 1 to {n}."
    n = max(2, m // 5) if m >= 10 else 2
    if is_lang:
        return base + f"Write {n} language or writing tasks, for example write sentences, correct errors, or write a short paragraph. NEVER use True/False, Waar/Onwaar or multiple choice in this section, that was Section A and B. Do not refer to any unseen story or text. Marks per task must add to {m}, write marks like (5) at end. Number 1 to {n}."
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
        afr = "Afrikaans" in subj
        head = f"AFDELING {letter} ({m} punte)" if afr else f"SECTION {letter} ({m} marks)"
        try:
            with st.spinner(f"Writing Section {letter}... do not tap again"):
                sec = clean_section(ask(section_prompt(letter, m, g, subj, top, trm), min_len=200), letter)
                if sec.count("____") > 5 and letter == "B": raise Exception("bad")
                if not sec.upper().startswith((f"SECTION {letter}", f"AFDELING {letter}")):
                    sec = head + "\n" + sec
            time.sleep(6)
            with st.spinner(f"Writing Memo Section {letter}..."):
                lang = "Write answers in Afrikaans with correct ë spelling. Use Waar/Onwaar only in Section B. " if afr else ""
                if subj == "Mathematics" and letter in "CD":
                    style = "Number EVERY answer 1. 2. 3. Show the working step by step, then the final answer with its unit, for example 1. 3/4 + 1/4 = 4/4 = 1 (2). Check every calculation twice. Marks at the end of each answer. "
                elif subj == "Mathematics" and letter == "A":
                    style = "Number EVERY answer. Give correct letter and the answer, example 1. B - 3/4 (1). Check every calculation. "
                elif subj == "Mathematics":
                    style = "Number EVERY answer, example 1. True (1) then 2. False (1). Check every calculation. "
                elif letter in "CD":
                    style = "Number EVERY answer 1. 2. 3. and so on, one numbered answer per question. Write the full expected answer in sentences, with marks at the end. NEVER start an answer with True, False, Waar or Onwaar. For writing tasks, give a sample answer and what marks are for. "
                elif letter == "A":
                    style = "Number EVERY answer. Give correct letter and the FULL option text, example 1. B - Washing your hands with soap (1). Every answer must end with (1). "
                else:
                    style = "Number EVERY answer, example 1. True (1) then 2. False (1). Never write an answer without its number. Every answer must end with (1). "
                memo = clean_memo(ask(lang + style + "Do NOT write any heading. Do NOT repeat the questions. Give an answer for EVERY question below, do not stop early. Plain text. Questions: " + sec, min_len=15), letter)
            st.session_state["paper_parts"].append(sec)
            st.session_state["memo_parts"].append(head + "\n" + memo)
            st.session_state["next"] += 1
            st.rerun()
        except Exception as e:
            st.error(f"Section {letter} failed or was poor quality. Wait 1 minute, tap again. Previous sections saved. Error: {e}")

if "paper_parts" in st.session_state and len(st.session_state["paper_parts"]) > 1:
    g, subj, top, tot, trm = st.session_state["settings"]
    fname = f"{subj} Grade {g}"
    st.subheader("Question Paper - you can edit it here")
    paper = st.text_area("Paper", "\n\n".join(st.session_state["paper_parts"]), height=600)
    c1, c2 = st.columns(2)
    c1.download_button("Download Paper PDF", make_pdf(paper), f"{fname} Question Paper.pdf", "application/pdf")
    c2.download_button("Download Paper TXT", clean(paper), f"{fname} Question Paper.txt")
    st.subheader("Memorandum - you can edit it here")
    memo = st.text_area("Memo", "\n\n".join(st.session_state["memo_parts"]), height=400)
    c3, c4 = st.columns(2)
    c3.download_button("Download Memo PDF", make_pdf(memo), f"{fname} Memorandum.pdf", "application/pdf")
    c4.download_button("Download Memo TXT", clean(memo), f"{fname} Memorandum.txt")
