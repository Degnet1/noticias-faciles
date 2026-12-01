"""Project settings. Edit this file to change sources, level, or model."""

# Spanish news RSS feeds, grouped by the section they appear under on the site.
# If a feed stops working, the pipeline skips it and continues.
# To add a section (e.g. "Cultura"), add a new block with its feeds.
SECTIONS = {
    "Actualidad": {
        "ABC": "https://www.abc.es/rss/2.0/ultima-hora/",
        "20minutos": "https://www.20minutos.es/rss/",
        "El País": "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/portada",
        "Europa Press": "https://www.europapress.es/rss/rss.aspx",
    },
    "Deportes": {
        "ABC": "https://www.abc.es/rss/2.0/deportes/",
        "20minutos": "https://www.20minutos.es/rss/deportes/",
        "El País": "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/deportes/portada",
    },
    "Economía": {
        "ABC": "https://www.abc.es/rss/2.0/economia/",
        "20minutos": "https://www.20minutos.es/rss/economia/",
        "El País": "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/economia/portada",
    },
}

# Articles per section per run. Each article uses 4 LLM calls; the Groq free tier
# allows ~8,000 tokens/minute on gpt-oss-120b, so 3 sections x 3 = 9 articles
# takes roughly 6-10 minutes (the script waits automatically at the limit).
ARTICLES_PER_SECTION = 3

# Target learner level (CEFR): A2, B1, B2, C1
CEFR_LEVEL = "B1"

# Groq model. Alternatives: "llama-3.3-70b-versatile", "llama-3.1-8b-instant" (faster, weaker)
MODEL = "openai/gpt-oss-120b"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"

# Fixed topic list so the LLM groups news consistently.
TOPICS = ["Política", "Economía", "Internacional", "Sociedad", "Cultura", "Deportes", "Ciencia y Tecnología"]
