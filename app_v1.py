"""Part 4: a page that highlights four facts in a contract. Rules only, no AI. Run: streamlit run app.py"""
import csv
from html import escape
from pathlib import Path

import streamlit as st

from lesson2 import FIELDS

HERE = Path(__file__).parent
MAX_CHARS = 350_000  # a little longer than the longest contract the rules were tested on
# CUAD field: (name on the page, highlighter colour)
FACTS = {
    "Agreement Date": ("Agreement date", "#FFE66B"),
    "Expiration Date": ("How long it lasts", "#FFC4DD"),
    "Governing Law": ("Which law applies", "#B4E7FF"),
    "Anti-Assignment": ("Transfer to someone else", "#C3F0A8"),
}
EXAMPLES = {
    "Try an easy example": "sponsorship.txt",
    "Try a hard example": "endorsement.txt",
}

@st.cache_data
def scores(file, column):
    """Precision and recall per field, worked out from the saved test results."""
    with open(HERE / file, encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r.get("half", "final") == "final"]
    out = {}
    for field in FACTS:
        mine = [r for r in rows if r["field"] == field]
        right = sum(r[column] == "correct" for r in mine)
        answered = right + sum(r[column] == "wrong" for r in mine)
        out[field] = right / answered, right / sum(bool(r["lawyers' answer"]) for r in mine)
    return out

def highlight(text, found):
    """The contract as safe HTML, with each found passage marked and labelled."""
    spots = sorted((text.find(passage), field, passage) for field, passage in found.items() if passage)
    html, pos = [], 0
    for start, field, passage in spots:
        name, colour = FACTS[field]
        end = start + len(passage)
        start = max(start, pos)  # two facts can share a sentence
        html.append(escape(text[pos:start]))
        html.append(f'<mark id="{field.replace(" ", "-")}" style="background:{colour}"><b>{name}</b>{escape(text[start:end])}</mark>')
        pos = max(pos, end)
    return "".join(html) + escape(text[pos:])

def use_example(file):
    st.session_state.contract = (HERE / "examples" / file).read_text(encoding="utf-8")
    st.session_state.show = True

def edited():
    st.session_state.show = False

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
st.markdown("Paste a contract to see its date, how long it lasts, which law applies and whether it can be transferred. "
            "Each answer is highlighted where it was found.")

st.text_area("Contract text", key="contract", height=220, max_chars=MAX_CHARS, on_change=edited,
             placeholder="Paste the full text of a contract in English")
buttons = st.columns(4)
if buttons[0].button("Find the facts", type="primary", width="stretch"):
    st.session_state.show = True
for column, (label, file) in zip(buttons[1:], EXAMPLES.items()):
    column.button(label, on_click=use_example, args=(file,), width="stretch")
st.caption("A learning project, not legal advice. Don't paste confidential contracts: the text is sent to the computer "
           "running this page. This app doesn't save it.")

text = st.session_state.get("contract", "")
if st.session_state.get("show") and not text.strip():
    st.warning("Paste a contract first, or try one of the examples.")
elif st.session_state.get("show"):
    found = {field: FIELDS[field][0](text) for field in FACTS}
    reliability = scores("results.csv", "result")
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.subheader("The contract")
        st.html(f'<div class="paper" tabindex="0" role="region" aria-label="The contract">{highlight(text, found)}</div>')
    with right:
        st.subheader("What the rules found")
        for field, (name, colour) in FACTS.items():
            precision, recall = reliability[field]
            if found[field]:
                passage = " ".join(found[field].split())
                short = passage if len(passage) <= 400 else passage[:400].rsplit(" ", 1)[0] + " …"
                body = (f'<p>{escape(short)}</p><p><a href="#{field.replace(" ", "-")}">Show in the contract</a></p>'
                        f"<small>In testing, {precision:.0%} of this rule's answers were right.</small>")
            else:
                body = (f"<p>Not found. It may still be there, so check the contract yourself.</p>"
                        f"<small>In testing, this rule missed or got wrong {1 - recall:.0%} of the answers that existed.</small>")
            st.html(f'<div class="note" style="border-color:{colour}"><h3>{name}</h3>{body}</div>')

st.divider()
st.subheader("Would AI do better?")
st.markdown("This page uses fixed search rules. I also tested an AI model, Claude Haiku 5.5, against the same rules on 30 contracts "
            "that lawyers had already marked up. The table shows how many of the lawyers' answers each one found.")
rules, ai = scores("comparison.csv", "rule result"), scores("comparison.csv", "AI result")
st.table({"Fact": [name for name, _ in FACTS.values()],
          "Rules found": [f"{rules[f][1]:.0%}" for f in FACTS], "AI found": [f"{ai[f][1]:.0%}" for f in FACTS]})
st.markdown("The rules nearly match AI on which law applies, because contracts word it in similar ways. AI is far better at how long "
            "a contract lasts, because that can be written in many ways. It's a small test, so only the big gaps mean much.")
st.caption("Contracts: [CUAD v1](https://github.com/TheAtticusProject/cuad) by The Atticus Project, "
           "[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).")
