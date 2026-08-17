from dotenv import load_dotenv
import os
import anthropic
from tavily import TavilyClient
from twilio.rest import Client as TwilioClient
from twilio.twiml.messaging_response import MessagingResponse
from flask import Flask, request

load_dotenv(".secrets")

client = anthropic.Anthropic()
tavily = TavilyClient()
twilio = TwilioClient(os.environ["TWILIO_ACCOUNT_SID"], os.environ["TWILIO_AUTH_TOKEN"])
TWILIO_NUMBER = os.environ["TWILIO_PHONE_NUMBER"]

NOTES_FILE = "notes.txt"
SYSTEM_PROMPT = "You are a helpful personal research assistant. Use web_search for current events or time-sensitive questions. Use save_note when the user wants to remember something. Use read_notes when they ask about previously saved notes or want to recall something. Keep replies concise since they're delivered via SMS."

# Max characters per SMS chunk. Set to None for no limit (single message).
MAX_SMS_LENGTH = 1_000

# Conversation history per sender phone number
conversations = {}

TOOLS = [
    {
        "name": "web_search",
        "description": "Search the web for current information on a topic. Use this when the user asks about recent events, news, or anything that may have changed since your training.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "The search query"}
            },
            "required": ["query"],
        },
    },
    {
        "name": "save_note",
        "description": "Save a note to persistent storage. Use this when the user asks to save, remember, or note something for later.",
        "input_schema": {
            "type": "object",
            "properties": {
                "note": {"type": "string", "description": "The note to save"}
            },
            "required": ["note"],
        },
    },
    {
        "name": "read_notes",
        "description": "Read all saved notes. Use this when the user asks what was saved, wants to recall notes, or asks about something they may have noted before.",
        "input_schema": {
            "type": "object",
            "properties": {},
        },
    },
]


def split_message(text, max_length):
    """Split text into chunks of max_length, breaking on word boundaries."""
    if max_length is None or len(text) <= max_length:
        return [text]
    chunks = []
    while text:
        if len(text) <= max_length:
            chunks.append(text)
            break
        # Find the last space within max_length
        split_at = text.rfind(" ", 0, max_length)
        if split_at == -1:
            split_at = max_length  # no space found, hard cut
        chunks.append(text[:split_at].strip())
        text = text[split_at:].strip()
    return chunks


def run_tool(name, inputs):
    if name == "web_search":
        print(f"[tool] web_search: {inputs['query']}")
        results = tavily.search(query=inputs["query"], max_results=5)
        formatted = ""
        for r in results["results"]:
            formatted += f"Title: {r['title']}\nURL: {r['url']}\nSummary: {r['content']}\n\n"
        return formatted

    if name == "save_note":
        note = inputs["note"]
        with open(NOTES_FILE, "a") as f:
            f.write(f"- {note}\n")
        print(f"[tool] save_note: {note}")
        return "Note saved successfully."

    if name == "read_notes":
        print("[tool] read_notes")
        try:
            with open(NOTES_FILE, "r") as f:
                contents = f.read().strip()
            return contents if contents else "No notes saved yet."
        except FileNotFoundError:
            return "No notes saved yet."


def get_reply(messages):
    """Run the agent loop and return the final text reply."""
    while True:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=messages,
            tools=TOOLS,
        )

        if response.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": response.content})
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result = run_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                    })
            messages.append({"role": "user", "content": tool_results})
        else:
            reply = response.content[0].text
            messages.append({"role": "assistant", "content": reply})
            return reply


# --- Flask webhook ---
app = Flask(__name__)

@app.route("/sms", methods=["POST"])
def sms_webhook():
    sender = request.form.get("From")
    message = request.form.get("Body", "").strip()
    print(f"[sms] from {sender}: {message}")

    if sender not in conversations:
        conversations[sender] = []
    conversations[sender].append({"role": "user", "content": message})

    reply = get_reply(conversations[sender])
    print(f"[sms] reply: {reply}")

    chunks = split_message(reply, MAX_SMS_LENGTH)
    for chunk in chunks:
        twilio.messages.create(to=sender, from_=TWILIO_NUMBER, body=chunk)

    return ("", 204)  # empty response — we already sent the messages via API


if __name__ == "__main__":
    print("SMS agent running on http://localhost:5001")
    print("Expose it with: ngrok http 5001")
    app.run(port=5001, debug=True)
