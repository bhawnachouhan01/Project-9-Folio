# Project 9 validation record

## Completed offline

Python 3.12.16 on Linux, in a clean virtual environment. The Windows commands in README use the equivalent Python executable. Windows and the optional batch launcher were not tested.

- pip check reported no broken requirements.
- 36 unittest checks passed. Run python -m unittest -v from the project directory in the installed environment for individual results.
- The tests cover filters, missing keys, unusable records, duplicate URLs, missing fields, empty results, malformed output, incorrect source IDs, URL validation, redaction, provider failures, session history, long pasted input and TXT/PDF export.
- Real LangChain prompt assembly and parsing ran with a local test message. Another test inspected the serialized Groq request before network transmission. NewsAPI request construction ran with the HTTP boundary replaced. These tests do not establish provider availability.
- The Streamlit health endpoint returned OK. Chromium loaded the form and displayed the blank-topic warning and rendered local extraction with user-entered test text. At a 390-pixel viewport the document width was 390 pixels.
- The live-check script stopped at its missing-key guard. No real news or AI output was recorded.

## Live checks to complete with private credentials

Use the README commands. Record the search time, model, count, one source URL and whether it supports the summary. Do not record keys. Actual results depend on time and plan.

| Input | What to check |
| --- | --- |
| Artificial intelligence investments | Are the stories about investment activity? |
| Electric vehicle market | Are market developments separate from possible effects? |
| Semiconductor industry | Do the source numbers and publication dates match? |
| Reliance Industries | Is the article about the intended company? |
| Global supply chain disruptions | Does the brief distinguish reported disruptions from possible risks? |
| Blank input | A warning appears without a provider request. |
| A random unrelated string | If nothing matches, the page offers a wider range or shorter query. |
| Permitted article text | Check each figure and date against the text you pasted. |

Treat missing citations, inaccurate numbers, unsupported conclusions and incorrect links as issues. Verify the original before presenting. No accuracy score, response time or live result count has been assumed.


## Folio regression checks

The added tests cover missing citations, tracking URLs, publisher and company filters, invalid dates or domains, local extraction, tone and coverage counts, safe CSV output, Hindi text round-tripping in Word, a Hindi script guard, local mode with both providers disabled and two-search comparison without repeat provider calls.

Live Hindi quality remains unverified. Check at least one English and one Hindi brief using the same topic. Assess factual statements against each linked article, and distinguish a citation that exists from a citation that supports the claim. Record the number supported out of the number examined. Do not infer a quality score from passing software tests.

## Media update

Five additional offline checks cover four distinct response presets, direct video link parsing, unavailable video service handling, Hindi PDF and HTML output, and local MP4 creation. The test video was inspected with ffprobe and rendered as H.264 at 1280 by 720 pixels. No live YouTube results, news coverage or provider model access were verified. Check these with your own credentials before the demonstration.

## Final interface check

In Chromium the Model information control opened on click and closed on Enter. The four-response menu remained available. The local article workflow reached the export controls and generated a playable-format MP4 without API keys. The final interface change does not alter how AI reports are validated.
