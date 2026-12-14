# Contracts to data

Upload a contract and get its date, how long it lasts, its governing law clause and its assignment clause, each highlighted where it was found.

![The page showing a sponsorship contract with its facts highlighted](screenshot.jpg)

I built this to find out when a simple search rule is good enough and when an AI model does better. Both were tested on contracts that lawyers had already marked up.

## Result

| Fact | Rules found | AI found |
|---|---|---|
| Governing law | 95% (91 to 98) | 96% (93 to 98) |
| Agreement date | 83% (77 to 88) | 88% (83 to 93) |
| How long it lasts | 66% (59 to 73) | 89% (84 to 93) |
| Assignment | 85% (79 to 91) | 93% (89 to 97) |

This is recall, the share of the lawyers' answers each method found, on the same 225 contracts. The brackets are 95% ranges from redrawing the contracts 2,000 times. AI is clearly ahead on length. It also scored higher on date and assignment, but those ranges overlap. On governing law the two are about equal.

Contracts name the governing law with a few standard phrases, so a rule can catch them. Length can be "until December 31, 2023", "for three years" or "until the last patent expires", and the rules miss many of those.

I also tried two ways of combining them:

| Method | Precision | Recall | Contracts sent to the AI |
|---|---|---|---|
| Rules only | 87% | 82% | 0 |
| AI only where a rule found nothing | 86% | 89% | 137 |
| Rules for law and assignment, AI for the rest | 90% | 91% | 225 |
| AI only | 91% | 92% | 225 |

Precision is the share of a method's answers that are right. Asking the AI only where a rule found nothing gets most of the gain while sending it 39% fewer contracts.

An earlier test on 30 other contracts put the AI at 97% for both. The larger test is the better guide.

The AI read several contracts at a time, and for 6 of the 225 it saved the answers under the wrong contract's name. They're counted as wrong here; under the right names, the AI would have scored 94% precision and 95% recall. Checking that each quote is really in its contract caught all 6 without needing the lawyers' answers.

## Approach

```mermaid
flowchart TD
    A[510 contracts<br/>with lawyers' answers] --> B[Practice half: 255]
    A --> C[Final half: 255]
    B -->|look at mistakes| D[Rules]
    D --> S[Scoring: right passage<br/>and right value]
    C --> S
    C -->|30, then 225 contracts| E[AI model]
    E -->|answer + exact quote| S
    S --> R[Scores with ranges]
    D --> W[Web page]
    R --> W
    U[Visitor uploads a contract] --> W
    W --> T[Four facts, highlighted,<br/>and a CSV file]
```

The contracts come from CUAD, a public set of 510 US-filed contracts marked up by lawyers. I improved the rules by reading their mistakes on one half, locked them, then scored the other half:

| Fact | Version 1 recall | Version 2 recall | Version 1 precision | Version 2 precision |
|---|---|---|---|---|
| Governing law | 90% | 94% | 97% | 97% |
| Agreement date | 78% | 82% | 84% | 85% |
| How long it lasts | 56% | 64% | 77% | 77% |
| Assignment | 81% | 84% | 91% | 87% |

Both versions are marked the same way here. `results_v2.csv` has every version 2 answer next to the lawyers' answer.

An answer is correct when it's the same passage the lawyers marked and it says the same thing: the same state or country, the same date, or the same length of time. Blank dates such as "____ 2013" count as no date. The AI has to quote the contract, and code checks that the quote is there.

The public page runs only the rules, so it costs nothing to use.

## What changed in version 2

Four AI reviewers, each given an expert role, criticised version 1. I checked their main claims against the code before acting on them.

- Version 1 marked "the laws of Florida" correct when the contract said Delaware, because most of the words matched. Version 2 compares the value too.
- It treated 3/4/2011 and 4/3/2011 as the same date. Version 2 reads dates properly, and the page shows both readings when a date is ambiguous.
- It missed common Australian wording, such as "the laws in force in New South Wales". The tests now cover this.
- It reported scores from 30 contracts with no margin of error.
- The page now reads PDFs, says when a PDF is a scan, and exports a spreadsheet.

Version 1 is still here: `app_v1.py` and [README_v1.md](README_v1.md).

## Limits

- Not tested on Australian contracts. The Australian wordings in the tests are samples, so passing them proves little about real NSW contracts.
- The page returns one clause per fact. A contract can have several assignment clauses, and the page doesn't say which side a clause restricts.
- The marking doesn't check who an assignment clause restricts either.
- It can quote an attached document's clause instead of the main contract's, and it doesn't link a clause to its schedule.
- The final half isn't perfectly unseen. Some version 1 mistakes from it were known before version 2 was written, though the rules were tuned only on the practice half.
- A few contracts in the two halves are near copies of each other.
- The AI answers come from one run per contract with Claude Haiku 5.5 in the Claude app, with instructions that asked it to copy blank dates. The contracts have been public since 2021, so the AI may have seen them in training.

## Run it

You need Python 3.11 or newer. From this folder:

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app.py
```

On Mac or Linux, use `.venv/bin/python` instead of `.venv\Scripts\python`.

`python evaluate.py` repeats the scoring in about a minute and needs nothing installed. `test_app.py` checks the rules and the page.

## Files

| File | What it does |
|---|---|
| `facts.py` | The version 2 rules, and how an answer is marked |
| `evaluate.py` | Scores the rules and the AI; writes `results_v2.csv` and `scores_v2.json` |
| `app.py` | The web page |
| `test_app.py` | Checks for the rules and the page |
| `ai_test.py` | Prepares the 225 contracts for the AI and collects its answers |
| `ai_prompt.md` | What the AI was asked, the same in both tests |
| `ai_answers.json`, `ai_answers_225.json` | Its unedited answers from the first and second test |
| `lesson1.py`, `lesson2.py`, `lesson3.py`, `app_v1.py` | Version 1, built step by step |
| `CUADv1.json.gz` | The contracts, compressed |
| `resources/field-descriptions.csv` | What each of CUAD's 41 fields means |

## How I built this

I built this with Claude Code as a learning project. Claude wrote the code, ran the tests, played the four reviewers and drafted this page. I chose the project, agreed each stage before it was built, and decided how the first AI test would be run.

## Next

- Give the AI one contract at a time, so it can't mix up their names.
- Test on contracts governed by New South Wales law, labelled by two people working separately.

## Data and credit

This is a learning project, not legal advice. The code is under the [MIT licence](LICENSE), which does not cover the contracts.

The contracts are from CUAD v1 by [The Atticus Project](https://github.com/TheAtticusProject/cuad), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). I compressed the file and didn't change its contents. The paper is [CUAD: An Expert-Annotated NLP Dataset for Legal Contract Review](https://arxiv.org/abs/2103.06268).
