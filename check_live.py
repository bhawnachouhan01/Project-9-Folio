"""Optional real provider check. Run only after configuring both local keys."""
import sys
from news_summarizer import credential, get_news_articles, summarize_articles, ResearchError


def main():
    """Check retrieval and generation without printing keys or raw service errors."""
    topic = " ".join(sys.argv[1:]) or "Reliance Industries"
    try:
        credential("GROQ_API_KEY")
        rows = get_news_articles(topic, days=7, limit=3)
        if not rows:
            raise ResearchError("No usable articles. Try another topic.")
        print("Retrieved articles:", len(rows))
        brief = summarize_articles(topic, rows)
        print(brief.executive)
        for row in rows:
            print(row["id"], row["date"], row["url"])
        print("Format checks passed. Compare the claims with the original articles.")
    except ResearchError as error:
        sys.exit(str(error))
    except Exception:
        sys.exit("Live check failed. Check account access and network settings.")


if __name__ == "__main__":
    main()
