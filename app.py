"""Version 2 page: upload or paste a contract and see four facts highlighted. Rules only, no AI. Run: streamlit run app.py"""
import csv, io, json
from html import escape
from pathlib import Path

import streamlit as st
from pypdf import PdfReader

from facts import ambiguous, find, parse_date
from lesson2 import tidy

HERE = Path(__file__).parent
MAX_CHARS = 350_000  # a little longer than the longest contract the rules were tested on
MAX_PAGES = 400
# CUAD field: (name on the page, highlighter colour)
FACTS = {
    "Agreement Date": ("Agreement date", "#FFE66B"),
    "Expiration Date": ("How long it lasts", "#FFC4DD"),
    "Governing Law": ("Governing law clause", "#B4E7FF"),
    "Anti-Assignment": ("Assignment clause", "#C3F0A8"),
}
CHECK = {
    "Agreement Date": "Contracts can also have separate signing and start dates.",
    "Expiration Date": "The dates themselves may be in a schedule.",
    "Governing Law": "Check it's the main contract's clause and not an attached document's.",
    "Anti-Assignment": "Check which side it restricts. There may be more than one clause.",
}
EXAMPLES = {"Try an easy example": "sponsorship.txt", "Try a hard example": "endorsement.txt"}


@st.cache_data
def load_scores():
    return json.loads((HERE / "scores_v2.json").read_text(encoding="utf-8"))


def highlight(text, found):
    """The contract as safe HTML, with each found passage marked and labelled."""
    html, pos = [], 0
    for field, (start, end, _) in sorted(((f, hit) for f, hit in found.items() if hit), key=lambda x: x[1]):
        name, colour = FACTS[field]
        start = max(start, pos)  # two facts can share a sentence
        html.append(escape(text[pos:start]))
        html.append(f'<mark id="{field.replace(" ", "-")}" style="background:{colour}"><b>{name}</b>{escape(text[start:end])}</mark>')
        pos = max(pos, end)
    return "".join(html) + escape(text[pos:])


def read_file(name, data):
    """(text, problem). A scanned PDF has pages but no text, so say so instead of reporting 'not found'."""
    if not name.lower().endswith(".pdf"):
        text = data.decode("utf-8", errors="replace")
    else:
        try:
            pages = PdfReader(io.BytesIO(data)).pages
            if len(pages) > MAX_PAGES:
                return "", f"This PDF has {len(pages)} pages. The limit is {MAX_PAGES}."
            text, empty = "", 0
            for page in pages:
                words = page.extract_text()
                empty += len(words.strip()) < 20
                text += words + "\n"
                if len(text) > MAX_CHARS:
                    break
        except Exception:  # damaged and locked PDFs fail in many different ways
            return "", "This PDF couldn't be opened. It may be damaged or locked with a password."
        if empty > len(pages) / 2:
            return "", "Most pages of this PDF have no readable text, so it's probably a scan. Run text recognition (OCR) on it first."
    if len(text) > MAX_CHARS:
        return "", f"This contract is too long. The limit is {MAX_CHARS:,} characters."
    return text, None


def uploaded():
    file = st.session_state.file
    if file:
        st.session_state.contract, st.session_state.problem = read_file(file.name, file.getvalue())
        st.session_state.show = not st.session_state.problem


def use_example(file):
    st.session_state.contract = (HERE / "examples" / file).read_text(encoding="utf-8")
    st.session_state.show, st.session_state.problem = True, None


def edited():
    st.session_state.show, st.session_state.problem = False, None


def value(field, passage):
    """The date in a plain form, flagged when Australia and the US would read it differently."""
    if field != "Agreement Date":
        return ""
    if ambiguous(passage):
        au, us = parse_date(passage, day_first=True), parse_date(passage)
        return f"{au[0]}-{au[1]:02}-{au[2]:02} if the day comes first, {us[0]}-{us[1]:02}-{us[2]:02} if the month does"
    year, month, day = parse_date(passage)
    return f"{year}-{month:02}-{day:02}"


def as_csv(text, found):
    out = io.StringIO(newline="")
    table = csv.writer(out)
    table.writerow(["fact", "found in the contract", "value"])
    for field, (name, _) in FACTS.items():
        passage = text[slice(*found[field][:2])] if found[field] else ""
        table.writerow([name, tidy(passage), value(field, passage) if passage else ""])
    return out.getvalue().encode("utf-8-sig")


