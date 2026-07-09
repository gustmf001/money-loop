#!/usr/bin/env python3
"""
Extrator de problemas do X
- Lê todos os JSONs brutos do /tmp/money-loop/raw/
- Extrai tweets com intenção de problema/necessidade
- Classifica em categorias
- Salva em /tmp/money-loop/leads/problems.json
"""
import json
import os
import re
from pathlib import Path
from collections import defaultdict

RAW_DIR = Path("/tmp/money-loop/raw")
OUT_DIR = Path("/tmp/money-loop/leads")
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Padrões que indicam problema / necessidade / pedido de ajuda
PROBLEM_PATTERNS = [
    r"\bi need\b", r"\bneed help\b", r"\bhelp me\b", r"\blooking for\b",
    r"\bcan anyone\b", r"\bdoes anyone know\b", r"\bhow (do|can|to)\b",
    r"\bi wish\b", r"\bfrustrat", r"\bsuck", r"\bterrible\b",
    r"\bpaying too much\b", r"\bexpensive\b", r"\balternative to\b",
    r"\bscraping\b", r"\bautomate\b", r"\bbug\b", r"\bbroken\b",
    r"\bslow\b", r"\blost\b", r"\bnot working\b", r"\bhate\b",
    r"\bsaas\b", r"\bapp for\b", r"\btool that\b", r"\bsolution\b",
    r"\bany recommendations\b", r"\bsuggestions\b", r"\brecommend\b",
    r"\bhire\b", r"\bneed a\b", r"\bsomeone (to|who)\b",
    r"\bwilling to pay\b", r"\bbudget\b", r"\bcustomer", r"\bclients\b",
    r"\bcontent\b", r"\bmarketing\b", r"\bseo\b", r"\bleads?\b"
]

# Categorização por palavras-chave
CATEGORIES = {
    "website": ["website", "site", "landing page", "web design", "homepage"],
    "webapp": ["web app", "saas", "dashboard", "portal", "platform"],
    "mobile_app": ["mobile app", "ios", "android", "react native", "flutter"],
    "ai_agent": ["ai agent", "chatbot", "gpt", "llm", "automation", "automate"],
    "automation": ["automate", "workflow", "zapier", "integration", "sync"],
    "marketing": ["marketing", "seo", "ads", "content", "social media", "leads"],
    "data_scraping": ["scraping", "extract data", "crawler", "scrape"],
    "ecommerce": ["shopify", "ecommerce", "store", "product page", "checkout"],
    "design": ["logo", "branding", "banner", "graphic", "ui design", "ux"],
    "data_analytics": ["analytics", "dashboard", "report", "metrics", "kpi"],
    "crm_sales": ["crm", "sales pipeline", "lead gen", "outreach", "prospect"],
    "content_creation": ["content", "blog", "copywriting", "video script", "posts"],
}

# Categoria da solução inferida
SOLUTION_TYPES = {
    "ai_agent": "agente de IA customizado",
    "automation": "automação de workflow",
    "webapp": "webapp / SaaS",
    "website": "site / landing page",
    "mobile_app": "app mobile",
    "data_scraping": "scraper / extrator de dados",
    "ecommerce": "loja / e-commerce",
    "design": "design / branding",
    "data_analytics": "dashboard / analytics",
    "crm_sales": "CRM / automação de vendas",
    "content_creation": "geração de conteúdo automatizada",
    "marketing": "ferramenta de marketing",
}


def categorize(text: str) -> tuple[str, str]:
    """Retorna (categoria, tipo_solucao)"""
    t = text.lower()
    for cat, keywords in CATEGORIES.items():
        if any(k in t for k in keywords):
            return cat, SOLUTION_TYPES[cat]
    return "other", "solução customizada"


def is_problem(tweet: dict) -> bool:
    text = (tweet.get("text") or "").lower()
    if len(text) < 30:
        return False
    return any(re.search(p, text) for p in PROBLEM_PATTERNS)


def extract_handle(tweet: dict) -> str:
    return tweet.get("author", {}).get("screenName") or ""


def extract_name(tweet: dict) -> str:
    return tweet.get("author", {}).get("name") or ""


def extract_user_id(tweet: dict) -> str:
    return tweet.get("author", {}).get("id") or ""


def main():
    all_tweets = []
    seen_ids = set()

    for f in RAW_DIR.glob("*.json"):
        try:
            data = json.loads(f.read_text())
        except Exception as e:
            print(f"[skip] {f.name}: {e}")
            continue
        # twitter-cli returns {"ok":true,"schema_version":"1","data":[...]}
        # Some files may have stdout noise; accept dict or list
        if isinstance(data, dict) and "data" in data:
            tweets = data["data"]
        elif isinstance(data, list):
            tweets = data
        else:
            print(f"[skip] {f.name}: unexpected shape")
            continue
        if not isinstance(tweets, list):
            print(f"[skip] {f.name}: data is not list")
            continue
        for t in tweets:
            if not isinstance(t, dict):
                continue
            tid = t.get("id")
            if not tid or tid in seen_ids:
                continue
            seen_ids.add(tid)
            t["_source_query"] = f.stem
            all_tweets.append(t)

    print(f"Total tweets brutos: {len(all_tweets)}")

    problems = []
    for t in all_tweets:
        if not is_problem(t):
            continue
        cat, solution = categorize(t.get("text", ""))
        problems.append({
            "id": t.get("id"),
            "text": t.get("text", ""),
            "author_id": extract_user_id(t),
            "author_handle": extract_handle(t),
            "author_name": extract_name(t),
            "created_at": t.get("createdAt"),
            "likes": t.get("metrics", {}).get("likes", 0),
            "retweets": t.get("metrics", {}).get("retweets", 0),
            "replies": t.get("metrics", {}).get("replies", 0),
            "views": t.get("metrics", {}).get("views", 0),
            "category": cat,
            "solution_type": solution,
            "source_query": t.get("_source_query"),
        })

    # Ordenar por engajamento (likes + RT*3 + replies*2)
    problems.sort(
        key=lambda x: (x["likes"] + x["retweets"]*3 + x["replies"]*2),
        reverse=True,
    )

    out = OUT_DIR / "problems.json"
    out.write_text(json.dumps(problems, ensure_ascii=False, indent=2))
    print(f"Problemas extraídos: {len(problems)}")
    print(f"Salvo em: {out}")

    # Stats por categoria
    cat_count = defaultdict(int)
    for p in problems:
        cat_count[p["category"]] += 1
    print("\nDistribuição por categoria:")
    for c, n in sorted(cat_count.items(), key=lambda x: -x[1]):
        print(f"  {c:20s} {n:4d}")


if __name__ == "__main__":
    main()
