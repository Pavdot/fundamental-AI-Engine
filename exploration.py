# %%
from dotenv import load_dotenv
from news_api import fetch_news

load_dotenv()
articles = fetch_news()
print(f"{len(articles)} articles reçus d’AskNews")

# %%
from processor import candidate_assets

candidats = []
for article in articles:
    titre = article.get("headline") or ""
    resume = article.get("summary") or ""
    texte = f"{titre}\n{resume}"
    for actif in candidate_assets(texte):
        candidats.append((actif, titre, texte))

print(f"{len(candidats)} candidats article–actif avant le filtre de fraîcheur")
for actif, titre, _ in candidats[:10]:
    print(f"{actif} — {titre}")
# %%
