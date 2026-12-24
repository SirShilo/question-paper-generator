import streamlit as st
import urllib.request, urllib.parse, textwrap, re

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

def clean(text):
    text = text.replace("**", "").replace("*", "").replace("###", "").replace("##", "").replace("#", "")
    text = re.sub(r"^\s*[-.]{3,}\s*$", "", text, flags=re.M)
    text = text.replace("–", "-").replace("—", "-").replace("’", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\n{3,}", "\n\n", text).strip()

def make_pdf(text):
    lines = []
    for part in clean(text).split("\n"):
        lines.extend(textwrap.wrap(part, 95) or [""])
    pages = [lines[i:i+45] for i in range(0, len(lines), 45)] or [[""]]
    objects = []
    def add(obj):
        objects.append(obj.encode("latin-1", "replace")); return len(objects)
    font_id = add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    content_ids = []
    for page in pages:
        stream = "BT /F1 11 Tf 50 800 Td 14 TL\n"
        for line in page:
            safe = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            stream += f"({safe}) Tj T*\n"
        stream += "ET"
        content_ids.append(add(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream"))
    placeholder = len(objects) + len(pages) + 1
    page_ids = [add(f"<< /Type /Page /Parent {placeholder} 0 R /MediaBox [0 0 595 842] /Contents {cid} 0 R /Resources << /Font << /F1 {font_id} 0 R >> >> >>") for cid in content_ids]
    kids = " ".join(f"{p} 0 R" for p in page_ids)
    pages_id = add(f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>")
    catalog_id = add(f"<< /Type /Catalog /Pages {pages_id} 0 R >>")
    pdf = b"%PDF-1.4\n"; offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(pdf)); pdf += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(pdf)
    pdf += f"xref\n0 {len(objects)+1}\n0000000000 65535 f \n".encode()
    for off in offsets: pdf += f"{off:010d} 00000 n \n".encode()
    pdf += f"trailer\n<< /Size {len(objects)+1} /Root {catalog_id} 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return pdf

def ask(prompt):
    url = "https://text.pollinations.ai/" + urllib.parse.quote(prompt)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.read().decode("utf-8", errors="ignore")

if st.button("Generate Question Paper", type="primary"):
    try:
        with st.spinner("Step 1 of 2: Writing paper..."):
            paper = ask(f"""South African CAPS teacher. Write ONLY a Grade {grade} {subject} test, Term {term}, topic {topic}, total {total} marks. No memo, no answers.
Plain text only, no **, no #. Difficulty must be proper Grade {grade} CAPS level, not lower grades.
Multiple choice, matching, true/false = 1 mark each. Short = 2-3 marks. Longer = 4-5 marks. Marks add up to exactly {total}.
Sections A Multiple Choice, B Matching and True/False, C Short Questions, D Application.
Start: {school.upper()} / {subject} GRADE {grade} / Term {term} Topic: {topic} Total: {total} marks / Name: __________ Class: ______ Date: __________""")
        with st.spinner("Step 2 of 2: Writing memorandum..."):
            memo = ask(f"""Write ONLY the full memorandum with correct answers and mark allocation for every question in this Grade {grade} {subject} paper. Plain text, no **, no #. Check calculations carefully.\n\n{paper[:6000]}""")
        st.session_state["paper"] = clean(paper)
        st.session_state["memo"] = clean(memo)
    except Exception as e:
        st.error("It failed to connect. Tap Generate again."); st.write(e)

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
