"""Naive prompt vs engineered prompt chain, on the same articles.

Produces reports/comparison_<date>.md with side-by-side outputs and scores,
ready to use in the report's "Results and Discussion" section.

Usage:
    python compare_prompts.py            # 3 articles
    python compare_prompts.py --n 5
"""
import argparse
import json
from datetime import date
from pathlib import Path

import config
import prompts
from llm import LLM
from pipeline import fetch_articles, process_article

REPORTS = Path(__file__).parent / "reports"


def judge(llm, art, adapted, english):
    return llm.json(
        prompts.EVALUATE_SYSTEM.format(level=config.CEFR_LEVEL),
        prompts.EVALUATE_USER.format(original=f"{art['title']}\n{art['summary']}", adapted=adapted, english=english),
    )


def avg(ev):
    """Mean of the numeric scores (works for both the v1 and v2 reviewer prompts)."""
    keys = ("accuracy", "omissions", "level_fit", "translation") if "accuracy" in ev \
        else ("faithfulness", "level_fit", "translation")
    return round(sum(ev[k] for k in keys) / len(keys), 2)


def main(n, llm=None, articles=None):
    llm = llm or LLM()
    if articles is None:  # one article per section, so the comparison covers different topics
        per_section = -(-n // len(config.SECTIONS))
        articles = fetch_articles(per_section)[:n]
    rows, sections = [], []

    for i, art in enumerate(articles, 1):
        print(f"[{i}/{len(articles)}] {art['title'][:70]}")
        # A) naive: one vague prompt, free text
        naive = llm.text(prompts.NAIVE_USER.format(title=art["title"], summary=art["summary"]))
        naive_ev = judge(llm, art, naive, "(the English translation, if any, is mixed into the text above)")
        # B) engineered: the 4-step chain
        eng = process_article(llm, art, config.CEFR_LEVEL)
        eng_ev = eng["evaluation"]

        rows.append((art["title"][:50], avg(naive_ev), avg(eng_ev), len(eng["checks"])))
        sections.append(f"""### {i}. {art['title']}

**Original ({art['source']}):** {art['summary']}

**A) Naive prompt output:**

```
{naive.strip()}
```

Judge: {json.dumps(naive_ev, ensure_ascii=False)}

Usable for sentence-level hover translation: **no** (free text, no sentence alignment)

**B) Engineered chain output:**

| Spanish ({config.CEFR_LEVEL}) | English |
|---|---|
""" + "\n".join(f"| {p['es']} | {p['en']} |" for p in eng["pairs"]) + f"""

Judge: {json.dumps(eng_ev, ensure_ascii=False)}

Automatic checks: {eng['checks'] or 'all passed'}
""")

    table = "| Article | Naive avg (1-5) | Engineered avg (1-5) | Failed checks (engineered) |\n|---|---|---|---|\n"
    table += "\n".join(f"| {t} | {a} | {b} | {c} |" for t, a, b, c in rows)
    if rows:
        table += f"\n| **Mean** | **{sum(r[1] for r in rows)/len(rows):.2f}** | **{sum(r[2] for r in rows)/len(rows):.2f}** | |"

    report = f"""# Prompt comparison — {date.today().isoformat()}

Model: `{llm.model}` · Level: {config.CEFR_LEVEL} · LLM stats: {llm.stats}

Note: scores come from an LLM judge (same model), which can be biased toward its own
outputs. Spot-check a few results by hand before drawing conclusions.

## Summary

{table}

## Details

""" + "\n---\n\n".join(sections)

    REPORTS.mkdir(exist_ok=True)
    path = REPORTS / f"comparison_{date.today().isoformat()}.md"
    path.write_text(report, encoding="utf-8")
    print(f"Saved {path}")
    return path


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--n", type=int, default=3)
    main(p.parse_args().n)
