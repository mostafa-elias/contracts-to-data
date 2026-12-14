"""Checks for the rules and the web page. Run: python test_app.py"""
import io, time
from pathlib import Path

from pypdf import PdfWriter
from streamlit.testing.v1 import AppTest

from app import FACTS, MAX_CHARS, as_csv, highlight, read_file
from evaluate import is_real
from facts import find, judge, parse_date

def got(text, field):
    hit = find(text, field)
    return text[hit[0]:hit[1]] if hit else None

# Australian wording that version 1 missed.
for field, text in [
    ("Governing Law", "This Agreement is governed by the laws in force in New South Wales."),
    ("Governing Law", "This deed is governed by the law of N.S.W. and each party submits to its courts."),
    ("Expiration Date", "This Agreement begins on the Commencement Date and continues for the Initial Term."),
    ("Expiration Date", "Expiry Date | 30 June 2025"),
    ("Anti-Assignment", "The Supplier must not novate this deed without consent."),
]:
    assert got(text, field) == text, text
for text in ("Dated 5.3.2021 between", "Dated 2021-03-05 between", "This deed is made on the fifth day of March 2021"):
    assert parse_date(got(text, "Agreement Date"), day_first=True) == (2021, 3, 5), text

# Marking: the right sentence with the wrong fact in it is wrong.
law = "This Agreement is governed by the laws of the State of "
assert judge("Governing Law", law + "Delaware.", [law + "Delaware."]) == "correct"
assert judge("Governing Law", law + "Florida.", [law + "Delaware."]) == "wrong"
term = "The term of this Agreement is {} years from signing."
assert judge("Expiration Date", term.format("3"), [term.format("three (3)")]) == "correct"
assert judge("Expiration Date", term.format("ten"), [term.format("three")]) == "wrong"
assert judge("Agreement Date", "March 1, 2005", ["03/01/05"]) == "correct"
assert judge("Agreement Date", "3/4/2011", ["4/3/2011"]) == "wrong"
assert judge("Agreement Date", None, ["____ day of ____ 2013"]) == "rightly blank"
page = "the term is three years Page 4 of 9 from the date of signing"
assert is_real("the term is three years from the date of signing", page)
assert not is_real("the term is ten years from the date of signing", page)

# Pasted code is shown as text, the right date is marked, and nothing in the contract is lost.
text = "Ref May 1, 2002. <script>x</script> This Agreement is dated May 1, 2002."
shown = highlight(text, {"Agreement Date": find(text, "Agreement Date")})
assert "<script>" not in shown and "&lt;script&gt;" in shown
assert shown.count("<mark") == 1 and shown.index("<mark") > shown.index("script")
assert "'=" not in as_csv(text, {f: None for f in FACTS}).decode("utf-8-sig")

# Files: a scan and a broken PDF each get an explanation.
blank = PdfWriter(); blank.add_blank_page(200, 200); out = io.BytesIO(); blank.write(out)
assert "scan" in read_file("scan.pdf", out.getvalue())[1]
assert "couldn't be opened" in read_file("broken.pdf", b"not a pdf")[1]
assert read_file("a.txt", b"Dated 5 March 2021") == ("Dated 5 March 2021", None)
assert "too long" in read_file("a.txt", b"x" * (MAX_CHARS + 1))[1]

# A hostile paste at the size limit must not freeze the page.
for words in ("term of this agreement begin this agreement ", "governed this agreement ", "assign not 1 ", "dated x 1 "):
    paste = ((words * 2000)[:7_990] + ". ") * (MAX_CHARS // 7_992)
    start = time.time()
    for field in FACTS:
        find(paste, field)
    assert time.time() - start < 20, words

def page(button):
    app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=60).run()
    app.button[button].click().run()
    assert not app.exception
    return app, "".join(h.proto.body for h in app.get("html"))

assert "Add a contract first" in page(0)[0].warning[0].value
assert page(1)[1].count("<mark") == 4  # easy example
hard = page(2)[1]
assert hard.count("<mark") + hard.count("Not found") == 4

print("All checks passed")
