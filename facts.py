"""Version 2 rules: find four facts in a contract, read the value in each, and compare with a lawyer's answer."""
import re

MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
MONTH = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)(?![a-z])\.?"
ONES = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen",
        "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty"]
NUMBERS = {w: i for i, w in enumerate(ONES, 1)} | {"thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "ninety": 90}
ORDINALS = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth", "eleventh",
            "twelfth", "thirteenth", "fourteenth", "fifteenth", "sixteenth", "seventeenth", "eighteenth", "nineteenth",
            "twentieth", "twenty-first", "twenty-second", "twenty-third", "twenty-fourth", "twenty-fifth", "twenty-sixth",
            "twenty-seventh", "twenty-eighth", "twenty-ninth", "thirtieth", "thirty-first"]
DAY = rf"(?:\d{{1,2}}\s*(?:t h|s t|st|nd|rd|th)?|{'|'.join(sorted(ORDINALS, key=len, reverse=True))})"
DATE = (
    rf"\b(?:{MONTH}\s*\d{{1,2}}\s*(?:st|nd|rd|th)?\s*,?\s*\d{{4}}"  # May 1, 2002
    rf"|{DAY}\s*(?:day\s+of\s+|day\s+|of\s+)?{MONTH}\s*(?:day\s+)?(?:,|of|in\s+the\s+year)?\s*\d{{4}}"  # 5 March 2021, fifth day of March 2021
    r"|\d{4}-\d{1,2}-\d{1,2}"  # 2021-03-05
    r"|\d{1,2}(?P<sep>[/.-])\d{1,2}(?P=sep)(?:\d{4}|\d{2}))(?!\d)"  # 5/3/2021, 5.3.21
)
DATE_RE = re.compile(DATE, re.I)


def parse_date(text, day_first=False):
    """First full date in the text as (year, month, day), or None. day_first: read 5/3/2021 as 5 March, as Australians do."""
    m = DATE_RE.search(text)
    if not m:
        return None
    s = m.group().lower()
    if month := re.search(r"[a-z]*(" + "|".join(MONTHS) + ")", re.sub(r"\bday\b|" + "|".join(ORDINALS), " ", s)):
        year = int(re.search(r"\d{4}$", s).group())
        word = re.match("|".join(sorted(ORDINALS, key=len, reverse=True)), s)
        day = ORDINALS.index(word.group()) + 1 if word else int(re.search(r"\d{1,2}(?!\d)", s).group())
        month = MONTHS.index(month.group(1)) + 1
    else:
        a, b, c = (int(n) for n in re.findall(r"\d+", s))
        if a > 31:
            year, month, day = a, b, c
        else:
            year = c if c > 99 else c + (2000 if c < 70 else 1900)
            day, month = (a, b) if a > 12 or (day_first and b <= 12) else (b, a)
    return (year, month, day) if 1 <= month <= 12 and 1 <= day <= 31 else None


def ambiguous(text):
    """True for a date such as 5/3/2021, which is 5 March in Australia and May 3 in the US."""
    return parse_date(text) != parse_date(text, day_first=True)


# A full stop ends a sentence only before a space or the end, and not after an initial or a common short form.
STOP = re.compile(r"(?<![A-Z]\.[A-Z])(?<!\b[A-Z])(?<!\bNo)(?<!\bInc)(?<!\bLtd)(?<!\bPty)(?<!\bCo)(?<!\bCorp)(?<!\bSt)(?<!\bMr)(?<!\bMs)(?<!\bDr)"
                  r"(?<!\bcl)(?<!\bSec)(?<!\bArt)(?<!\bvs)(?<!\d)\.(?=\s|$|[\"”')])|(?<=\d)\.(?=\s+[A-Z(\"“]|\s*$)|\n[ \t]*\n[ \t]*\n")


def sentences(text):
    """(start, end) of each sentence, without the spaces around it."""
    start = 0
    for end in [m.end() for m in STOP.finditer(text)] + [len(text)]:
        piece = text[start:end]
        # a "sentence" over 8,000 characters is a table or a hostile paste, and could slow the rules down
        if piece.strip() and len(piece) < 8_000:
            yield start + len(piece) - len(piece.lstrip()), start + len(piece.rstrip())
        start = end


def rules(*patterns):
    return [re.compile(p, re.I | re.S) for p in patterns]


