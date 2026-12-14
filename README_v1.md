# Contracts to data

Paste in a contract and see its date, how long it lasts, which law applies and whether it can be transferred, each highlighted where it was found.

![The page showing a sponsorship contract with its facts highlighted](screenshot.jpg)

I built this to answer one question: when is a simple search rule good enough, and when is an AI model worth paying for? I tested both against contracts that lawyers had already marked up.

## Result

The AI and the rules were about equal at finding which law applies. The AI was far better at finding how long a contract lasts. Both read the same 30 contracts.

| Fact | Rules: precision | Rules: recall | AI: precision | AI: recall | Answers that exist |
|---|---|---|---|---|---|
| Which law applies | 91% | 88% | 88% | 92% | 24 |
| Agreement date | 86% | 70% | 87% | 96% | 27 |
| How long it lasts | 83% | 40% | 100% | 96% | 25 |
| Transfer to someone else | 88% | 83% | 94% | 94% | 18 |
| All four | 88% | 69% | 92% | 95% | 94 |

Precision is how often an answer is right. Recall is how many of the existing answers were found.

Contracts nearly always name the law with the same few phrases, so a rule can catch them. The length of a contract can be "until December 31, 2023", "for three years" or "until the last patent expires", and my rule missed most of those.

## Approach

```mermaid
flowchart TD
    A[510 contracts<br/>with lawyers' answers] --> B[Practice half: 255]
    A --> C[Final half: 255]
    B -->|look at mistakes| D[Rules]
    D --> S[Scoring script]
    C --> S
    C -->|30 contracts| E[AI model]
    E -->|answer + exact quote| S
    S --> R[Rules vs AI results]
    D --> W[Web page]
    R --> W
    U[Visitor pastes a contract] --> W
    W --> T[Four facts,<br/>highlighted]
```

The contracts come from CUAD, a public set of 510 contracts marked up by lawyers. I improved the rules by reading their mistakes on one half, then scored them on the other half:

| Fact | Precision | Recall |
|---|---|---|
| Which law applies | 96% | 89% |
| Transfer to someone else | 90% | 80% |
| Agreement date | 83% | 67% |
| How long it lasts | 76% | 56% |

For the AI test I picked 30 contracts at random from that final half. Claude Haiku 5.5 read them on 15 December 2026, following the instructions in [ai_prompt.md](ai_prompt.md). I tried those instructions on three practice contracts first and didn't change them afterwards. The AI saw only the contract text, and its logs show it opened nothing else. It had to quote the contract, and code checked that each quote was really there.

A date counts as correct only if the day, month and year all match. The other answers count if they share at least half their words with a lawyer's answer.

The public page runs only the rules, so it costs nothing to use.

## Limits

- Thirty contracts is a small test. One answer moves a fact's score by 4 to 6 points, so the gap on which law applies means nothing.
- Two AI quotes were marked wrong because the AI skipped a page footer in the middle of a sentence. Accepting them would give it 94% precision and 97% recall.
- The contracts have been public since 2021, so the AI may have seen them in training.
- The AI ran through helpers in the Claude app. A rerun could give slightly different answers.
- A few wrong answers from all 510 contracts were printed before I split them in half, which may flatter the rules slightly.
- The rules treat every full stop as the end of a sentence, so "U.S.A." cuts one short.
- The page shows the sentence about transfer or length. It doesn't turn it into a yes or no, or work out an end date.
- About 1 in 8 of the agreement dates the lawyers marked are incomplete, such as "____ day of ____ 2013". The rule only looks for full dates.

## Run it

You need Python 3.11 or newer. From this folder:

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app.py
```

On Mac or Linux, use `.venv/bin/python` instead of `.venv\Scripts\python`.

To repeat the tests, run `lesson1.py`, `lesson2.py` and `lesson3.py` with Python. They take a few seconds each and need nothing installed. `lesson3.py` scores the saved AI answers and doesn't call a model. `test_app.py` checks the page.

## Files

| File | What it does |
|---|---|
| `lesson1.py` | The first rule (which law applies) and its score |
| `lesson2.py` | All four rules; writes `results.csv` |
| `lesson3.py` | Scores the rules and the AI on the same contracts; writes `comparison.csv` |
| `app.py` | The web page |
| `test_app.py` | Checks for the page |
| `ai_prompt.md`, `ai_answers.json` | What the AI was asked, and its unedited answers |
| `CUADv1.json.gz` | The contracts, compressed |
| `resources/field-descriptions.csv` | What each of CUAD's 41 fields means |

## How I built this

I built this with Claude Code as a learning project. Claude wrote the code, ran the tests and drafted this page. I chose the project, agreed each stage before it was built, and decided how the AI test would be run.

## Next

- Run the AI test on more contracts through the paid API, so others can repeat it exactly.
- Work out the end date from the sentence about length.
- Use the rules where they're strong and the AI only where they're weak, and measure what that costs.

## Data and credit

This is a learning project, not legal advice.

The contracts are from CUAD v1 by [The Atticus Project](https://github.com/TheAtticusProject/cuad), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). I compressed the file and didn't change its contents. The paper is [CUAD: An Expert-Annotated NLP Dataset for Legal Contract Review](https://arxiv.org/abs/2103.06268).
