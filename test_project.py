"""Offline checks only. Test labels are artificial and do not describe news."""
import json
import os
import unittest
from unittest.mock import patch
import requests
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatResult, ChatGeneration
from langchain_groq import ChatGroq
import news_summarizer as n

ROW = dict(title="Test heading", url="https://example.org/test", description="Test excerpt")
DATA = dict(executive="Test [1]", developments=["Point [1]"], implications="Unknown",
            risks="Limited evidence", articles=[dict(id=1, summary="Test")])
RECORDS = n.normalize([ROW], 5)


@patch.dict(os.environ, NEWS_API_KEY="offline", GROQ_API_KEY="offline")
class Core(unittest.TestCase):
    def test_blank_query(self):
        with self.assertRaises(n.ResearchError):
            n.get_news_articles("  ")

    def test_missing_key(self):
        with patch.dict(os.environ, NEWS_API_KEY=""):
            with self.assertRaisesRegex(n.ResearchError, "NEWS_API_KEY"):
                n.get_news_articles("India")

    def test_filters(self):
        # Exercise the installed SDK down to the network boundary.
        with patch("requests.get") as get:
            get.return_value.status_code = 200
            get.return_value.json.return_value = {"articles": []}
            self.assertEqual(n.get_news_articles("Reliance Industries"), [])
            params = get.call_args.kwargs["params"]
            self.assertEqual(params["language"], "en")
            self.assertEqual(params["sortBy"], "publishedAt")
            self.assertLess(params["from"], params["to"])

    def test_missing_fields_and_duplicates(self):
        self.assertEqual(n.normalize([{}, None, ROW, ROW, {"title":"[Removed]"}], 5), RECORDS)
        self.assertEqual(RECORDS[0]["source"], "Unknown publisher")

    def test_bad_url(self):
        self.assertFalse(n.safe_url("javascript:alert(0)"))

    def test_news_errors(self):
        for code, message in [("apiKeyInvalid","NEWS_API_KEY"), ("rateLimited","limit"),
                              ("apiKeyExhausted","limit")]:
            with patch.object(n.NewsApiClient, "get_everything",
                              side_effect=n.NewsAPIException({"code":code})):
                with self.assertRaisesRegex(n.ResearchError, message):
                    n.get_news_articles("India")

    def test_connection(self):
        with patch.object(n.NewsApiClient, "get_everything", side_effect=requests.Timeout):
            with self.assertRaisesRegex(n.ResearchError, "connection"):
                n.get_news_articles("AI")

    def test_empty_batch(self):
        with self.assertRaises(n.ResearchError):
            n.summarize_articles("AI", [])

    def test_chain(self):
        # Run the real prompt, chain and text parser, replacing only model generation.
        reply = ChatResult(generations=[ChatGeneration(message=AIMessage(content=json.dumps(DATA)))])
        with patch.object(ChatGroq, "_generate", return_value=reply) as generate:
            brief = n.summarize_articles("Topic", RECORDS)
            self.assertEqual(brief.executive, DATA["executive"])
            self.assertIn("Test excerpt", str(generate.call_args))
            self.assertNotIn("example.org", str(generate.call_args))

    def test_invalid_brief(self):
        for data in [{}, dict(DATA, executive="See [9]"), dict(DATA, articles=[]),
                     dict(DATA, executive="https://example.org")]:
            with self.assertRaises(ValueError):
                n.validate_brief(json.dumps(data), RECORDS)

    def test_redaction(self):
        with patch.object(n, "build_chain", side_effect=RuntimeError("sensitive")):
            with self.assertRaises(n.ResearchError) as error:
                n.summarize_articles("AI", RECORDS)
            self.assertNotIn("sensitive", str(error.exception))