st.set_page_config(page_title="Find four facts in a contract", page_icon="🖍️", layout="wide")
st.html("""<style>
.paper {font-family: Georgia, 'Times New Roman', serif; font-size: 1rem; line-height: 1.65; white-space: pre-wrap;
        overflow-wrap: anywhere; max-height: 75vh; overflow-y: auto; padding: 2rem; border: 1px solid #C9D3DE; background: #fff;}
.paper mark {color: #14233A; padding: .15em .2em; box-decoration-break: clone; -webkit-box-decoration-break: clone; scroll-margin: 4rem;}
.paper mark b {font: 600 .75rem 'Public Sans', sans-serif; background: #14233A; color: #fff; padding: .15em .5em; margin-right: .5em;}
.note {border-left: 10px solid; padding: .1rem 0 .1rem 1rem; margin-bottom: 1.6rem; overflow-wrap: anywhere;}
.note h3 {font-size: 1.05rem; font-weight: 700; margin: 0; padding: 0;}
.note p {margin: .3rem 0;}
.note small {color: #4A5A70; font-size: .85rem;}
</style>""")

st.title("Find four facts in a contract")
st.markdown("Upload or paste a contract to find its date, how long it lasts, its governing law clause and its assignment clause. "
            "Each one is highlighted where it was found.")

st.file_uploader("Contract file (PDF or text)", type=["pdf", "txt"], key="file", on_change=uploaded)
st.text_area("Or paste the contract text", key="contract", height=180, max_chars=MAX_CHARS, on_change=edited,
             placeholder="Paste the full text of a contract in English")
buttons = st.columns(4)
if buttons[0].button("Find the facts", type="primary", width="stretch"):
    st.session_state.show, st.session_state.problem = True, None
for column, (label, file) in zip(buttons[1:], EXAMPLES.items()):
    column.button(label, on_click=use_example, args=(file,), width="stretch")
st.caption("A learning project, not legal advice. Don't use confidential contracts: the text is sent to the computer "
           "running this page. This app doesn't save it.")

scores = load_scores()
text = st.session_state.get("contract", "")
if st.session_state.get("problem"):
    st.error(st.session_state.problem)
elif st.session_state.get("show") and not text.strip():
    st.warning("Add a contract first, or try one of the examples.")
elif st.session_state.get("show"):
    found = {field: find(text, field) for field in FACTS}
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.subheader("The contract")
        st.html(f'<div class="paper" tabindex="0" role="region" aria-label="The contract">{highlight(text, found)}</div>')
    with right:
        st.subheader("What the rules found")
        for field, (name, colour) in FACTS.items():
            if found[field]:
                start, end, sure = found[field]
                passage = " ".join(text[start:end].split())
                short = passage if len(passage) <= 400 else passage[:400].rsplit(" ", 1)[0] + " …"
                good, total = scores["sure"][field]["weak" if sure else "strong"]
                if total < 20:  # too few to say anything about this wording alone
                    good, total = (sum(n) for n in zip(*scores["sure"][field].values()))
                date = f"<p>That's {escape(value(field, passage))}.</p>" if field == "Agreement Date" and ambiguous(passage) else ""
                body = (f'<p>{escape(short)}</p>{date}<p><a href="#{field.replace(" ", "-")}">Show in the contract</a></p>'
                        f"<small>{CHECK[field]} In testing, answers like this were right {good} times out of {total}.</small>")
            else:
                recall = scores["new rules"][field]["recall"]
                body = (f"<p>Not found. It may still be there, so check the contract yourself.</p>"
                        f"<small>In testing, the rules missed or got wrong {1 - recall:.0%} of the answers that existed.</small>")
            st.html(f'<div class="note" style="border-color:{colour}"><h3>{name}</h3>{body}</div>')
        st.download_button("Download as a spreadsheet (CSV)", as_csv(text, found), "contract-facts.csv", "text/csv")
    st.caption("Schedules, attachments and later changes to a contract can alter these answers. The rules were tested on contracts "
               "filed with the US regulator, and haven't been tested on Australian ones.")

st.divider()
st.subheader("Rules or AI?")
test = scores.get("ai test") or scores["first 30"]
count = test["AI only"]["contracts sent to AI"]
st.markdown(f"This page uses fixed search rules, which are free to run. I also gave {count} contracts that lawyers had already marked up "
            "to an AI model, Claude Haiku 5.5. The table shows how many of the lawyers' answers each one found.")


def found_by(way, field):
    s = test[way][field]
    return f"{s['recall']:.0%} ({s['recall range'][0]:.0%} to {s['recall range'][1]:.0%})"


st.table({"Fact": [name for name, _ in FACTS.values()],
          "Rules found": [found_by("Rules only", f) for f in FACTS], "AI found": [found_by("AI only", f) for f in FACTS]})
st.markdown("The brackets show how far each score could move with a different set of contracts. Where the two ranges overlap a lot, "
            "the test can't say which is better. The gap is clearest for how long a contract lasts, which can be written in many ways.")
st.caption("Contracts: [CUAD v1](https://github.com/TheAtticusProject/cuad) by The Atticus Project, "
           "[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).")
