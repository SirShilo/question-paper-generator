import streamlit as st
import urllib.request, urllib.parse, textwrap, re, time, random, json

st.set_page_config(page_title="Question Paper Generator", layout="wide")
st.title("Question Paper Generator")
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
    t = t.replace(chr(215), "x").replace(chr(247), "/").replace(chr(8722), "-")
    t = t.replace("**", "").replace("*", "").replace("###", "").replace("##", "").replace("#", "")
    t = re.sub(r"Here are.*?:", "", t, flags=re.I)
    t = t.replace(chr(8211), "-").replace(chr(8212), "-").replace(chr(8217), "'")
    return re.sub(r"\n{3,}", "\n\n", t).strip()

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

def ask(prompt, min_len=120):
    key = st.secrets["GEMINI_API_KEY"]
    data = json.dumps({"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"maxOutputTokens": 8192}}).encode()
    errors = []
    for model in ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.5-flash"]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        for attempt in range(2):
            try:
                req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", "x-goog-api-key": key})
                with urllib.request.urlopen(req, timeout=90) as r:
                    out = json.loads(r.read().decode())
                txt = "".join(p.get("text", "") for p in out["candidates"][0]["content"]["parts"])
                if len(txt.strip()) >= min_len and "truncated" not in txt.lower():
                    return txt
                errors.append(f"{model} too short ({len(txt.strip())} chars)")
            except urllib.error.HTTPError as e:
                errors.append(f"{model} {e.code}: {e.read().decode()[:200]}")
                time.sleep(5)
            except Exception as e:
                errors.append(f"{model}: {e}")
                time.sleep(5)
    raise Exception(" | ".join(errors))
    
def maths_prompt(letter, m, g, top, trm):
    base = (f"CAPS Grade {g} Mathematics Term {trm} topic {top}. Plain text only. No answers. "
            f"Write heading SECTION {letter} ({m} marks) only once. "
            "Use x for multiply, / for divide and fractions like 3/4, and R for Rand. "
            "Never refer to a diagram, shape, number line or picture that is not drawn. "
            "A denominator can never be 0. Every calculation must be correct. Numbers must suit the grade. ")
    if letter == "A":
        return base + f"Write {m} multiple choice calculation questions, 1 mark each. Options A B C D on separate lines, only one correct, wrong options must be believable mistakes. Number 1 to {m}."
    if letter == "B":
        return base + f"Write {m} True or False statements with numbers, 1 mark each, example: 1. 3/4 is bigger than 1/2. (True/False). Mix true and false. Number 1 to {m}."
    if letter == "C":
        n = max(2, m // 2)
        return base + f"Write {n} short calculations worth 2 marks each, total {m} marks. Write Show your working under the heading. Write (2) at end of each question. Number 1 to {n}."
    n = max(2, m // 5) if m >= 10 else 2
    return base + f"Write {n} word problems set in real life, money, sharing, measuring or school. Each needs more than one step. Marks must add to {m}, write marks like (5) at end. Number 1 to {n}."

def section_prompt(letter, m, g, subj, top, trm):
    if subj == "Mathematics":
        return maths_prompt(letter, m, g, top, trm)
    is_lang = "English" in subj or "Afrikaans" in subj
    afr = "Afrikaans" in subj
    head = f"AFDELING {letter} ({m} punte)" if afr else f"SECTION {letter} ({m} marks)"
    lang = "Write EVERYTHING in Afrikaans only, correct spelling. Use (Waar/Onwaar) not True/False. " if afr else ""
    base = lang + f"CAPS Grade {g} {subj} Term {trm} topic {top}. Plain text only. No answers. Write heading {head} only once. "
    base += "Never refer to a story, passage, author or character not written in this section. Never say underlined or bold word, write the word in inverted commas. If you ask for a number of items, give exactly that many. "
    base += f"LEVEL: Only ask content a Grade {g} learner is actually taught in CAPS {subj}. Never use concepts, formulas or words from higher grades. Use simple words a Grade {g} learner understands. If you are unsure whether it is taught in Grade {g}, choose something simpler. For example, in Natural Sciences Grades 4 to 6 never ask about ampere, volt, ohm, resistance, or series and parallel calculations. "
    base += "ACCURACY: Every question must have only ONE correct answer. Multiple choice options must be clearly different from each other, never synonyms or words with nearly the same meaning, and never two options that are both correct. True or False statements must be clearly true or clearly false, never tricky or debatable. Check every fact carefully before writing it, for example a bulb still lights if the battery is turned the other way round. If you are not completely sure a fact is correct, choose a simpler fact you are sure about. "
    base += "SAFETY: A child must never touch a damaged, frayed, sparking, wet or faulty electrical item, plug or cord, and must never switch off a breaker or wall plug to fix it. The correct safe action is always: do not touch it, move away, and tell an adult. Only an adult may switch off the power or repair it. The memo must give this safe action, never tell the child to handle the danger themselves. "
    if letter == "A":
        return base + f"Write {m} multiple choice questions, 1 mark each. Full sentence, options A B C D on separate lines. Number 1 to {m}."
    if letter == "B":
        tf = "(Waar/Onwaar)" if afr else "(True/False)"
        return base + f"Write {m} True or False statements, 1 mark each. Write the full statement, example: 1. A battery provides energy in a circuit. {tf}. Number 1 to {m}."
    if letter == "C":
        n = max(2, m // 2)
        if is_lang:
            return base + f"First write a short passage of 6 to 8 sentences for Grade {g} about {top}, headed LEESSTUK if Afrikaans or PASSAGE if English. Then {n} comprehension and language questions worth 2 marks each, total {m}. Every question answerable from the passage. Write (2) at end. Number 1 to {n}."
        return base + f"Write {n} short questions worth 2 marks each, total {m}. Write (2) at end. Questions must need explanation. Number 1 to {n}."
    n = max(2, m // 5) if m >= 10 else 2
    if is_lang:
        return base + f"Write {n} language or writing tasks, write sentences, correct errors, or short paragraph. NEVER True/False or multiple choice here. Marks must add to {m}, write marks like (5) at end. Number 1 to {n}."
    return base + f"Write 2 scenario questions worth {m//2} marks each, total {m}. Split each question into sub-questions (a) and (b) whose marks add up to {m//2}, for example (a) worth 2 marks and (b) worth 3 marks. Every mark must be for one separate fact, reason or step, so a 3-mark sub-question must ask for three things. Never give 5 marks for two things. Scenarios must be new and safe for a child: a child must never touch damaged wires or plugs, the correct action is move away and tell an adult. Number 1 to 2."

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
                prev = "\n".join(st.session_state["paper_parts"][1:])
                avoid = " IMPORTANT: These questions were already asked in earlier sections. Do NOT repeat the same fact, concept or answer in any form. Choose different subtopics. Already asked:\n" + prev[-2500:] if prev else ""
                sec = clean_section(ask(section_prompt(letter, m, g, subj, top, trm) + avoid, min_len=120), letter)
                if not sec.upper().startswith((f"SECTION {letter}", f"AFDELING {letter}")):
                    sec = head + "\n" + sec
            time.sleep(6)
            with st.spinner(f"Writing Memo Section {letter}..."):
                lang = "Write answers in Afrikaans, correct spelling. Waar/Onwaar only in Section B. " if afr else ""
                if subj == "Mathematics" and letter in "CD":
                    style = "Number EVERY answer. Short working step by step, final answer with unit, marks at end. Under 4 lines each. Do NOT write check, checking or correct. Use x for multiply. "
                elif subj == "Mathematics" and letter == "A":
                    style = "Number EVERY answer. Correct letter and answer, example 1. B - 3/4 (1). "
                elif subj == "Mathematics":
                    style = "Number EVERY answer, example 1. True (1) then 2. False (1). "
                elif letter in "CD":
                    style = "Number EVERY answer, full expected answer in sentences, marks at end. NEVER start with True, False, Waar or Onwaar. For writing tasks give sample answer and mark breakdown. "
                elif letter == "A":
                    style = "Number EVERY answer. Correct letter and FULL option text, example 1. B - Washing hands with soap (1). "
                else:
                    style = "Number EVERY answer, example 1. True (1) then 2. False (1)." 
                level = f"Write answers in simple Grade {g} words only, no higher-grade concepts or words. Give one separate point for every mark, so a 3-mark answer has three points. "
                level += "SAFETY: A child must never touch a damaged, frayed, sparking, wet or faulty electrical item, plug or cord, and must never switch off a breaker, wall switch or wall plug, or pull a plug out, to fix it. The correct safe action is always: do not touch it, move away, and tell an adult. Only an adult may switch off the power or repair it. Never write a memo answer that tells the child to handle the danger themselves. "
                memo = clean_memo(ask(lang + level + style + "No heading. Do not repeat questions. Answer EVERY question, do not stop early. Plain text. Questions: " + sec, min_len=15), letter)
            st.session_state["paper_parts"].append(sec)
            st.session_state["memo_parts"].append(head + "\n" + memo)
            st.session_state["next"] += 1
            st.rerun()
        except Exception as e:
            st.error(f"Section {letter} failed. Wait 1 minute, tap again. Previous sections saved. Error: {e}")
            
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