class Interface(unittest.TestCase):
    def setUp(self):
        from streamlit.testing.v1 import AppTest
        self.ui = AppTest.from_file("app.py", default_timeout=12).run()
        self.assertFalse(self.ui.exception)

    def search(self, query):
        self.ui.text_input[0].set_value(query)
        next(b for b in self.ui.button if b.label in ("Generate brief","Analyse article")).click().run()
        self.assertFalse(self.ui.exception)

    def test_blank(self):
        self.search("")
        self.assertTrue(self.ui.warning)

    def test_empty(self):
        with patch.object(n, "get_news_articles", return_value=[]), patch.object(n, "summarize_articles") as call:
            self.search("Unknown")
            self.assertTrue(self.ui.info)
            call.assert_not_called()

    def test_retain_sources(self):
        with patch.object(n, "get_news_articles", return_value=RECORDS), patch.object(
                n, "summarize_articles", side_effect=n.ResearchError("Limit")):
            self.search("Check")
            self.assertTrue(self.ui.warning)
            self.assertEqual(self.ui.session_state["current"]["rows"][0]["title"], ROW["title"])

    def test_history(self):
        with patch.object(n, "get_news_articles", return_value=RECORDS), patch.object(
                n, "summarize_articles", return_value=n.Brief(**DATA)) as call:
            self.search("Check")
            self.assertEqual(len(self.ui.session_state["history"]), 1)
            self.assertEqual(len(self.ui.get("download_button")), 6)
            self.ui.run()
            call.assert_called_once()

    def test_paste(self):
        with patch.object(n, "get_news_articles") as get, patch.object(
                n, "summarize_articles", return_value=n.Brief(**DATA)) as call:
            self.ui.radio[0].set_value("Paste an article").run()
            self.ui.checkbox[0].uncheck()
            self.ui.text_area[0].set_value("Test " * 3000)
            self.search("Title")
            self.assertEqual(len(call.call_args.args[1][0]["text"]), 14999)
            get.assert_not_called()


class Exports(unittest.TestCase):
    def test_downloads(self):
        from exports import report_text, report_pdf
        txt = report_text(dict(topic="₹ भारत", scope="offline", model="test", rows=RECORDS,
                               brief=n.Brief(**DATA)))
        self.assertIn("भारत", txt)
        self.assertIn(ROW["url"], txt)
        self.assertTrue(report_pdf(txt * 10).startswith(b"%PDF"))

class ProviderFailures(unittest.TestCase):
    @patch.dict(os.environ, GROQ_API_KEY="offline")
    def test_groq_failures(self):
        import httpx
        req = httpx.Request("POST", "https://example.org")
        for status, cls, expected in [(429, n.groq.RateLimitError, "limit"),
                                      (401, n.groq.AuthenticationError, "GROQ_API_KEY"),
                                      (404, n.groq.NotFoundError, "model")]:
            error = cls("private", response=httpx.Response(status, request=req), body=None)
            with patch.object(n, "build_chain", side_effect=error):
                with self.assertRaisesRegex(n.ResearchError, expected):
                    n.summarize_articles("Check", RECORDS)

    def test_request_shape(self):
        import httpx
        # Stop immediately before sending. No external service is contacted.
        class Intercepted(BaseException):
            pass
        def inspect_request(client, request, **kwargs):
            payload = json.loads(request.content)
            self.assertEqual(payload["response_format"], {"type":"json_object"})
            self.assertEqual(payload["model"], n.MODEL)
            raise Intercepted
        with patch.object(httpx.Client, "send", inspect_request):
            with self.assertRaises(Intercepted):
                n.build_chain(n.MODEL, "offline").invoke({"records": "test"})


class FolioAnalysis(unittest.TestCase):
    def test_quote_required(self):
        for changes in [dict(executive="No source"),dict(developments=["Missing citation"]),
                        dict(developments=["Wrong [1,7]"])]:
            with self.assertRaises(ValueError):
                n.validate_brief(json.dumps(dict(DATA, **changes)), RECORDS)

    def test_duplicate_tracking(self):
        tracked = dict(ROW, url=ROW["url"]+"?utm_campaign=test", title="Another heading")
        same = dict(ROW, url=ROW["url"]+"/new")
        self.assertEqual(len(n.normalize([ROW, tracked, same], 10)), 1)

    @patch.dict(os.environ, NEWS_API_KEY="offline")
    def test_company_request(self):
        from datetime import datetime, timezone, timedelta
        today = datetime.now(timezone.utc).date()
        with patch("requests.get") as get:
            get.return_value.status_code = 200
            get.return_value.json.return_value = {"articles":[]}
            n.get_news_articles("Reliance Industries", dates=(today-timedelta(days=3),today),
                                sort="relevancy", domains="bbc.com, reuters.com",company=True)
            params = get.call_args.kwargs["params"]
            self.assertEqual(params["domains"], "bbc.com,reuters.com")
            self.assertEqual(params["q"], '"Reliance Industries"')
            self.assertEqual(params["sortBy"], "relevancy")
            self.assertTrue(params["from"].endswith("00:00:00"))

    @patch.dict(os.environ, NEWS_API_KEY="offline")
    def test_bad_filters(self):
        for options in [dict(domains="https://example.org/news"), dict(dates=())]:
            with self.assertRaises(n.ResearchError):
                n.get_news_articles("Query", **options)

    def test_extraction(self):
        from insights import extract
        text = "Alpha alpha. Beta beta. Gamma gamma. Delta delta."
        result = extract(text)
        self.assertEqual(len(result),3)
        self.assertTrue(all(part in text for part in result))

    def test_tone(self):
        from insights import tone
        self.assertEqual(tone("excellent success")[0], "Positive")
        self.assertEqual(tone("terrible failure")[0], "Negative")

    def test_profile(self):
        from insights import profile
        rows = [dict(RECORDS[0], date="2026-01-02T02:00:00Z",tone="Neutral",source="A"),
                dict(RECORDS[0],tone="Negative")]
        days, pubs, tones, terms = profile(rows)
        self.assertEqual(days, {"2026-01-02":1})
        self.assertEqual(pubs, {"A":1})
        self.assertEqual(terms["test"],2)
        self.assertEqual(sum(tones.values()),2)

    def test_csv(self):
        from insights import evidence_csv
        raw = evidence_csv([dict(RECORDS[0], title="=SUM(1)")])
        self.assertIn("'=SUM(1)",raw.decode("utf-8-sig"))

    def test_word_hindi(self):
        from io import BytesIO
        from docx import Document
        from exports import report_word
        doc = Document(BytesIO(report_word("Executive summary\nपरीक्षण [1]")))
        self.assertEqual(doc.paragraphs[-1].text, "परीक्षण [1]")

    @patch.dict(os.environ, GROQ_API_KEY="offline")
    def test_hindi_guard(self):
        with patch.object(n,"build_chain") as chain:
            chain.return_value.invoke.return_value = json.dumps(DATA)
            with self.assertRaises(n.ResearchError):
                n.summarize_articles("Test", RECORDS, language="Hindi")


