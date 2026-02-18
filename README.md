# 🐦 Twitter Digest Agent

A LangChain-powered agent that fetches your Twitter timeline, filters it by your preferences, and generates a clean daily digest — all from a one-click React UI.

---

## Quick Start (Windows)

1. **Edit the config** → open `config/config.yaml` and fill in your details
2. **Double-click `start.bat`** — it installs everything and opens your browser
3. Click **"Generate Today's Digest"** and wait ~30–90 seconds

---

## Setup Details

### Prerequisites
- Python 3.10+  →  https://python.org
- Node.js 18+   →  https://nodejs.org

### Configuration — `config/config.yaml`

**Step 1: Twitter Access**

The recommended method is `twikit` — it's free, uses your own account credentials, and needs no API keys.

```yaml
twitter_method: "twikit"
twitter_credentials:
  username: "your_twitter_handle"   # without @
  email: "you@example.com"
  password: "your_password"
```

> On first run, twikit logs in and saves a `config/twitter_cookies.json` file.
> Subsequent runs reuse the cookies automatically.

**Alternatively**, if you have a paid Twitter API account:
```yaml
twitter_method: "tweepy"
twitter_api_keys:
  bearer_token: "..."
  api_key: "..."
  api_secret: "..."
  access_token: "..."
  access_token_secret: "..."
```

**Step 2: Choose your LLM**

```yaml
llm_provider: "openai"        # or "gemini" or "anthropic"
llm_model: "gpt-4o-mini"     # cheap and fast; use gpt-4o for better quality

llm_api_keys:
  openai: "sk-..."
  gemini: "AI..."             # only fill the one you use
  anthropic: "sk-ant-..."
```

**Step 3: Set your preferences**

```yaml
preferences:
  topics_of_interest:
    - "AI and machine learning"
    - "software engineering"
  topics_to_ignore:
    - "sports"
    - "celebrity gossip"
  min_engagement: 10           # skip tweets with <10 likes+retweets
  ignore_retweets: false
```

**Step 4: Customise the agent prompt**

The `agent_prompt` field in `config.yaml` is a full prompt template — edit it freely to change how the digest is formatted or what the agent focuses on.

---

## Project Structure

```
twitter-agent/
├── config/
│   └── config.yaml          ← All your settings go here
├── backend/
│   ├── main.py              ← FastAPI server
│   ├── agent.py             ← LangChain agent
│   ├── twitter_tool.py      ← Tweet fetching (twikit / tweepy)
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx          ← React UI
│   │   └── main.jsx
│   ├── index.html
│   ├── vite.config.js
│   └── package.json
└── start.bat                ← Double-click to run everything
```

---

## Twitter Access — What's the Best Option?

| Method | Cost | Setup | Reliability |
|--------|------|-------|-------------|
| **twikit** (recommended) | Free | Just username/email/password | Good; uses your account cookies |
| **tweepy** (official API) | $100/month+ | Developer account + API keys | High; official |

**twikit** works by simulating a browser session using your credentials, similar to how third-party Twitter clients worked. It saves cookies after the first login so you're not re-authenticating constantly.

If twikit breaks (Twitter sometimes changes its internals), check https://github.com/d60/twikit for updates.

---

## Troubleshooting

**Backend won't start?**
- Make sure port 8000 is free
- Check that your `config.yaml` has valid YAML syntax (use a YAML validator)

**twikit login fails?**
- Twitter may prompt for a CAPTCHA on first login — try logging in via browser first, then retry
- Delete `config/twitter_cookies.json` and try again

**Agent errors out?**
- Check your LLM API key is correct and has credits
- Look at the backend terminal window for the full error trace

---

## Extending the Project

- **Schedule it**: Use Windows Task Scheduler to run the agent every morning at 8am
- **Email the digest**: Add a `smtplib` step after `run_digest()` in `agent.py`
- **Save history**: Persist digests to a local SQLite DB
- **Multiple accounts**: Duplicate the config file and pass a `?config=work` query param
