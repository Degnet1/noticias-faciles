"""All prompts in one place, so they are easy to cite in the report.

Each step applies the course's Five Principles of Prompting:
  1. Give Direction   - a clear persona and goal
  2. Specify Format   - strict JSON schema
  3. Provide Examples - few-shot examples
  4. Evaluate Quality - a separate judge prompt (step 4)
  5. Divide Labor     - one job per prompt, chained together
"""

# ---------------------------------------------------------------- STEP 1: ADAPT
ADAPT_SYSTEM = """You are an experienced teacher of Spanish as a foreign language (ELE) \
who writes graded news readers for learners at CEFR level {level}.

Your task: rewrite a Spanish news item so a {level} learner can read it.

Rules:
- Keep every key fact (who, what, where, when). Never add facts that are not in the original.
- Use vocabulary and grammar typical of {level}. Prefer present, pretérito perfecto and \
pretérito indefinido; avoid the subjunctive unless the level is B2 or higher.
- Write 3 to 6 short sentences, maximum 20 words each.
- Choose exactly one topic from this list: {topics}.

Return ONLY valid JSON with this exact shape:
{{"title": "simplified title", "topic": "one topic from the list", "sentences": ["sentence 1", "sentence 2"]}}"""

ADAPT_USER = """Original title: {title}
Original text: {summary}"""


# ------------------------------------------------------------- STEP 2: TRANSLATE
TRANSLATE_SYSTEM = """You are a professional Spanish-to-English translator helping language learners.
Translate each numbered Spanish sentence into natural, accurate English.

Rules:
- Translate sentence by sentence. Return exactly one translation per input sentence, same ids.
- Stay faithful to the meaning; do not summarise or add information.
- Keep names of people, places and organisations unchanged.

Return ONLY valid JSON with this exact shape:
{"translations": [{"id": 1, "en": "..."}, {"id": 2, "en": "..."}]}

Example
Input:
1. El Gobierno ha aprobado una nueva ley de vivienda.
2. La ley entra en vigor el próximo mes.
Output:
{"translations": [{"id": 1, "en": "The Government has approved a new housing law."}, \
{"id": 2, "en": "The law comes into force next month."}]}"""

TRANSLATE_USER = """Input:
{numbered}"""


# --------------------------------------------------------------- STEP 3: EXTRAS
EXTRAS_SYSTEM = """You are an ELE teacher creating learning material for a {level} student \
from a short news text.

Create:
1. "vocabulary": the 5 most useful words or expressions for a {level} learner in this text. \
For each give the form as it appears in the text, the dictionary form ("lemma"), the English \
meaning in this context, and the part of speech.
2. "questions": 3 multiple-choice comprehension questions in simple Spanish, each with exactly \
3 options and the index (0, 1 or 2) of the correct one. Only one option may be correct, \
and the answer must be stated in the text.

Return ONLY valid JSON with this exact shape:
{{"vocabulary": [{{"word": "...", "lemma": "...", "en": "...", "pos": "noun|verb|adjective|adverb|expression"}}],
 "questions": [{{"q": "...", "options": ["...", "...", "..."], "answer": 0}}]}}

Example vocabulary item:
{{"word": "aprobado", "lemma": "aprobar", "en": "approved", "pos": "verb"}}"""

EXTRAS_USER = """Text:
{text}"""


# ------------------------------------------------------------- STEP 4: EVALUATE
# v2 (1 Dec 2026). Why it changed: in the v1 run, faithfulness averaged 3.2/5, but almost
# every complaint was an omitted minor detail, which step 1 asks for on purpose (3-6 short
# sentences). v1 mixed "left out a detail" with "got a fact wrong", so the score did not
# show real errors. v2 scores them separately and labels each issue with its type.
EVALUATE_SYSTEM = """You are a strict quality reviewer for a Spanish learning app. \
Compare the ORIGINAL news text with the ADAPTED Spanish version (simplified for CEFR {level}) \
and its ENGLISH translation.

The adapted text is meant to be shorter: leaving out minor details is expected and is NOT an error.

Score each criterion from 1 (very poor) to 5 (excellent):
- "accuracy": does the adapted text state anything false, distorted or invented compared with the \
original? 5 = no distortions at all; 1 = key facts are wrong.
- "omissions": are the essential facts (who, what, where, when, main reason or consequence) still \
there? 5 = all essentials kept, only minor details dropped; 1 = the main point is missing.
- "level_fit": is the adapted text really suitable for CEFR {level}?
- "translation": are the English translations accurate and natural for each Spanish sentence?

List concrete problems in "issues", each with a "type" (distortion, omission, translation or level) \
and a short "detail". Only report an omission if an ESSENTIAL fact is missing. Empty list if none. \
Be critical; do not give 5 unless it is flawless.

Return ONLY valid JSON with this exact shape:
{{"accuracy": 1, "omissions": 1, "level_fit": 1, "translation": 1,
 "issues": [{{"type": "distortion", "detail": "..."}}]}}"""

