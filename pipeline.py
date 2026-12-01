"""Daily pipeline: fetch Spanish news -> 5-step LLM prompt chain -> data/<date>.json -> website.

Steps: 1 adapt to CEFR level, 2 translate sentence by sentence, 3 vocabulary + quiz,
4 quality review (LLM judge), 5 context-aware glossary for click-a-word.

Usage:
    python pipeline.py              # process today's news and build the site
    python pipeline.py --level A2   # override the CEFR level
    python pipeline.py --per-section 2
"""
import argparse
import html
import json
import re
from datetime import date
from pathlib import Path

import config
import prompts
from llm import LLM

DATA_DIR = Path(__file__).parent / "data"


# ------------------------------------------------------------------ fetching
def clean_html(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


STOPWORDS = set("""para como pero sobre este esta estos estas entre desde hasta tras durante donde
cuando porque también tiene tienen había sido será según ante cuyo cuya sus los las del una unos unas
que con por más muy sin han ser fue era hoy ayer""".split())

# Two articles count as the same story if they share at least this share of key words.
# Tuned on real data (1 Dec 2026): same-story pairs ~0.20, different stories 0.00-0.04.
DUPLICATE_THRESHOLD = 0.12


def keywords(article):
    text = (article["title"] + " " + article["summary"][:400]).lower()
    return {w for w in re.findall(r"\w+", text) if len(w) > 3 and w not in STOPWORDS}


def is_duplicate(article, chosen):
    k = keywords(article)
    for other in chosen:
        o = keywords(other)
        if k and o and len(k & o) / len(k | o) >= DUPLICATE_THRESHOLD:
            return True
    return False


def read_feed(source, url):
    import feedparser

    feed = feedparser.parse(url, agent="NoticiasFaciles/1.0 (student project)")
    items = []
    for entry in feed.entries:
        summary = clean_html(entry.get("summary", ""))
        if len(summary.split()) < 15:  # skip items without a usable summary
            continue
        items.append({
            "source": source,
            "title": clean_html(entry.get("title", "")),
            "summary": summary[:1500],
            "link": entry.get("link", ""),
        })
    return items


def fetch_articles(per_section):
    """For each section, take articles round-robin across its feeds, skipping repeated stories."""
    chosen = []
    for section, feeds in config.SECTIONS.items():
        per_feed = []
        for source, url in feeds.items():
            try:
                items = read_feed(source, url)
                print(f"  {section} / {source}: {len(items)} usable items")
                per_feed.append(items)
            except Exception as e:
                print(f"  {section} / {source}: skipped ({e})")

        picked, skipped, i = [], 0, 0
        while len(picked) < per_section and any(i < len(v) for v in per_feed):
            for items in per_feed:
                if i < len(items) and len(picked) < per_section:
                    art = items[i]
                    if is_duplicate(art, chosen + picked):
                        skipped += 1
                    else:
                        picked.append({**art, "section": section})
            i += 1
        if skipped:
            print(f"  {section}: skipped {skipped} repeated stor{'y' if skipped == 1 else 'ies'}")
        if len(picked) < per_section:
            print(f"  {section}: only {len(picked)} article(s) found - check its feeds in config.py")
        chosen += picked
    return chosen


# ------------------------------------------------------------ word glossary
# Very basic words every learner knows; these are not clickable (keeps the LLM call smaller).
BASIC_WORDS = set("""el la los las lo un una unos unas de del a al y e o u en que se le les por con
para su sus mi mis tu tus no sí ya muy más""".split())

WORD_RE = re.compile(r"[^\W\d_]+")  # letters only (handles á, ñ, ü); the site uses the same rule


def extract_words(sentences):
    """Unique lowercase words, in order of appearance, excluding basic words."""
    seen = []
    for s in sentences:
        for w in WORD_RE.findall(s.lower()):
            if w not in BASIC_WORDS and w not in seen:
                seen.append(w)
    return seen


def build_glossary(llm, sentences, level):
    numbered = "\n".join(f"{i}. {s}" for i, s in enumerate(sentences, 1))
    words = extract_words(sentences)
    glossary = {}
    for _ in range(2):  # second pass only re-asks for words the model skipped
        missing = [w for w in words if w not in glossary]
        if not missing:
            break
        out = llm.json(
            prompts.GLOSSARY_SYSTEM.format(level=level),
            prompts.GLOSSARY_USER.format(numbered=numbered, words=", ".join(missing)),
        )
        for entry in out.get("glossary", []):
            w = str(entry.get("word", "")).lower().strip()
            if w in missing and entry.get("en"):
                glossary[w] = {k: entry.get(k, "") for k in ("lemma", "en", "pos", "grammar")}
    still_missing = [w for w in words if w not in glossary]
    return glossary, still_missing


# ------------------------------------------------------------ prompt chain
def check_output(adapted, translations, extras):
    """Deterministic checks the code can do without asking the LLM."""
    issues = []
    n = len(adapted["sentences"])
    if len(translations) != n:
        issues.append(f"translation count {len(translations)} != sentence count {n}")
    if adapted.get("topic") not in config.TOPICS:
        issues.append(f"topic '{adapted.get('topic')}' not in allowed list")
    long = [s for s in adapted["sentences"] if len(s.split()) > 20]
    if long:
        issues.append(f"{len(long)} sentence(s) longer than 20 words")
    if len(extras.get("vocabulary", [])) != 5:
        issues.append(f"{len(extras.get('vocabulary', []))} vocabulary items instead of 5")
    for q in extras.get("questions", []):
        if len(q.get("options", [])) != 3 or q.get("answer") not in (0, 1, 2):
            issues.append("malformed quiz question")
    return issues


def process_article(llm, art, level):
    topics = ", ".join(config.TOPICS)

    # Step 1 - adapt to the learner's level
    adapted = llm.json(
        prompts.ADAPT_SYSTEM.format(level=level, topics=topics),
        prompts.ADAPT_USER.format(title=art["title"], summary=art["summary"]),
    )
    sentences = [s.strip() for s in adapted.get("sentences", []) if s.strip()]
    adapted["sentences"] = sentences

    # Step 2 - translate sentence by sentence (this powers the hover feature)
    numbered = "\n".join(f"{i}. {s}" for i, s in enumerate(sentences, 1))
    tr = llm.json(prompts.TRANSLATE_SYSTEM, prompts.TRANSLATE_USER.format(numbered=numbered))
    by_id = {int(t["id"]): t["en"] for t in tr.get("translations", []) if "id" in t and "en" in t}
    pairs = [{"es": s, "en": by_id.get(i, "")} for i, s in enumerate(sentences, 1)]

    # Step 3 - vocabulary + comprehension questions
    extras = llm.json(
        prompts.EXTRAS_SYSTEM.format(level=level),
        prompts.EXTRAS_USER.format(text=" ".join(sentences)),
    )

    # Step 4 - LLM-as-judge quality review
    evaluation = llm.json(
        prompts.EVALUATE_SYSTEM.format(level=level),
        prompts.EVALUATE_USER.format(
            original=f"{art['title']}\n{art['summary']}",
            adapted=" ".join(sentences),
            english=" ".join(p["en"] for p in pairs),
        ),
    )

    # Step 5 - context-aware glossary for click-a-word
    glossary, missing_words = build_glossary(llm, sentences, level)
    checks = check_output(adapted, by_id, extras)
    if missing_words:
        checks.append(f"{len(missing_words)} word(s) without glossary entry: {', '.join(missing_words[:8])}")

    return {
        **art,
        "glossary": glossary,
        "title_adapted": adapted.get("title", art["title"]),
        "topic": adapted.get("topic", "Sociedad"),
        "pairs": pairs,
        "vocabulary": extras.get("vocabulary", []),
        "questions": extras.get("questions", []),
        "evaluation": evaluation,
        "checks": checks,
    }


def run(level, per_section, llm=None, articles=None):
    llm = llm or LLM()
    if articles is None:
        print("Fetching news...")
        articles = fetch_articles(per_section)
    if not articles:
        raise SystemExit("No articles found. Check your internet connection or the feeds in config.py.")

    results = []
    for n, art in enumerate(articles, 1):
        print(f"[{n}/{len(articles)}] {art['title'][:70]}")
        try:
            results.append(process_article(llm, art, level))
        except Exception as e:
            print(f"    failed, skipping: {e}")

    # Don't overwrite a good page with an empty day (e.g. wrong API key, no internet).
    if not results:
        raise SystemExit("\nAll articles failed, so nothing was saved and the site was not changed. "
                         "See the error messages above.")

    out = {
        "date": date.today().isoformat(),
        "level": level,
        "model": llm.model,
        "stats": llm.stats,
        "articles": results,
    }
    DATA_DIR.mkdir(exist_ok=True)
    path = DATA_DIR / f"{out['date']}.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSaved {len(results)} articles to {path}")
    print(f"LLM stats: {llm.stats}")
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--level", default=config.CEFR_LEVEL)
    parser.add_argument("--per-section", type=int, default=config.ARTICLES_PER_SECTION)
    args = parser.parse_args()
    run(args.level, args.per_section)

    import build_site
    build_site.build()
