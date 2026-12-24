import streamlit as st
import urllib.request
import urllib.parse
import textwrap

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

def make_pdf(text):
    lines = []
    for part in text.split("\n"):
        lines.extend(textwrap.wrap(part, 95) or [""])
    pages = [lines[i:i+45] for i in range(0, len(lines), 45)] or [[""]]
    objects = []
    def add(obj):
        objects.append(obj.encode("latin-1", "replace"))
        return len(objects)
    font_id = add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    page_ids = []
    content_ids = []
    for page in pages:
        stream = "BT /F1 11 Tf 50 800 Td 14 TL\n"
        for line in page:
            safe = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            stream += f"({safe}) Tj T*\n"
        stream += "ET"
        cid = add(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
        content_ids.append(cid)
    pages_id_placeholder = len(objects) + len(pages) + 1
    for cid in content_ids:
        pid = add(f"<< /Type /Page /Parent {pages_id_placeholder} 0 R /MediaBox [0 0 595 842] /Contents {cid} 0 R /Resources << /Font << /F1 {font_id} 0 R >> >> >>")
        page_ids.append(pid)
    kids = " ".join(f"{p} 0 R" for p in page_ids)
    pages_id = add(f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>")
    catalog_id = add(f"<< /Type /Catalog /Pages {pages_id} 0 R >>")
    pdf = b"%PDF-1.4\n"
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(pdf)
    pdf += f"xref\n0 {len(objects)+1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        pdf += f"{off:010d} 00000 n \n".encode()
    pdf += f"trailer\n<< /Size {len(objects)+1} /Root {catalog_id} 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return pdf

def generate():
    prompt = f"""You are a South African CAPS teacher. Write a complete Grade {grade} {subject} test for Term {term} on the topic: {topic}. Total marks: {total}.
Write Section A Multiple Choice, Section B Matching and True/False, Section C Short Questions, Section D Longer/Application Questions.
Marks must add up to exactly {total}. Show marks in brackets. Simple language for Grade {grade}. No placeholders. Real questions.
Start with: {school.upper()} / {subject} GRADE {grade} / Term {term} Topic: {topic} Total: {total} marks / Name: ______ Class: ______ Date: ______
After the paper write exactly ===MEMO=== then the full memorandum with answers for every question."""
    url = "https://text.pollinations.ai/" + urllib.parse.quote(prompt)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.read().decode("utf-8", errors="ignore")

if st.button("Generate Question Paper", type="primary"):
    with st.spinner("Writing your paper... wait 30-60 seconds"):
        try:
            text = generate()
            paper, memo = text.split("===MEMO===", 1) if "===MEMO===" in text else (text, "Memo not separated. Generate again.")
            st.session_state["paper"] = paper.strip()
            st.session_state["memo"] = memo.strip()
        except Exception as e:
            st.error("It failed to connect. Tap Generate again.")
            st.write(e)

if "paper" in st.session_state:
    st.subheader("Question Paper - you can edit it here")
    paper = st.text_area("Paper", st.session_state["paper"], height=600)
    c1, c2 = st.columns(2)
    c1.download_button("Download Paper PDF", make_pdf(paper), "question_paper.pdf", "application/pdf")
    c2.download_button("Download Paper TXT", paper, "question_paper.txt")
    st.subheader("Memorandum - you can edit it here")
    memo = st.text_area("Memo", st.session_state["memo"], height=400)
    c3, c4 = st.columns(2)
    c3.download_button("Download Memo PDF", make_pdf(memo), "memorandum.pdf", "application/pdf")
    c4.download_button("Download Memo TXT", memo, "memorandum.txt")
