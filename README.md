# Noticias Fáciles

A local website of today's Spanish news, adapted for learners: simplified to your CEFR level,
grouped by topic, with an English translation when you hover over a sentence, plus vocabulary
and comprehension questions. Click any word to see what it means in that sentence. Built with a 5-step LLM prompt chain on Groq.

## Setup (once)

1. Install Python 3.10+.
2. In this folder, run:
   ```
   pip install -r requirements.txt
   ```
3. Create a free API key at https://console.groq.com/keys
4. Copy `.env.example` to `.env` and paste your key after `GROQ_API_KEY=`.
   (Never share or upload the `.env` file.)

## Daily use

```
python pipeline.py
```
Then open `site/index.html` in your browser. Past days stay available in the date dropdown.

Options: `python pipeline.py --level A2 --per-section 2`

A run (3 sections × 3 articles) takes about 6-10 minutes, because the Groq free tier limits tokens per minute.
When the limit is reached, the script waits and continues automatically.

## For the report

```
python compare_prompts.py --n 3
```
This creates `reports/comparison_<date>.md`, which compares a naive single prompt with the engineered
chain on the same articles and includes judge scores. Use it in "Results and Discussion".

## Run it automatically every day (GitHub Actions)

The repo includes `.github/workflows/daily-news.yml`, which runs the pipeline on GitHub's servers
every morning (08:00 UTC = 09:00 Madrid in winter) and saves the new day to `data/` and `site/`.
Your computer does not need to be on.

To use it in your own copy of this repo:

1. **Fork** this repository (or push your own copy).
2. Go to **Settings → Secrets and variables → Actions → New repository secret**.
   Name: `GROQ_API_KEY`, value: your Groq key. Secrets are hidden and never appear in the code or logs.
3. Go to the **Actions** tab. On a fork, click **"I understand my workflows, go ahead and enable them"**.
4. Open **Daily news → Run workflow** to test it once. A green tick means it worked; a new commit
   "Daily news <date>" appears with that day's files.

If a run fails, GitHub emails you. Open the run in the Actions tab to read the error.
GitHub sometimes starts scheduled runs 10–30+ minutes late.

**Optional – view the site online with GitHub Pages:** Settings → Pages → Source: *Deploy from a branch*,
branch `main`, folder `/ (root)`. Your page is then at `https://<username>.github.io/<repo>/site/`.
Note that this makes the adapted news public.

## Uploading to GitHub safely

`.gitignore` stops `.env` (your API key) from being uploaded **when you use Git or GitHub Desktop**.
It does **not** apply if you drag files into the GitHub website. If you upload through the
website, never include the `.env` file. If a key is ever uploaded by mistake, delete it at
https://console.groq.com/keys and create a new one.

## Files

| File | What it does |
|---|---|
| `prompts.py` | All prompts (adapt, translate, extras, evaluate, naive baseline). Cite these in the report. |
| `pipeline.py` | Fetches RSS news by section and runs the 5-step prompt chain, then saves `data/<date>.json` |
| `llm.py` | Groq connection, JSON repair/retry, rate-limit waiting, usage stats |
| `build_site.py` | Turns the JSON into the static pages in `site/` |
| `compare_prompts.py` | Naive vs engineered prompt experiment |
| `config.py` | Feeds, number of articles, CEFR level, model |
| `.github/workflows/daily-news.yml` | Daily automatic run on GitHub |

## Prompt chain → Five Principles

| Step | Purpose | Principles used |
|---|---|---|
| 1. Adapt | Rewrite news for the CEFR level, pick a topic | Direction (ELE-teacher persona), Format (JSON), Divide Labor |
| 2. Translate | Sentence-by-sentence ES→EN, which powers the hover | Format, Examples (few-shot), Divide Labor |
| 3. Extras | 5 vocabulary items + 3 quiz questions | Direction, Format, Examples |
| 4. Evaluate | LLM judge scores accuracy, omissions, level fit, translation (v2) | Evaluate Quality |
| 5. Glossary | Meaning of every word *in its sentence*, for click-a-word | Direction, Format, Examples (few-shot with an ambiguous word) |

The code also runs automatic checks (sentence/translation counts match, topic is valid,
sentences ≤ 20 words, quiz format, every word has a glossary entry). Any failures appear under "Controles automáticos" on each article.
