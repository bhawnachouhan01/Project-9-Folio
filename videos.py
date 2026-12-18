"""On-demand video discovery and private local MP4 production."""
import os
import re
import subprocess
import tempfile
from html import unescape
from pathlib import Path
from threading import Lock
from urllib.parse import urlsplit, parse_qs, urlencode
import requests
from fpdf import FPDF
from print_layout import fonts, INK, RUST, PAPER

PDF_LOCK = Lock()


def watch_url(video_id):
    if isinstance(video_id,str) and re.fullmatch(r"[A-Za-z0-9_-]{11}",video_id):
        return "https://www.youtube.com/watch?v="+video_id
    return ""


def linked_videos(rows):
    """Recognize direct videos in NewsAPI results without guessing a video ID."""
    results = {}
    for row in rows:
        link = urlsplit(row["url"])
        host = link.hostname
        part = link.path.strip("/").split("/")
        video_id = None
        if host=="youtu.be":
            video_id = part[0]
        elif host in ("youtube.com","m.youtube.com","www.youtube.com"):
            if link.path=="/watch":
                video_id = parse_qs(link.query).get("v",[""])[0]
            elif len(part)==2 and part[0] in ("shorts","live","embed"):
                video_id = part[1]
        url = watch_url(video_id)
        if url:
            results[url] = dict(title=row["title"],channel=row["source"],url=url)
    return list(results.values())


def search_link(topic):
    return "https://www.youtube.com/results?"+urlencode({"search_query":topic+" news"})


def youtube_search(topic, language, after, before):
    """Query the YouTube Data API on request. Never expose provider errors or keys."""
    key = os.getenv("YOUTUBE_API_KEY","").strip()
    if not key:
        raise ValueError("Add a YouTube key or use the search link.")
    params = dict(part="snippet",type="video",videoEmbeddable="true",videoCategoryId="25",
                  q=topic[:200],maxResults=4,order="relevance",safeSearch="moderate",
                  relevanceLanguage="hi" if language=="Hindi" else "en",
                  publishedAfter=after,publishedBefore=before)
    try:
        response = requests.get("https://www.googleapis.com/youtube/v3/search",
                                headers={"X-Goog-Api-Key":key},params=params,
                                timeout=12,allow_redirects=False)
        if response.status_code!=200:
            raise ValueError()
        data = response.json()
        results = []
        for entry in data["items"]:
            url = watch_url(entry["id"].get("videoId"))
            snippet = entry["snippet"]
            if url:
                results.append(dict(title=unescape(snippet["title"]),
                                    channel=unescape(snippet["channelTitle"]),url=url))
        return results
    except (requests.RequestException,KeyError,ValueError,TypeError,AttributeError):
        raise ValueError("Video lookup failed. Check YouTube access or quota, or use the search link.") from None


def recap_cards(item):
    """Paginate the summary as 16:9 cards. Preserve source numbers."""
    from insights import extract
    doc = FPDF(unit="pt",format=(1280,720))
    fonts(doc)
    doc.set_auto_page_break(False)
    doc.set_margins(76,50,76)
    brief = item.get("brief")
    if brief:
        points = [("EXECUTIVE SUMMARY",brief.executive)]
        points += [(f"KEY POINT  /  {i}",v) for i,v in enumerate(brief.developments,1)]
    elif item["search"]:
        points = [("HEADLINE",f"[{r['id']}] {r['title']}") for r in item["rows"][:4]]
    else:
        points = [("SELECTED SENTENCE",s) for s in extract(item["rows"][0]["text"])]
    points = [("NEWS RESEARCH",item["topic"])] + points
    for label,value in points:
        doc.add_page()
        doc.set_font("Body",size=43)
        lines = doc.multi_cell(1128,65,value[:1200]+("…" if len(value)>1200 else ""),dry_run=True,output="LINES")
        for offset in range(0,len(lines),6):
            if offset:
                doc.add_page()
            doc.set_fill_color(*PAPER)
            doc.rect(0,0,1280,720,"F")
            doc.set_text_color(*INK)
            doc.set_font("Title",size=46)
            doc.text(76,89,"Folio.")
            doc.set_draw_color(*INK)
            doc.line(76,119,1204,119)
            doc.set_text_color(*RUST)
            doc.set_font("Body",size=23)
            doc.text(76,177,label)
            doc.set_font("Body",size=43)
            doc.set_text_color(*INK)
            for i,line in enumerate(lines[offset:offset+6]):
                doc.set_xy(76,212+65*i)
                doc.cell(1128,64,line)
            doc.set_font("Body",size=21)
            doc.text(76,665,"FOLIO    /    SEE SOURCES IN THE REPORT")
            doc.text(1150,665,str(doc.page_no()))
    return bytes(doc.output())


def make_mp4(item):
    """Render one frame per card. FFmpeg repeats it for six seconds in H.264."""
    import imageio_ffmpeg
    import pypdfium2 as pdfium
    data = recap_cards(item)
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        with PDF_LOCK:
            with pdfium.PdfDocument(data) as pdf:
                for index,page in enumerate(pdf):
                    bitmap = page.render()
                    bitmap.to_pil().save(folder/f"{index:03}.png")
                    bitmap.close()
                    page.close()
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),"-v","error","-nostdin",
                        "-framerate","1/6","-i","%03d.png","-vf","fps=24",
                        "-c:v","libx264","-threads","2","-preset","veryfast","-pix_fmt",
                        "yuv420p","-movflags","+faststart","folio.mp4"],cwd=temp,
                       check=True,timeout=100,capture_output=True)
        return (folder/"folio.mp4").read_bytes()