THIS = r"\bth(?:is|e)\s+(?:[\w'-]+\s+){0,3}(?:agreement|contract|deed|lease|licen[sc]e|addendum|amendment|undertaking)\b"
LAWS = r"\blaws?\b"
GOVERN = r"\b(?:govern(?:ed|s|ing)?|construed|interpreted|construction|interpretation)\b"
UNIT = r"(?:day|week|month|quarter|year|anniversary)s?\b"
LENGTH = rf"(?:{UNIT}|\b(?:19|20)\d\d\b|\bperpetu\w+|\bindefinite\w*|\bevergreen\b|\buntil\b|\bexpir\w+ of\b)"
# Each list runs from the surest wording to the weakest. The first list entry that matches anywhere wins.
RULES = {
    "Governing Law": rules(
        rf"{THIS}.{{0,200}}{GOVERN}.{{0,120}}{LAWS}.{{0,60}}\b(?:of|in)\b",
        rf"{LAWS}.{{0,80}}\b(?:shall|will|must)?\s*(?:govern|appl(?:y|ies))\b.{{0,80}}{THIS}",
        rf"{GOVERN}.{{0,120}}{LAWS}\s+(?:of|in|applicable in|applying in)\b",
        rf"{GOVERN}.{{0,60}}\b(?:by|with|under)\s+(?!applicable|any|the\s)(?:[\w.]+\s+){{1,3}}laws?\b",
        rf"{LAWS}\s+(?:in force in|applicable in|of)\b.{{0,80}}\b(?:govern|appl(?:y|ies))\b",
        rf"{THIS}.{{0,200}}\b(?:in accordance with|under|subject to)\b.{{0,60}}{LAWS}\s+of\s+(?:the\s+)?(?:State|Commonwealth|Province|[A-Z])",
    ),
    "Agreement Date": rules(
        rf"\b(?:dated|made|entered|effective|as of|executed|date)\b(?:(?!\n\s*\n)[^.]){{0,80}}?(?P<answer>{DATE})",
        rf"(?:\A|\n)[ \t]*(?P<answer>{DATE})[ \t]*(?:\n|\Z)",  # alone on its line, as on a cover page
    ),
    "Expiration Date": rules(
        rf"\b(?:term|period|duration)\b[\"”]?\)?(?:\s*\([^)]{{0,40}}\))?\s+of\s+{THIS}(?>.{{0,120}}?\b(?:shall|will|is|begins?|commences?|continues?)\b).{{0,300}}{LENGTH}",
        # (?>...) takes the first match and never retries, so a long hostile paste can't freeze the rule
        rf"{THIS}(?>.{{0,150}}?\b(?:commence|begin|start|continue|remain|extend|be (?:effective|in effect|valid|for)|(?:become|is) (?:effective|valid)|take effect)s?\b)"
        rf"(?>.{{0,300}}?\b(?:until|for|through|expir\w+|terminat\w+|end\w*|period|terms?)\b).{{0,250}}{LENGTH}",
        rf"{THIS}.{{0,60}}(?>\b(?:shall have|has|is for|shall be for)\b.{{0,20}}?\b(?:term|period|duration)\b).{{0,120}}{LENGTH}",
        rf"\b(?:initial|contract|licen[sc]e|service|agreement)\s+(?:term|period)\b(?>.{{0,80}}?\b(?:shall|will|is|means?|begins?|commences?|continues?)\b).{{0,300}}{LENGTH}",
        rf"[\"“]term[\"”].{{0,150}}{LENGTH}",
        rf"\b(?:term|expiry date|expiration date|termination date|terminating date|contract period)\s*[:|]\s*.{{0,120}}{LENGTH}",
        rf"{THIS}.{{0,60}}\b(?:shall|will)?\s*(?:automatically\s+)?(?:expire|end|terminate)s?\s+(?:on|upon|at|when|one|two|three|\d)\b.{{0,120}}{LENGTH}",
        rf"{THIS}.{{0,150}}\b(?:continue|remain)s?\b.{{0,80}}\b(?:in (?:full )?(?:force|effect))\b.{{0,80}}\b(?:until|through|unless)\b",
        rf"{THIS}.{{0,60}}\b(?:commences?|begins?|starts?)\b.{{0,120}}\bcontinues?\b.{{0,40}}\b(?:term|period)\b",
    ),
    "Anti-Assignment": rules(
        rf"\b(?:neither|no)\s+party\b.{{0,120}}\b(?:assign|transfer|novate)\b",
        rf"{THIS}.{{0,150}}\b(?:not|neither|nor)\b.{{0,60}}\b(?:assign(?:ed|able)|transferr?(?:ed|able))\b",
        rf"\b(?:not|neither|nor|no)\b.{{0,80}}\b(?:assign|transfer|novate)\b.{{0,150}}(?:{THIS}|\brights?\b|\bobligations?\b|\bhereunder\b)",
        r"\bassign(?:ed|able|ment)?\b.{0,250}\bwithout\b.{0,80}\b(?:consent|approval|permission|authori[sz]ation)\b",
    ),
}


