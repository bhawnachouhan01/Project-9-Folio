"""Search, filter, and summarize news. Public errors never include service payloads."""
import json
import os
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit, parse_qsl, urlencode, urlunsplit

import groq
from newsapi import NewsApiClient
from newsapi.newsapi_exception import NewsAPIException
from pydantic import BaseModel, Field, ValidationError, constr
from requests.exceptions import RequestException

from langchain_config import MODEL, build_chain


class ResearchError(Exception):
    """An actionable message that is safe to display."""


def credential(name):
    """Check for credentials only when their service is needed."""
    key = os.getenv(name, "").strip()
    if not key:
        raise ResearchError(f"Add {name} to .env and restart Streamlit.")
    return key


def clean(value):
    """Normalize blank fields and removed content."""
    if not isinstance(value, str) or value.strip().lower() == "[removed]":
        return ""
    return " ".join(value.split())


def safe_url(value):
    """Keep publisher links only when they have a recognizable web address."""
    value = clean(value)
    try:
        parts = urlsplit(value)
        if (parts.scheme in ("https", "http") and parts.hostname and
                not parts.username and not re.search(r"[\s\\]", value)):
            return value
    except ValueError:
        pass
    return ""


def story_key(url):
    """Ignore fragments and common marketing IDs when comparing links."""
    parts = urlsplit(url)
    params = [(k,v) for k,v in parse_qsl(parts.query, keep_blank_values=True)
              if not k.lower().startswith("utm_") and k.lower() not in ("gclid", "fbclid")]
    return urlunsplit(("", parts.netloc.lower(), parts.path.rstrip("/"), urlencode(sorted(params)), ""))


def normalize(rows, limit):
    """Keep the first usable copy of each story and assign stable source IDs."""
    records, seen, titles = [], set(), set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        title, desc, body = (clean(row.get(k)) for k in ("title", "description", "content"))
        body = re.sub(r"\[\+\d+ chars\]$", "", body).strip()
        url = safe_url(row.get("url"))
        identity = story_key(url) or (title or desc or body).casefold()
        headline = title.casefold()
        if not (title or desc or body) or identity in seen or (headline and headline in titles):
            continue
        seen.add(identity)
        titles.add(headline)
        source = row.get("source")
        name = clean(source.get("name")) if isinstance(source, dict) else ""
        records.append(dict(id=len(records)+1, title=title[:300] or "Untitled article",
                            source=name or "Unknown publisher", url=url,
                            date=clean(row.get("publishedAt")) or "Date unavailable",
                            description=desc[:900], text=body[:500]))
        if len(records) >= limit:
            break
    return records


def get_news_articles(query, days=7, limit=5, *, dates=None, sort="publishedAt",
                      domains="", company=False):
    """Apply server-side time, publisher, ordering and optional phrase filters."""
    query = query.strip()
    if not 1 <= len(query) <= 500:
        raise ResearchError("Enter a topic between 1 and 500 characters.")
    if not 1 <= days <= 28 or not 1 <= limit <= 10:
        raise ResearchError("Choose 1–28 days and 1–10 articles.")
    key = credential("NEWS_API_KEY")
    now = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
    start, end = now-timedelta(days=days), now
    if dates is not None:
        if len(dates) != 2 or dates[0] > dates[1] or dates[1] > now.date() or (now.date()-dates[0]).days > 28:
            raise ResearchError("Choose a complete date range within the last 28 days.")
        start = datetime.combine(dates[0], datetime.min.time())
        end = min(now, datetime.combine(dates[1], datetime.max.time()).replace(microsecond=0))
    hosts = [h.strip().lower() for h in domains.split(",") if h.strip()]
    if len(hosts)>10 or any(not re.fullmatch(r"(?:[a-z0-9-]+[.])+[a-z]{2,}", h) for h in hosts):
        raise ResearchError("Use up to 10 domains such as bbc.com, reuters.com without https or paths.")
    if company:
        query = '"' + query.replace('"', '').strip() + '"'
        if len(query) <= 2 or len(query)>500:
            raise ResearchError("Enter a valid company name.")
    try:
        result = NewsApiClient(api_key=key).get_everything(
            q=query, language="en", sort_by=sort, page_size=30, domains=",".join(hosts) or None,
            from_param=start.isoformat(), to=end.isoformat())
        rows = result.get("articles")
        if not isinstance(rows, list):
            raise ResearchError("NewsAPI returned an unreadable result. Try again later.")
        return normalize(rows, limit)
    except NewsAPIException as exc:
        data = exc.exception
        code = data.get("code", "") if isinstance(data, dict) else ""
        if code in ("rateLimited", "apiKeyExhausted"):
            raise ResearchError("NewsAPI limit reached. Wait or check your quota.") from None
        if str(code).startswith("apiKey"):
            raise ResearchError("Check NEWS_API_KEY and your NewsAPI account.") from None
        raise ResearchError("NewsAPI rejected the search. Check the topic, dates and plan.") from None
    except RequestException:
        raise ResearchError("NewsAPI connection failed. Check your internet and retry.") from None
    except (ValueError, TypeError, AttributeError):
        raise ResearchError("Check the search filters or try NewsAPI again later.") from None


