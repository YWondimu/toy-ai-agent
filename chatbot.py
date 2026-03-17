from dotenv import load_dotenv
import anthropic

load_dotenv(".secrets")

client = anthropic.Anthropic()  # picks up ANTHROPIC_API_KEY from environment

conversation_history = []

print("Research Assistant ready. Type 'quit' to exit.\n")

while True:
    user_input = input("You: ").strip()
    if user_input.lower() in ("quit", "exit"):
        break
    if not user_input:
        continue

    conversation_history.append({"role": "user", "content": user_input})

    print("\nAssistant: ", end="", flush=True)
    assistant_message = ""

    with client.messages.stream(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        system="You are a helpful personal research assistant.",
        messages=conversation_history,
    ) as stream:
        for text in stream.text_stream:
            print(text, end="", flush=True)
            assistant_message += text

    print("\n")
    conversation_history.append({"role": "assistant", "content": assistant_message})