class FolioWorkflow(unittest.TestCase):
    def test_local_only(self):
        from streamlit.testing.v1 import AppTest
        ui = AppTest.from_file("app.py",default_timeout=15).run()
        with patch.object(n,"get_news_articles") as get, patch.object(n,"summarize_articles") as model:
            ui.radio[0].set_value("Paste an article").run()
            ui.text_area[0].set_value("First example. Second example.")
            next(b for b in ui.button if b.label=="Analyse article").click().run()
            self.assertFalse(ui.exception)
            self.assertEqual(len(ui.get("download_button")),6)
            get.assert_not_called()
            model.assert_not_called()

    def test_compare(self):
        from streamlit.testing.v1 import AppTest
        ui = AppTest.from_file("app.py",default_timeout=15).run()
        rows = [dict(RECORDS[0],source="Test publisher",date="2026-01-02T00:00:00Z")]
        with patch.object(n,"get_news_articles",return_value=rows) as get, patch.object(
                n,"summarize_articles",return_value=n.Brief(**DATA)) as model:
            for topic in ("Electric vehicles","AI investments"):
                next(b for b in ui.button if b.label==topic).click().run()
                next(b for b in ui.button if b.label=="Generate brief").click().run()
                self.assertFalse(ui.exception)
                self.assertEqual(ui.session_state["current"]["topic"],topic)
            ui.radio[0].set_value("Compare").run()
            self.assertFalse(ui.exception)
            self.assertEqual(len(ui.metric),4)
            self.assertEqual(get.call_count,2)
            self.assertEqual(model.call_count,2)


class MediaTests(unittest.TestCase):
    def test_modes(self):
        from langchain_config import response_modes
        for default in ("custom","llama-3.1-8b-instant","openai/gpt-oss-120b"):
            modes = response_modes(default)
            self.assertEqual(len(set(modes.values())),4)
            self.assertEqual(modes["Balanced Response"],default)

    def test_links(self):
        from videos import linked_videos, search_link
        links = [dict(RECORDS[0],url=url) for url in
                 ["https://youtu.be/abcdefghijk","https://www.youtube.com/watch?v=abcdefghijk",
                  "https://example.org/watch?v=abcdefghijk","https://youtu.be/bad"]]
        self.assertEqual(len(linked_videos(links)),1)
        self.assertIn("A%26B",search_link("A&B"))

    def test_video_error(self):
        from videos import youtube_search
        with patch.dict(os.environ,YOUTUBE_API_KEY="private"), patch("requests.get",side_effect=requests.Timeout):
            with self.assertRaisesRegex(ValueError,"lookup failed"):
                youtube_search("Topic","English","start","end")

    def test_hindi_exports(self):
        from print_layout import report_pdf,report_html
        txt = "परीक्षण\n<unsafe>\nhttps://example.org"
        self.assertIn("&lt;unsafe&gt;",report_html(txt))
        self.assertIn(b"/URI",report_pdf(txt))

    def test_video_creation(self):
        from videos import make_mp4
        clip = make_mp4(dict(topic="Test",search=False,rows=[dict(text="हिंदी परीक्षण")]))
        self.assertIn(b"ftyp",clip[:32])
