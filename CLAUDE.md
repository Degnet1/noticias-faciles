# CLAUDE.md — Noticias Fáciles

## About the project
Course project for Prompt Engineering & Generative AI (Bahçeşehir University).
A local website of daily Spanish news adapted for learners: CEFR-level simplification,
topic grouping, hover-to-translate sentences, vocabulary and comprehension quizzes.
LLM: Groq (OpenAI-compatible API), model set in `config.py`.

The course grades prompt engineering and critical evaluation of LLM output, not web design.
Final deliverable: ~5-page PDF report (12pt, 1.5 spacing) with the 9 sections from the guideline.

## Working rules
- Read the relevant files before changing anything, explain the plan, and wait for approval.
- Always explain WHY a decision is made or WHY something broke, not just what to do.
- Give one clear recommendation, not a list of options. If unsure, say so instead of guessing.
- Never install packages, delete files, or redesign the UI without asking first.
- Defne understands APIs, databases and React; no deep code-level explanations needed.

## Project rules
- All prompts live in `prompts.py`. The report cites them, so keep them there and keep changes deliberate.
  When a prompt changes, note why (it is material for the "Prompt Engineering" section).
- Every prompt step returns strict JSON; `llm.py` handles parsing, retries and rate limits.
- Never print, log or commit the Groq API key. It lives only in `.env`.
- Keep the site static (`build_site.py` → `site/`), openable by double-clicking `site/index.html`.
- Groq free tier is rate-limited (~8K tokens/min on gpt-oss-120b); keep runs small (`ARTICLES_PER_SECTION` in `config.py`).
- Only short RSS summaries are used, with a link to the original article (copyright).

## Commands
- `python pipeline.py` — fetch news, run the prompt chain, build the site
- `python build_site.py` — rebuild pages from existing `data/*.json`
- `python compare_prompts.py --n 3` — naive vs engineered prompt comparison for the report
- `.github/workflows/daily-news.yml` runs the pipeline daily on GitHub Actions; the key comes from the
  `GROQ_API_KEY` repository secret (environment variable), never from a committed file.
- `.env`, logs and the local demo files are in `.gitignore`. Never remove `.env` from it.
