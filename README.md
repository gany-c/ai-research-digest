# AI Research Digest

`ai-research-digest` collects recent AI news, papers, and Hugging Face model updates, asks a model running locally through Ollama to synthesize a concise technical briefing, and writes a dated dark-mode HTML dashboard to your Desktop. Every item retains its direct source link. Research papers include their RSS abstract, a plain-English explanation, and glossary definitions. No OpenAI API key or cloud-model account is required.

## Sources

- OpenAI News
- Anthropic (via the supplied Any Feeds endpoint)
- Google AI (official RSS feed)
- Meta AI (official blog page; it does not expose a working RSS endpoint)
- Redwood Research
- Wired AI
- Slashdot
- arXiv `cs.AI`
- Hugging Face News
- Hugging Face trending models (from the public Hub API and model cards)

The **Product and lab announcements** section selects up to **five links total**
across OpenAI, Anthropic, Google AI, Meta AI, and Hugging Face News. It examines up
to 40 recent unseen candidates per source, ranks them by Hacker News points from
exact-URL submissions indexed in the preceding 90 days, and uses publication
recency for ties or when popularity data is absent. The strongest submission's
points are used for a link, not a sum across reposts. This is a Hacker News
engagement proxy, not a claim about overall internet popularity. Each source's
lookup is bounded to 1,000 search matches; outages and unmatched URLs are labeled
as recency fallbacks in the report. There are no per-source quotas in the final
product section, so Google and Meta appear when their links rank in the top five.

Other sections retain the previous two-items-per-source selection behavior,
source engagement and recency ranking, and seven-day history. Only links included
in the final report enter history. Hugging Face model trending scores remain
popularity signals, not accuracy rankings. Unavailable sources are logged and
skipped. All summarization still uses local Ollama; the product-ranking lookup
sends public source domains to the public Hacker News search API.


RSS feeds and Hugging Face metadata are retrieved concurrently with a bounded six-thread pool. Results are restored to the configured source order before deduplication and rendering. Ollama summaries use a separate, configurable two-worker pool and are restored to article order before rendering.

The generated dashboard labels every item by content type, source tier, extraction quality, and publication date. Each article is summarized in a separate, bounded Ollama request so long page extracts cannot crowd other articles out of the response. Summaries attribute claims to their source. Research preprints show separate claim, method, evidence, limitations, and plain-English fields. Source material is selected in this order: arXiv abstract, useful RSS description, useful page metadata, then cleaned article/main page content. Generic site-wide descriptions are rejected as article metadata. Only pages with too little usable text remain marked as insufficient. Unsupported numerical claims are omitted. Similar titles and canonical arXiv identifiers are used to remove cross-source duplicates while preferring primary, better-extracted material.

## Seven-day history

Successful runs record canonical source URLs in `.digest_history.json`. Links recorded today remain eligible, so regenerating today's report produces the best current selection even if it was already generated earlier that day. Only links recorded on one of the preceding seven calendar days are suppressed. Failed runs do not mark items as seen, and the first run after upgrading also scans dated digest files from prior days on the Desktop to avoid repeating their links.

The history path can be overridden with `DIGEST_HISTORY_FILE` in `.env`. To intentionally reset the history, delete `.digest_history.json` while the script is not running.

## Requirements

