from dotenv import load_dotenv
import anthropic
from tavily import TavilyClient
import threading
import queue
import time

load_dotenv(".secrets")

client = anthropic.Anthropic()
tavily = TavilyClient()  # picks up TAVILY_API_KEY from environment

conversation_history = []

# --- Tool definition ---
# This is how we tell Claude what tools are available.
# Claude doesn't run tools — it asks us to run them, and we send back the result.
TOOLS = [
    {
        "name": "web_search",
        "description": "Search the web for current information on a topic. Use this when the user asks about recent events, news, or anything that may have changed since your training.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query",
                }
            },
            "required": ["query"],
        },
    }
]


def run_tool(name, inputs):
    if name == "web_search":
        print(f"\n[searching: {inputs['query']}...]")
        results = tavily.search(query=inputs["query"], max_results=5)
        # Format results into plain text for the model to read
        formatted = ""
        for r in results["results"]:
            formatted += f"Title: {r['title']}\nURL: {r['url']}\nSummary: {r['content']}\n\n"
        return formatted


def stream_response(messages):
    """Stream a response, handling tool use automatically."""
    while True:
        # Check if the model wants to use a tool or just respond
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            system="You are a helpful personal research assistant. Use the web_search tool whenever the user asks about current events, recent news, or anything time-sensitive.",
            messages=messages,
            tools=TOOLS,
        )

        if response.stop_reason == "tool_use":
            # Model wants to use a tool
            # Add its response to history (it may contain text + tool call)
            messages.append({"role": "assistant", "content": response.content})

            # Find and run each tool it requested
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result = run_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                    })

            # Send the tool results back to the model
            messages.append({"role": "user", "content": tool_results})
            # Loop again — model will now produce a final answer

        else:
            # Model is done — stream the final response
            print("\nAssistant: ", end="", flush=True)
            assistant_message = ""
            char_queue = queue.Queue()
            CHARS_PER_SECOND = 60

            def stream_to_queue():
                with client.messages.stream(
                    model="claude-sonnet-4-6",
                    max_tokens=1024,
                    system="You are a helpful personal research assistant. Use the web_search tool whenever the user asks about current events, recent news, or anything time-sensitive.",
                    messages=messages,
                    tools=TOOLS,
                ) as stream:
                    for text in stream.text_stream:
                        for char in text:
                            char_queue.put(char)
                char_queue.put(None)

            threading.Thread(target=stream_to_queue, daemon=True).start()

            while True:
                char = char_queue.get()
                if char is None:
                    break
                print(char, end="", flush=True)
                assistant_message += char
                time.sleep(1 / CHARS_PER_SECOND)

            print("\n")
            messages.append({"role": "assistant", "content": assistant_message})
            return assistant_message


# --- Main loop ---
print("Research Assistant ready. Type 'quit' to exit.\n")

while True:
    user_input = input("You: ").strip()
    if user_input.lower() in ("quit", "exit"):
        break
    if not user_input:
        continue

    conversation_history.append({"role": "user", "content": user_input})
    stream_response(conversation_history)
