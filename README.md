# 📰 Folio — AI-Powered News Research & Summarization

**Project 9 | Data Science & AI Internship**

**Prepared by:** Bhawna Chouhan

Folio turns recent English news into **English or Hindi research briefs**. Compare coverage of two companies, explore how publishers describe each story and check key findings against the **original articles**.

### 🚀 [Launch the live app →][live-app]

[![Streamlit Live App](https://img.shields.io/badge/Streamlit-Live%20App-FF4B4B?logo=streamlit&logoColor=white)][live-app]
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![LangChain 1.7.0](https://img.shields.io/badge/LangChain-1.7.0-1C3C3C?logo=langchain&logoColor=white)
![Groq API](https://img.shields.io/badge/Groq-API-F55036)
![NewsAPI](https://img.shields.io/badge/NewsAPI-English%20News-22577A)

[live-app]: https://project-9-folio-bhawnachouhan-live.streamlit.app/

---

## Try a company comparison

1. Select **Company research** and search for **Reliance Industries** using the last seven days.
2. Open **Overview** and expand a key point to see its source. Follow the publisher link to verify the claim.
3. Search for **Tata Motors** using the same date range, article limit and sort order.
4. Open **Compare** to see which publishers covered both companies and how the tone differs.

## What you can explore

| Feature | What it does |
| --- | --- |
| News search | Find Indian and international coverage by topic, company, date or publisher. |
| AI research brief | Separate reported developments from possible market effects and uncertainties. |
| Coverage analysis | Explore daily article counts, publisher mix, common words and English sentiment. |
| Long articles | Paste up to 18,000 characters. Extract key sentences locally or request a Groq summary. |
| Video | Create a silent MP4 recap or find related YouTube videos with direct watch links. |
| Downloads | Save a PDF, Word, TXT or HTML report, download its CSS or open the source CSV in Excel. |

## Quick start

If your copy includes **Start_Folio.bat**, double-click it on Windows with Python 3.12 and the Python launcher installed. This creates a virtual environment, checks dependencies and starts Streamlit. To run individual steps in VS Code, use the commands below.

**Try Folio without keys.** Select **Paste an article**, enter your own English text, leave **Local only** on and click **Analyse article**. Scroll to the selected sentences and tone score. The app processes text on the machine hosting Streamlit. Run it locally for private use. This feature does not call a model or retrieve news.

## Model, video and export options

**Model** has four friendly names. Balanced Response is the default and follows GROQ_MODEL. Quick Response, Alternative Response and Backup Response use three other distinct Groq models. Choose Backup manually if your account cannot use a model. The labels are presets, not measured speed or quality guarantees. Model identifiers stay in configuration and Python.

**Video** opens after a search or pasted article. Click **Create video recap** to build a silent 720p MP4. Each slide lasts six seconds. AI reports use the executive summary and key points. Without AI, the recap uses up to four headlines or the locally extracted sentences. Long individual passages are limited to 1,200 characters. Download the MP4 to keep it. Folio never publishes this video or creates a public sharing URL.

**Related news videos** is for news searches only. Direct YouTube URLs returned by NewsAPI can play without another key. To search for additional videos inside Folio, enable YouTube Data API v3 in [Google Cloud](https://console.cloud.google.com/apis/library/youtube.googleapis.com), create a key restricted to this API, put it in YOUTUBE_API_KEY in .env and restart Folio. Click **Find YouTube news videos** to search the original time window and topic. This consumes YouTube quota and sends the topic to Google. Select a video to play it, copy its link or open YouTube. A related clip may cover a different story. Check its date and publisher before citing it. An external search link remains available without the key.

**Export** provides a printable PDF, a spreadsheet-friendly source CSV, Word, TXT, a standalone web report and its CSS stylesheet. The PDF recreates the Folio colours and typography on A4 pages. HTML embeds the design rules so the page works by itself. The CSS file contains the styling only. Direct video URLs found before export are included in AI reports.

## 1. Start in VS Code on Windows

1. Clone or download the repository. In VS Code choose **File > Open Folder** and select the folder containing **app.py**. You should see app.py directly in the Explorer.
2. Install Python 3.12 if needed. Open **Terminal > New Terminal** in VS Code. Use PowerShell. Run each command separately.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest -v
```

These commands use the environment directly, so PowerShell activation is unnecessary. If the launcher is missing and `python --version` shows 3.12, replace `py -3.12` with `python`. In VS Code, use **Ctrl+Shift+P > Python: Select Interpreter** and choose .venv.

## 2. Configure your keys privately

Register at [NewsAPI](https://newsapi.org/register) and create a key in [GroqCloud](https://console.groq.com/keys). Open the blank .env in VS Code. If it is missing, create a file named .env beside app.py and use the template below. Add each key after its own equals sign without spaces. Save with Ctrl+S.

```dotenv
NEWS_API_KEY=
GROQ_API_KEY=
GROQ_MODEL=openai/gpt-oss-20b
YOUTUBE_API_KEY=
```

Keep .env local. The .gitignore excludes it, but manually zipping your working folder still includes it. Never show the filled file on screen, in chat or on GitHub. Existing system environment variables take priority. Restart Streamlit after editing keys. For hosted environments use platform secrets and first confirm that the provider plans allow your use. Avoid public deployment with unrestricted access to your quota.

## 3. Check the live services and start the app

The first command requests up to three articles and one Groq brief. Both commands can consume quota when used with real keys.

```powershell
.\.venv\Scripts\python.exe check_live.py "Reliance Industries"
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the Local URL printed in the terminal, usually http://localhost:8501. Stop with Ctrl+C. On macOS or Linux, use `python3.12 -m venv .venv` and replace the Windows executable in every command with `.venv/bin/python`.

## 4. Demonstrate the project

1. Choose **Search news**, enter **Reliance Industries**, choose Company research and seven days, then set the maximum to three under Article limit and publisher filters, then click **Generate brief**.
2. Read a key development. Match its number to the article below it. Expand **Check sources for point 1**, then visit **Sources** and expand **View source text** and open the publisher link to check the date and claim.
3. Explain why a possible business effect needs a separate section from reported facts. Check the risks for missing evidence.
4. Open **Coverage** to inspect publication days, tone, named publishers and common words. Run a second company search using the same filters, then open **Compare**. Point out shared publishers. Comparisons use the saved samples and spend no API quota.
5. Open a previous search in the sidebar. **Export** offers CSV for the source table, PDF, Word, TXT and a styled HTML report with a separate CSS download. Up to five results, including source-only searches, stay in session memory. Refreshing or disconnecting can clear them.
6. Change the summary language to **Hindi** before running a new search. Check the numbers and company names against the English text. Language affects AI prose. The navigation and source titles stay in English.
7. For a long article choose **Paste an article**. Paste up to 18,000 characters of permitted English text. Turn off Local only to send the text to Groq for an AI brief. Never submit sensitive material. The app sends the pasted text to Groq.

## 5. How the code works

| File | Purpose |
| --- | --- |
| app.py | Builds the Streamlit page and sidebar. A form delays requests until submission. The search branch gets news. The paste branch builds one record. Both call summarize_articles. The display function renders the current brief and original evidence. Session state keeps the results during reruns. |
| videos.py | Validates YouTube IDs and performs optional searches. The recap uses fpdf2 for slides, pypdfium2 to render frames and imageio-ffmpeg to encode H.264. Temporary frames are removed when encoding finishes. |
| print_layout.py and report.css | Create styled A4 and web reports. Bundled Noto fonts and uharfbuzz support Hindi shaping. See fonts/LICENSE.txt. |
| insights.py | Local calculations for sentiment, document frequency, original sentences and CSV. |
| style.css | Folio typography, spacing, colours and mobile rules. |
| Start_Folio.bat | Optional Windows launcher. It leaves an existing .env untouched. |
| langchain_config.py | Reads the local .env relative to this file. MODEL sets the default. PROMPT separates instructions from reference data. build_chain connects ChatPromptTemplate, ChatGroq and StrOutputParser with the pipe operator. The parser extracts model text. |
| news_summarizer.py | Handles article retrieval, cleaning, model calls and output checks. See the function guide below. |
| exports.py | report_text assembles the brief with the original source numbers and URLs. report_word builds a Unicode document. report_pdf lays out a printable copy in memory. No downloads are stored on the server. |
| check_live.py | main checks real providers from the terminal. It prints a summary and source links, never the keys. |
| test_project.py | Offline unittest cases use synthetic labels and local mocks. They never supply demonstration news. |
| requirements.txt | Pins the packages used for this build. pip installs their dependencies automatically. |
| .env and .env.example | Local credentials and a blank template for new installations. |
| .gitignore | Excludes local secrets, environments, caches and generated archives from Git. |
| .streamlit/config.toml | Sets the colour theme and hides detailed exception output in the browser. |
| TESTING.md | Records completed checks and the remaining manual tests. |

### Backend function guide

1. **credential** checks the requested key at the moment it is needed. **ResearchError** carries a safe message for the user.
2. **get_news_articles** validates the topic and range, then uses NewsAPI Everything with English, UTC dates and the selected order. It requests up to 30 candidates and retains up to the selected limit. A global search lets the user name a country or company in the query.
3. **clean** handles missing or removed text. **safe_url** filters malformed and non-web links. **normalize** removes unusable rows, skips repeated URLs and assigns source numbers. Articles without links use text as the duplicate key. Tracking parameters and identical titles are also checked. Different URLs may still cover the same event.
4. **summarize_articles** omits URLs from the model input, packages the records as JSON and calls the LangChain sequence with invoke(). Temperature 0.2 encourages consistent phrasing. The prompt asks for short summaries and uncertainty when evidence is thin.
5. **ArticleNote** describes one article summary. **Brief** defines required fields. **validate_brief** checks the JSON, matches article IDs, requires a numbered citation in the executive summary and in every development, checks references like [1] against existing IDs and rejects generated HTTP links. These checks cannot establish factual accuracy or guarantee every claim has a citation. Read the sources.
6. When retrieval succeeds but Groq fails, the page retains the sources. A blank search or empty result never starts summarization.

### What makes the analysis useful

- **Search controls.** Company research puts quotes around a name for an exact phrase query. Topic overview allows broad keywords. Choose newest, relevancy or publisher popularity. Custom UTC dates include both endpoints through the present time. Optional domains restrict the provider query before retrieval.
- **Traceability.** For each key development, the app finds its [n] citations and displays the matching source text and links. This tests reference validity. A human still needs to check whether the cited story actually supports the statement.
- **Local tone.** analyzer loads VADER once. tone uses its English compound score. Scores at least 0.05 are positive and at most -0.05 are negative. Other scores are neutral. A negative term in a positive business context can mislead the rule-based model. Financial advice and price prediction are outside this project.
- **Coverage.** profile counts dated records and named publishers. words filters common English words. Each remaining term counts at most once per article. charts uses pandas to display the retained sample. The date chart covers the earliest to latest known publication day. Missing dates are excluded.
- **Comparison.** compare looks at the intersection of publisher names across two retained samples. A single article may appear in both. Counts are neither total market volume nor independent confirmations.
- **Local reading.** extract scores sentences by frequent words, adjusts for length and restores their order. It preserves up to three original sentences. Local analysis uses English text only.
- **Exports.** evidence_csv escapes formula prefixes for spreadsheet safety. download offers the available formats. metrics reports counts, sources displays the evidence, and choose fills a suggested search without calling an API.

### Library guide

- **pandas** builds tables, **vaderSentiment** estimates tone locally and **python-docx** writes Word files.
- **streamlit** builds the page. **python-dotenv** loads configuration. **newsapi-python** calls NewsAPI through **requests**.
- **langchain** is the framework. The code imports prompts and parsers from **langchain-core** and ChatGroq from **langchain-groq**. The **groq** SDK supplies provider-specific errors.
- **pydantic** validates output. **fpdf2** writes PDF files. **httpx** handles Groq HTTP traffic and the offline request inspection. **PySocks** and **socksio** support proxy environments.
- Python's **datetime** handles UTC ranges, **json** packages records, **re** checks text, **urllib.parse** separates URL parts, **os** reads environment variables, **pathlib** locates .env, **sys** reads command arguments and **unittest** runs tests and mocks.

## 6. Limits and troubleshooting

| Symptom | Action |
| --- | --- |
| No articles | Try 14 or 28 days or fewer search words. The NewsAPI Developer plan can delay stories by 24 hours. |
| Missing or invalid key | Check the spelling in .env and restart the app. Check your provider account and any system variables. |
| Model or format error | Choose another listed model your account allows. Try fewer articles or shorter pasted text. Custom models must support JSON object mode. |
| Quota or network error | Check the provider console, wait for quota reset or reconnect. Repeated clicks may consume more quota. |
| Unexpected PDF characters | Use UTF-8 TXT for non-Western names. The PDF embeds Noto fonts for English and Hindi. Uncommon characters may need different fonts. |

NewsAPI may provide only a headline, description and up to 200 characters in its content field. The app does not scrape publisher websites. Model choices are presets and access depends on your account. Coverage and factual accuracy need human review. Hindi quality evaluation, Gemini fallback and permanent history are possible future work.

## References

[NewsAPI Everything](https://newsapi.org/docs/endpoints/everything) · [NewsAPI plans](https://newsapi.org/pricing) · [Groq models](https://console.groq.com/docs/models) · [Groq JSON output](https://console.groq.com/docs/structured-outputs) · [LangChain ChatGroq](https://docs.langchain.com/oss/python/integrations/chat/groq)

[VADER methods and thresholds](https://github.com/cjhutto/vaderSentiment)

### Model information
Click the circled **i** beside Model to expand the explanation. Click again to close it. Keyboard users can press Tab to focus the icon and Enter or Space to toggle it.