- Python 3.10 or newer
- [Ollama](https://ollama.com/download) running locally
- A locally downloaded Ollama model (the default is `llama3.2:3b`)
- Internet access when generating and viewing the digest (the HTML loads Marked and DOMPurify from a CDN)

## Install

```bash
git clone <your-repository-url> ai-research-digest
cd ai-research-digest
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cp .env.example .env
```

Install Ollama if needed, then download the default model:

```bash
ollama pull llama3.2:3b
```

The Ollama desktop app normally starts the local service. Alternatively, start it from a terminal:

```bash
ollama serve
```

The default `.env` configuration is:

```dotenv
OLLAMA_MODEL=llama3.2:3b
OLLAMA_URL=http://127.0.0.1:11434
OLLAMA_WORKERS=2
```

You can replace `llama3.2:3b` with any model shown by `ollama list`. `OLLAMA_WORKERS` controls concurrent summary requests and is limited to 1–4; the conservative default is 2. Reduce it to 1 if the computer experiences memory pressure. The application permits only loopback Ollama URLs, ensuring prompts stay on this computer. Do not commit `.env`; it is excluded by `.gitignore`.

## Run

```bash
python main.py
```

The output is written to:

```text
~/Desktop/ai_research_digest_YYYY-MM-DD.html
```

To choose a different location:

```bash
python main.py --output ./ai_research_digest.html
```

Open the generated file in a web browser. The dated default name preserves earlier daily digests. An explicit `--output` path is replaced when reused.

The console prints timestamped progress for feed retrieval, page extraction, each Ollama summary, overview generation, HTML writing, and history updates. Ollama entries include an `[item/total]` counter and elapsed time, making a slow source or model request visible rather than appearing to hang.

## Daily cron job (macOS or Linux)

First run the script manually and confirm it works. Then obtain the repository's absolute path with `pwd` and edit your crontab:

```bash
crontab -e
```

The included wrapper checks whether Ollama is running, starts it if necessary, waits until it is healthy, runs the digest, and then stops Ollama only when the wrapper started it. If Ollama was already running, it is left running.

Test the wrapper manually:

```bash
./run_digest_cron.sh
```

For a daily run at 7:00 AM, add one line, replacing `/absolute/path/to` with the real parent directory:

```cron
0 7 * * * /absolute/path/to/ai-research-digest/run_digest_cron.sh >> /absolute/path/to/ai-research-digest/digest-cron.log 2>&1
```

The wrapper resolves the repository and virtual-environment paths itself, so it does not depend on cron's working directory. It recognizes Ollama in `/usr/local/bin`, `/opt/homebrew/bin`, and the standard macOS application location. For a custom installation, set `OLLAMA_BIN` to its absolute path in the crontab. On macOS, cron may need permission to write to the Desktop under **System Settings → Privacy & Security**.

## Troubleshooting

- **Cannot reach local Ollama:** open the Ollama app or run `ollama serve` in another terminal.
- **Model not found:** run `ollama pull llama3.2:3b`, or set `OLLAMA_MODEL` in `.env` to a name reported by `ollama list`.
- **No feed entries:** verify internet access. Individual feed failures are warnings; the run stops only if all feeds fail.
- **Low evidence or insufficient content:** the source exposed only metadata, an RSS snippet, or a title. The dashboard labels this rather than allowing the model to fill in missing facts.
- **Ollama summary failure:** the report still renders using attributed source excerpts, and the failure is recorded as a warning in the log.
- **Dashboard says it cannot load the renderer:** reconnect to the internet and reload the HTML file so the CDN scripts can load.

The local inference call follows Ollama's official [`POST /api/chat`](https://docs.ollama.com/api/chat) interface with streaming disabled. Ollama's local API does not require authentication.

## Reliable daily scheduling

The installed cron entry checks every 15 minutes from 9 AM through 11:45 PM in
the Mac's local timezone (Asia/Kolkata). `run_daily.py` runs the original wrapper
only until that day's report completes successfully. Its file lock prevents
concurrent scheduled runs, and `.daily_run.json` records the last successful date.
A failed source collection or model startup remains eligible for the next check.
A healthy day with no unseen items produces an explicit no-new-items report.

```cron
*/15 9-23 * * * /absolute/path/to/ai-research-digest/.venv/bin/python /absolute/path/to/ai-research-digest/run_daily.py >> /absolute/path/to/ai-research-digest/digest-cron.log 2>&1
```

Replace the previous 9 AM entry rather than adding both. Cron does not wake a
sleeping Mac: if it is asleep at 9 AM, the next check while awake and online can
catch up later that day. If it stays asleep or off all day, no report can run.
Manual `./run_digest_cron.sh` runs remain available and intentionally bypass the
daily success marker. Reports are still saved to the Desktop.

## AI in Healthcare digest

A second, separate report focuses on AI in healthcare: ambient scribes and clinical
documentation, revenue-cycle management (coding, claims, denials, prior
authorization), agentic automation, health models, and clinical AI research.

```bash
python main.py --profile healthcare
```

It writes `~/Desktop/ai_healthcare_digest_YYYY-MM-DD.html` and keeps its own
seven-day history in `.digest_history_healthcare.json`, so the two reports never
suppress each other's links.

Sources: Google Research, Google AI, OpenAI and Anthropic (health-related titles
only); STAT Health Tech, Fierce Healthcare, Healthcare Dive, HIT Consultant and
HealthTech Magazine (AI, scribe, RCM or automation titles only); a Google News
search for scribe/RCM/prior-auth coverage (shown as headlines only, because
Google News supplies no article text); arXiv clinical-AI preprints; medRxiv
Health Informatics (AI-related only); and trending Hugging Face models tagged
`medical`. Items about scribes, RCM and agents are collected first and shown
in a **Spotlight** section at the top. Edit `HEALTHCARE_FEEDS`,
`HEALTHCARE_FEED_FILTERS` and `HEALTHCARE_FOCUS_PATTERN` in `main.py` to tune it.

The installed crontab alternates the reports by weekday: the healthcare digest
on Monday, Wednesday and Friday, the general digest on Tuesday, Thursday and
Sunday, and nothing on Saturday.

```cron
*/15 9-23 * * 1,3,5 /absolute/path/to/ai-research-digest/.venv/bin/python /absolute/path/to/ai-research-digest/run_daily.py --profile healthcare >> /absolute/path/to/ai-research-digest/digest-cron.log 2>&1
*/15 9-23 * * 0,2,4 /absolute/path/to/ai-research-digest/.venv/bin/python /absolute/path/to/ai-research-digest/run_daily.py --profile general >> /absolute/path/to/ai-research-digest/digest-cron.log 2>&1
```

Without `--profile`, `run_daily.py` builds both reports one after the other,
so they never compete for Ollama. Each has its own success marker
(`.daily_run.json` and `.daily_run_healthcare.json`); if one fails, the other
still completes and the failed one is retried at the next check.