Text = constr(strip_whitespace=True, min_length=1, max_length=1800)


class ArticleNote(BaseModel):
    id: int
    summary: Text


class Brief(BaseModel):
    executive: Text
    developments: list[Text] = Field(min_length=1, max_length=4)
    implications: Text
    risks: Text
    articles: list[ArticleNote]


def validate_brief(raw, records):
    """Reject incomplete output, unknown reference numbers and generated links."""
    brief = Brief.model_validate_json(raw)
    ids = {item["id"] for item in records}
    notes = {item.id: item.summary for item in brief.articles}
    citations = set()
    for line in [brief.executive, *brief.developments, brief.implications, brief.risks, *notes.values()]:
        refs = re.findall(r"\[([^\]]*)\]", line)
        if any(not re.fullmatch("[0-9]+", ref) for ref in refs):
            raise ValueError("Use separate numbered references")
        citations.update(map(int, refs))
    if any(not re.search(r"\[[0-9]+\]", line) for line in [brief.executive, *brief.developments]):
        raise ValueError("Missing evidence")
    if (set(notes) != ids or len(brief.articles) != len(ids) or not citations <= ids
            or re.search(r"https?://", brief.model_dump_json(), re.I)):
        raise ValueError("Invalid references")
    return brief


def summarize_articles(query, records, model=MODEL, language="English", focus="Topic overview"):
    """Run one chain per batch. Only the original records supply the links."""
    if not records:
        raise ResearchError("No articles to summarize.")
    key = credential("GROQ_API_KEY")
    data = [{k: v for k, v in row.items() if k != "url"} for row in records]
    payload = json.dumps({"topic": query, "records": data}, ensure_ascii=False)
    try:
        raw = build_chain(model, key, language, focus).invoke({"records": payload})
        brief = validate_brief(raw, records)
        if language == "Hindi" and not re.search("[अ-ह]", brief.executive):
            raise ValueError("Missing Hindi output")
        return brief
    except groq.RateLimitError:
        raise ResearchError("Groq limit reached. Wait or try fewer articles.") from None
    except (groq.AuthenticationError, groq.PermissionDeniedError):
        raise ResearchError("Check GROQ_API_KEY and model access.") from None
    except groq.APIConnectionError:
        raise ResearchError("Could not reach Groq. Check your connection and retry.") from None
    except groq.APIStatusError:
        raise ResearchError("Groq request failed. Check model availability or shorten the input.") from None
    except (ValidationError, ValueError):
        raise ResearchError("The brief failed format or source checks. Retry with fewer articles.") from None
    except Exception:
        raise ResearchError("Summary unavailable. Check the Groq model and retry.") from None
