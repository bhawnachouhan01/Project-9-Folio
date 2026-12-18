"""Folio • Streamlit interface. Only a submitted search can spend API quota."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import re

import pandas as pd
import streamlit as st

from exports import report_text, report_pdf, report_word
from insights import extract, tone, profile, evidence_csv
import os
from uuid import uuid4
from langchain_config import response_modes
from print_layout import CSS, report_html
from videos import linked_videos, search_link, youtube_search, make_mp4
from news_summarizer import get_news_articles, summarize_articles, ResearchError

st.set_page_config(page_title="Folio | News research", page_icon="🗞️", layout="wide")
st.html("<style>" + Path(__file__).with_name("style.css").read_text(encoding="utf8") + "</style>")
state = st.session_state
state.setdefault("history", [])
state.setdefault("current", None)
state.setdefault("topic", "")
today = datetime.now(timezone.utc).date()


def choose(topic):
    """Fill the input without sending a request."""
    state.topic = topic
    state.current = None


def metrics(rows):
    """Summarize the selected sample without assuming independent publishers."""
    _, publishers, _, _ = profile(rows)
    a, b, c = st.columns(3)
    a.metric("Articles", len(rows))
    b.metric("Named publishers", len(publishers))
    c.metric("Original links", sum(bool(r["url"]) for r in rows))
    if len(publishers) < 2:
        st.info("Limited publisher diversity. Check another outlet before drawing conclusions.")


def charts(rows):
    """Show daily counts and sentiment for the retained articles only."""
    daily, publishers, tones, terms = profile(rows)
    st.caption("These counts describe the retained sample. The article limit and sort order affect the pattern.")
    if daily:
        st.markdown("#### Articles by publication day")
        first, last = min(daily), max(daily)
        if (datetime.fromisoformat(last)-datetime.fromisoformat(first)).days <= 31:
            dates = pd.date_range(first, last).strftime("%Y-%m-%d")
        else:
            dates = sorted(daily)
        st.bar_chart(pd.DataFrame({"Day":list(dates), "Articles":[daily[d] for d in dates]}),
                     x="Day", y="Articles", color="#16675A", height=210)
    left, right = st.columns(2)
    with left:
        st.markdown("#### Tone of coverage")
        st.bar_chart(pd.DataFrame({"Tone":["Positive","Neutral","Negative"],
                                   "Articles":[tones[k] for k in ("Positive","Neutral","Negative")]}),
                     x="Tone", y="Articles", color="#AA472B", height=220)
    with right:
        st.markdown("#### Publisher mix")
        st.dataframe(pd.DataFrame(publishers.most_common(), columns=["Publisher","Articles"]),
                     hide_index=True)
    st.caption("VADER estimates the tone of English headlines and descriptions. It can miss context and does not predict stock returns.")
    if terms:
        st.markdown("#### Common words")
        st.dataframe(pd.DataFrame(terms.most_common(8), columns=["Word","Articles mentioning it"]),
                     hide_index=True)


def sources(rows, notes):
    """Keep original text and links separate from AI output."""
    for row in rows:
        with st.container(border=True):
            st.text(f"[{row['id']}]  {row['title']}")
            st.text(row["source"] + "  /  " + row["date"])
            if notes:
                st.text(notes[row["id"]])
            st.caption(f"English tone · {row['tone']} ({row['score']:+.2f})")
            with st.expander("View source text"):
                st.text("\n".join(filter(None, [row["description"],row["text"]])) or
                        "Only the headline was available.")
            if row["url"]:
                st.link_button("Open original article", row["url"])


def watch(item):
    """Build the MP4 only on request and keep it in this session."""
    st.markdown("#### Folio video recap")
    st.caption("A silent MP4 with text slides based on your brief or available source text. No external video service required.")
    if not item.get("clip") and st.button("Create video recap"):
        try:
            with st.spinner("Rendering the video…"):
                item["clip"] = make_mp4(item)
        except Exception:
            st.error("Video creation failed. Check the installed packages and FFmpeg access.")
    if item.get("clip"):
        st.video(item["clip"],format="video/mp4")
        st.download_button("Download MP4",item["clip"],"folio_recap.mp4","video/mp4")
        st.caption("This private recap has no public URL. Share the downloaded file if you wish.")
    if not item["search"]:
        return
    st.markdown("#### Related news videos")
    st.caption("These videos are related to the search topic. They are separate from the evidence used for the brief.")
    if os.getenv("YOUTUBE_API_KEY","").strip():
        if st.button("Find YouTube news videos"):
            try:
                clips = youtube_search(item["topic"],item["language"],*item["video_dates"])
                merged = {v["url"]:v for v in linked_videos(item["rows"])+clips}
                item["videos"] = list(merged.values())
                if not clips:
                    st.info("No matching videos found for this date range.")
            except ValueError as error:
                st.warning(str(error))
    elif not item["videos"]:
        st.caption("Add YOUTUBE_API_KEY to .env for in-app video search. You can also search YouTube below.")
    if item["videos"]:
        clips = item["videos"]
        index = st.selectbox("Select video",range(len(clips)),format_func=lambda i:clips[i]["title"],
                             key="video_"+item["uid"])
        clip = clips[index]
        st.text(clip["channel"])
        st.video(clip["url"])
        st.link_button("Watch on YouTube",clip["url"])
        st.code(clip["url"],language=None)
    st.link_button("Search YouTube for this topic",search_link(item["topic"]))


def download(item):
    """Offer matching PDF and web reports, plus the original spreadsheet and text exports."""
    if item.get("brief"):
        text = report_text(item)
    elif item["search"]:
        lines = [item["topic"],item["scope"],"Sources"]
        for r in item["rows"]:
            lines.extend([r["title"],r["source"],r["date"],r["description"],r["url"]])
        text = "\n".join(lines)
    else:
        row = item["rows"][0]
        text = "\n".join([item["topic"],"Local extraction · "+row["tone"],
                          "Selected sentences",*extract(row["text"])])
    a,b = st.columns(2)
    try:
        if item.get("_pdf_text") != text:
            item["_pdf"] = report_pdf(text)
            item["_pdf_text"] = text
        a.download_button("Report · PDF",item["_pdf"],"folio.pdf","application/pdf",width="stretch")
    except Exception:
        a.caption("PDF unavailable. Open the HTML report and print to PDF.")
    b.download_button("Source table · CSV",evidence_csv(item["rows"]),"folio_sources.csv","text/csv",width="stretch")
    a.download_button("Report · Word",report_word(text),"folio.docx",
                      "application/vnd.openxmlformats-officedocument.wordprocessingml.document",width="stretch")
    b.download_button("Report · TXT",text.encode(),"folio.txt","text/plain",width="stretch")
    a.download_button("Styled report · HTML",report_html(text).encode(),"folio.html","text/html",width="stretch")
    b.download_button("Report style · CSS",CSS.encode(),"report.css","text/css",width="stretch")
    st.caption("The HTML file includes the styling. The CSS download contains only the design rules.")


def display(item):
    """Display a saved snapshot, independent of later changes in search settings."""
    rows, brief = item["rows"], item.get("brief")
    st.divider()
    st.subheader("Research brief" if brief else "Source review")
    st.text(item["topic"])
    st.text(item["scope"] + "  /  " + item["model"])
    if item.get("error"):
        st.warning(item["error"])
    if item["search"]:
        metrics(rows)
    tabs = ["Overview","Sources"] + (["Coverage"] if item["search"] else []) + ["Video","Export"]
    sections = st.tabs(tabs)
    notes = {}
    with sections[0]:
        if brief:
            notes = {a.id:a.summary for a in brief.articles}
            st.markdown("#### Executive summary")
            st.text(brief.executive)
            st.markdown("#### Key developments")
            for index, point in enumerate(brief.developments, 1):
                st.text("• " + point)
                with st.expander(f"Check sources for point {index}"):
                    for number in sorted(set(map(int,re.findall(r"\[([0-9]+)\]",point)))):
                        row = rows[number-1]
                        st.text(f"[{number}] {row['source']}  /  {row['title']}")
                        st.text("\n".join(filter(None,[row["description"],row["text"]])) or "Headline only")
                        if row["url"]:
                            st.link_button("Read source", row["url"], key=f"cite{index}_{number}")
            a, b = st.columns(2)
            a.markdown("#### Possible market effects")
            a.text(brief.implications)
            b.markdown("#### Risks and uncertainties")
            b.text(brief.risks)
            st.caption("Source numbers show what to check. Verify important claims with the original publisher.")
        if not item["search"]:
            st.markdown("#### Selected sentences from your text")
            st.caption("Local extraction uses word frequency. These sentences come directly from the input.")
            for sentence in extract(rows[0]["text"]):
                st.text(sentence)
            st.text("Overall English tone · "+rows[0]["tone"])
        elif not brief:
            st.info("Open Sources to read the articles or Coverage to inspect the sample.")
    with sections[1]:
        sources(rows, notes)
    if item["search"]:
        with sections[2]:
            charts(rows)
    with sections[-2]:
        watch(item)
    with sections[-1]:
        download(item)


def compare():
    """Compare two saved searches locally. Never treat a capped sample as total volume."""
    saved = [h for h in state.history if h["search"]]
    if len(saved) < 2:
        st.info("Run two news searches in this session to compare them here.")
        return
    label = lambda i: f"{i+1}. {saved[i]['topic']} • {saved[i]['scope']}"
    a,b = st.columns(2)
    first = a.selectbox("First search", range(len(saved)), format_func=label)
    second = b.selectbox("Second search", [i for i in range(len(saved)) if i!=first], format_func=label)
    groups = []
    for col, i in [(a,first),(b,second)]:
        item = saved[i]
        rows = item["rows"]
        _, pubs, tones, _ = profile(rows)
        groups.append(set(pubs))
        with col:
            st.text(item["topic"])
            st.metric("Articles retained", len(rows))
            st.metric("Named publishers", len(pubs))
            st.text(" · ".join(f"{key} {tones[key]}" for key in ("Positive","Neutral","Negative")))
            if item.get("brief"):
                st.text(item["brief"].executive)
    st.markdown("#### Publishers in both searches")
    st.text(", ".join(sorted(groups[0] & groups[1])) or "No shared named publishers")
    st.caption("Compare similar date ranges, limits and sort orders. Counts reflect these samples only.")


with st.sidebar:
    st.html('<div class="smallcap">Folio &nbsp; / &nbsp; Research desk</div>')
    st.header("Brief settings")
    language = st.selectbox("Summary language", ["English","Hindi"])
    modes = response_modes()
    st.html("""
    <div class="model-row">Model
      <details class="model-info">
        <summary aria-label="Model information">i</summary>
        <div>Balanced Response is the default. Select Quick or Alternative to try
        another model. Choose Backup manually if the selected model fails.</div>
      </details>
    </div>""")
    label = st.selectbox("Model", list(modes), index=1, label_visibility="collapsed")
    model = modes[label]
    st.caption("Source articles stay in English. Model access depends on your account.")
    st.divider()
    st.subheader("Recent research")
    if not state.history:
        st.caption("Your last five reports will appear here for this session.")
    for index, saved in enumerate(state.history):
        if st.button(f"{index+1}. {saved['topic'][:34]}",key=f"saved{index}"):
            state.current = saved
            state.mode = "Search news" if saved["search"] else "Paste an article"
    if state.history and st.button("Clear history"):
        state.history, state.current = [], None
        st.rerun()
    with st.expander("How to use Folio"):
        st.write("Search in English. Check each point against its source. Use Compare to review two searches or Paste an article for a longer text.")
        st.write("Select Local only in paste mode to work without keys. Refreshing can clear your session.")
    st.html('<div class="byline">Prepared by <b>Bhawna Chouhan</b><br>Project 9 · Data Science & AI Internship</div>')

st.html(f'<div class="mast"><div class="brand">Folio<span>.</span></div><div class="eyebrow">News research &nbsp; / &nbsp; {today:%d %b %Y}</div></div>')
mode = st.radio("Workspace", ["Search news","Paste an article","Compare"], horizontal=True,
                label_visibility="collapsed", key="mode")
if mode == "Compare":
    st.html('<div class="headline">Compare <em>coverage.</em></div>')
    compare()
    st.stop()
search = mode == "Search news"
if search:
    st.html('<div class="headline">What’s behind <em>the headlines?</em></div><div class="deck">Research a topic or company, compare coverage and check the sources behind each finding.</div>')
    options = st.columns(4)
    for col, suggestion in zip(options,["Reliance Industries","Electric vehicles","AI investments","Semiconductors"]):
        col.button(suggestion, on_click=choose, args=(suggestion,), width="stretch")
    a,b,c = st.columns([1.25,1,1.2])
    focus = a.selectbox("Research focus", ["Topic overview","Company research"])
    window = b.selectbox("Date range", ["Last 7 days","Last 14 days","Last 28 days","Custom"])
    order = c.selectbox("Article order", ["Newest first","Most relevant","Popular publishers"])
    dates = None
    days = 7
    if window == "Custom":
        dates = st.date_input("Publication dates (UTC)", (today-timedelta(days=7),today),
                              min_value=today-timedelta(days=28),max_value=today)
    else:
        days = int(window.split()[1])
    with st.form("search"):
        query = st.text_input("Research question or keywords", key="topic",max_chars=500,
                              placeholder="Enter an English topic or company name")
        with st.expander("Article limit and publisher filters"):
            limit = st.slider("Maximum articles",1,10,5)
            domains = st.text_input("Publisher domains (optional)",placeholder="bbc.com, reuters.com")
        submit = st.form_submit_button("Generate brief", type="primary",width="stretch")
    st.caption("NewsAPI provides English excerpts. Publication delays depend on your plan.")
    local = False
else:
    st.html('<div class="headline">Read a longer <em>article.</em></div>')
    focus = "Article analysis"
    with st.form("paste"):
        query = st.text_input("Article title",max_chars=300)
        body = st.text_area("English article text",height=185,max_chars=18000)
        local = st.checkbox("Local only · Extract sentences and estimate tone without API keys",value=True)
        st.caption("Turn off local mode for a Groq summary. Only send text you may share.")
        submit = st.form_submit_button("Analyse article", type="primary",width="stretch")

if submit:
    state.current = None
    query = query.strip()
    try:
        if search:
            if not query:
                st.warning("Enter a topic to search.")
                st.stop()
            sort = {"Newest first":"publishedAt","Most relevant":"relevancy","Popular publishers":"popularity"}[order]
            with st.spinner("Checking NewsAPI for matching articles…"):
                rows = get_news_articles(query,days,limit,dates=dates,sort=sort,domains=domains,
                                         company=focus=="Company research")
            period = f"{dates[0]} to {dates[1]}" if dates else window
            scope = f"{focus} / {period} / {order} / Up to {limit} / {domains or 'All publishers'}"
        else:
            if not body.strip():
                st.warning("Paste article text first.")
                st.stop()
            query = query or "Pasted article"
            rows = [dict(id=1,title=query,source="Pasted text",date="Date not supplied",
                         url="",description="",text=body.strip())]
            scope = "Pasted text"
        if not rows:
            st.info("No matching articles. Try a wider date range or a shorter topic.")
            st.stop()
        for row in rows:
            sample = (row["title"]+" "+row["description"]) if search else row["text"]
            row["tone"],row["score"] = tone(sample)
        stamp = datetime.now(timezone.utc).strftime("%d %b %Y %H:%M UTC")
        item = dict(topic=query,scope=scope+" / "+stamp,rows=rows,search=search,
                    language=language,model="Local extraction" if local else label+" / "+language,
                    uid=uuid4().hex, videos=linked_videos(rows))
        if search:
            now = datetime.now(timezone.utc).replace(microsecond=0)
            start = now-timedelta(days=days)
            end = now
            if dates:
                start = datetime.combine(dates[0],datetime.min.time(),timezone.utc)
                end = min(now, datetime.combine(dates[1],datetime.max.time(),timezone.utc))
            item["video_dates"] = [t.strftime("%Y-%m-%dT%H:%M:%SZ") for t in (start,end)]
        if not local:
            try:
                with st.spinner("Writing and checking the research brief…"):
                    item["brief"] = summarize_articles(query,rows,model,language,focus)
            except ResearchError as error:
                item["error"] = str(error)
        state.current = item
        state.history = [item] + state.history[:4]
        st.rerun()
    except ResearchError as error:
        st.error(str(error))
    except Exception:
        st.error("The request failed. Check your settings and try again.")

if state.current and state.current["search"] == search:
    display(state.current)
elif search:
    a,b = st.columns(2,gap="large")
    a.html('<div class="note"><strong>Check the evidence</strong><p>Expand a key point to read its source excerpt and open the original report.</p></div>')
    b.html('<div class="note"><strong>Compare two searches</strong><p>See which publishers appear in both samples and how the tone differs.</p></div>')
