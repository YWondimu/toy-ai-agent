# Personal Research Assistant

An AI agent built on the [Claude API](https://docs.anthropic.com/en/api/getting-started)
that can **search the web** and **save/recall notes**. It runs in two ways that share the
same agent logic:

- **`chatbot.py`** — a terminal chatbot with streaming replies.
- **`sms.py`** — a Flask webhook so you can text the agent from your phone via Twilio.

This is a learning project, built up in stages: CLI chatbot → streaming → web search tool
→ persistent notes → SMS interface.

> **How this was built:** This is a "vibe coded" project — I ask an AI to write the code,
> then read through it myself to understand and learn from it. The goal is learning AI
> agent development by reading and reasoning about working code, not writing every line
> from scratch.

## How it works

Both entry points run the same **agentic loop**: send the conversation to Claude, and if
Claude asks to use a tool, run it and feed the result back — repeating until Claude returns
a final answer.

The agent has three tools:

| Tool | What it does |
|------|--------------|
| `web_search` | Live web results via [Tavily](https://tavily.com) |
| `save_note`  | Appends a note to `notes.txt` |
| `read_notes` | Reads saved notes back |

Notes are stored in a plain-text file (`notes.txt`) — the agent's simple persistent memory.

## Setup

Requires Python 3.9+.

```bash
# 1. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate

# 2. Install dependencies
pip install anthropic tavily-python twilio flask python-dotenv

# 3. Add your credentials (see below)
cp .secrets.example .secrets   # then fill in your keys

# 4. (Optional) seed the notes file
cp notes.example.txt notes.txt
```

### Credentials

Create a `.secrets` file (it's gitignored — never commit it) with:

```
ANTHROPIC_API_KEY=your_key_here
TAVILY_API_KEY=your_key_here
TWILIO_ACCOUNT_SID=your_sid_here      # only needed for sms.py
TWILIO_AUTH_TOKEN=your_token_here     # only needed for sms.py
TWILIO_PHONE_NUMBER=+1234567890       # only needed for sms.py
```

## Usage

### Terminal chatbot

```bash
python chatbot.py
```

Chat away; type `quit` or `exit` to leave.

### SMS agent

```bash
python sms.py            # starts the webhook on http://localhost:5001
ngrok http 5001         # in a second terminal, to expose it publicly
```

Then point your Twilio phone number's messaging webhook at your ngrok URL + `/sms`
(e.g. `https://abc123.ngrok.io/sms`) and text the number.

> **Note:** the server uses **port 5001** because macOS AirPlay Receiver occupies port 5000.

## Files

| File | Purpose |
|------|---------|
| `chatbot.py` | Terminal chatbot entry point |
| `sms.py` | Twilio + Flask SMS webhook entry point |
| `notes.txt` | The agent's saved notes (gitignored — local only) |
| `notes.example.txt` | Sample notes showing the format |
| `.secrets` | API keys (gitignored — never commit) |