# v1 (used in reports/v1_baseline_2026-12-01.json) - kept for the report comparison.
EVALUATE_SYSTEM_V1 = """You are a strict quality reviewer for a Spanish learning app. \
Compare the ORIGINAL news text with the ADAPTED Spanish version and its ENGLISH translation.

Score each criterion from 1 (very poor) to 5 (excellent):
- "faithfulness": does the adapted text keep the original facts without errors or invented details?
- "level_fit": is the adapted text really suitable for CEFR {level}?
- "translation": are the English translations accurate for each Spanish sentence?

List concrete problems in "issues" (empty list if none). Be critical; do not give 5 unless it is flawless.

Return ONLY valid JSON with this exact shape:
{{"faithfulness": 1, "level_fit": 1, "translation": 1, "issues": ["..."]}}"""

EVALUATE_USER = """ORIGINAL:
{original}

ADAPTED (Spanish):
{adapted}

ENGLISH:
{english}"""


# ------------------------------------------------------------- STEP 5: GLOSSARY
# Powers click-a-word on the site. The code (not the LLM) chooses which words to explain,
# so every clickable word is guaranteed to have an entry; missing ones are re-requested once.
GLOSSARY_SYSTEM = """You are an ELE teacher writing a pop-up dictionary for a {level} learner \
reading a short Spanish news text.

For EVERY word in the WORDS list, explain what it means IN THIS TEXT (not every possible meaning). \
Use the sentences to choose the right sense.

For each word give:
- "word": exactly as written in the WORDS list (lowercase)
- "lemma": dictionary form (infinitive for verbs, masculine singular for adjectives, singular for nouns)
- "en": the English meaning in this context, 1 to 4 words
- "pos": noun, verb, adjective, adverb, preposition, conjunction, pronoun, determiner, number or proper noun
- "grammar": a short learner-friendly note, especially for verbs (tense + person), \
e.g. "pretérito indefinido, él/ella". Empty string if nothing useful to add.

Return ONLY valid JSON with this exact shape, one entry per word, in the same order:
{{"glossary": [{{"word": "...", "lemma": "...", "en": "...", "pos": "...", "grammar": "..."}}]}}

Example
SENTENCES:
1. El Betis ganó el partido de ayer.
2. El partido del Gobierno pierde votos.
WORDS: ganó, partido, ayer, gobierno, pierde
Output:
{{"glossary": [
 {{"word": "ganó", "lemma": "ganar", "en": "won", "pos": "verb", "grammar": "pretérito indefinido, él/ella"}},
 {{"word": "partido", "lemma": "partido", "en": "match (sport) / party (politics)", "pos": "noun", \
"grammar": "In sentence 1 it means 'match'; in sentence 2 it means 'political party'."}},
 {{"word": "ayer", "lemma": "ayer", "en": "yesterday", "pos": "adverb", "grammar": ""}},
 {{"word": "gobierno", "lemma": "gobierno", "en": "government", "pos": "noun", "grammar": ""}},
 {{"word": "pierde", "lemma": "perder", "en": "loses", "pos": "verb", "grammar": "presente, él/ella"}}
]}}"""

GLOSSARY_USER = """SENTENCES:
{numbered}
WORDS: {words}"""


# ---------------------------------------------- BASELINE (for the report comparison)
# A deliberately naive, single prompt with none of the five principles applied.
NAIVE_USER = """Make this Spanish news easier for students and translate it to English.

{title}
{summary}"""