# Sentences that use the same words but are about something else: what happens after the end, renewal, or breach.
SKIP = {"Expiration Date": re.compile(
    r"\A\W*(?:[\d.()a-z]{1,6}\s+)?(?:[\w ]{0,40}\.\s+)?(?:(?:up)?on|after|following|during|at|for each)\b.{0,30}\b(?:terminat|expir|completion|term\b|calendar)"
    r"|\b(?:during|throughout|end of|for|expir\w+ of|remainder of) the (?:initial )?(?:term|duration) of th"
    r"|\bmay\s+(?:be\s+)?(?:immediately\s+)?terminat|\bright to terminate\b|\bevents? of default\b|\bsurviv", re.I | re.S)}


def find(text, field):
    """The answer as (start, end, how sure: 0 is the surest rule), or None."""
    if field == "Agreement Date":
        top = text[:6_000]  # it is nearly always near the top
        for sure, rule in enumerate(RULES[field]):
            if m := rule.search(top):
                return *m.span("answer"), sure
        return None
    spots = list(sentences(text))
    for sure, rule in enumerate(RULES[field]):
        for start, end in spots:
            if rule.search(text, start, end) and not (field in SKIP and SKIP[field].search(text[start:end])):
                return start, end, sure
    return None


PLACES = re.compile(r"\b(" + "|".join("""
New South Wales|NSW|N\\.S\\.W|Victoria|Queensland|South Australia|Western Australia|Tasmania|Northern Territory|Australian Capital Territory|Australia
|Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky
|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico
|New York|North Carolina|North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont
|Virginia|West Virginia|Washington|Wisconsin|Wyoming|District of Columbia|Puerto Rico
|England|Wales|Scotland|Ireland|Canada|Ontario|Quebec|British Columbia|Alberta|Manitoba|Nova Scotia|China|PRC|Hong Kong|Taiwan|Japan|Korea|Singapore
|India|Israel|Germany|France|Italy|Spain|Switzerland|Netherlands|Belgium|Luxembourg|Sweden|Norway|Denmark|Finland|Austria|Bermuda|Cayman Islands
|New Zealand|Brazil|Mexico|Philippines|Malaysia|Thailand|Russia|Greece|Cyprus|Marshall Islands|British Virgin Islands|Indonesia
""".replace("\n", "").split("|")) + r")\b", re.I)


def places(s):
    short = {"nsw": "new south wales", "n.s.w": "new south wales", "prc": "china"}
    found = {" ".join(p.lower().split()) for p in PLACES.findall(re.sub(r"\s+", " ", s))}
    return {short.get(p, p) for p in found}


def lengths(s):
    """Dates and lengths of time in a sentence: 'three (3) years' and '3 years' both give '3 year'."""
    out = {parse_date(m.group()) for m in DATE_RE.finditer(s)}
    for number, unit in re.findall(rf"\b(\d+|{'|'.join(sorted(NUMBERS, key=len, reverse=True))})\W{{0,3}}(?:\(?\d+\)?)?[\s)-]*(?:calendar\s+|consecutive\s+|full\s+)?(day|week|month|year)s?\b", s, re.I):
        out.add(f"{number if number.isdigit() else NUMBERS[number.lower()]} {unit.lower()}")
    out |= {w[:7] for w in re.findall(r"\b(?:perpetu|indefinite)\w*", s.lower())}
    return out - {None}


def words(s):
    return re.findall(r"\w+", s.lower())


def same_passage(a, b):
    """Half the words in common, or one is most of the other and not over three times as long."""
    a, b = words(a), words(b)
    x, y = set(a), set(b)
    if len(x & y) / max(1, len(x | y)) >= 0.5:
        return True
    short, long = sorted((a, b), key=len)
    return len(short) >= 6 and len(long) <= 3 * len(short) and len(x & y) / len(set(short)) >= 0.9


def agree(x, y):
    return bool(x & y) if x and y else not x and not y


def correct(field, guess, truth):
    """Is the guess the same passage as this lawyer's answer, and does it say the same thing?"""
    if field == "Agreement Date":
        return parse_date(guess) is not None and parse_date(guess) == parse_date(truth)
    if not same_passage(guess, truth):
        return False
    if field == "Governing Law":
        return agree(places(guess), places(truth))
    if field == "Expiration Date":
        return agree(lengths(guess), lengths(truth))
    return True  # shortcut: who a transfer clause restricts isn't checked; add it when the NSW labels record it


def judge(field, guess, truths):
    """correct, wrong, missed, false alarm (nothing there to find) or rightly blank."""
    if field == "Agreement Date":  # a blank such as "____ 2013" isn't a date, whoever wrote it down
        truths = [t for t in truths if parse_date(t)]
        guess = guess if guess and parse_date(guess) else None
    if not truths:
        return "false alarm" if guess else "rightly blank"
    if not guess:
        return "missed"
    return "correct" if any(correct(field, guess, t) for t in truths) else "wrong"
