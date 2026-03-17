from dotenv import load_dotenv
import anthropic
import threading
import queue
import time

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
    char_queue = queue.Queue()
    CHARS_PER_SECOND = 60

    def stream_to_queue():
        with client.messages.stream(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            system="You are a helpful personal research assistant.",
            messages=conversation_history,
        ) as stream:
            for text in stream.text_stream:
                for char in text:
                    char_queue.put(char)
        char_queue.put(None)  # signal that streaming is done

    threading.Thread(target=stream_to_queue, daemon=True).start()

    while True:
        char = char_queue.get()
        if char is None:
            break
        print(char, end="", flush=True)
        assistant_message += char
        time.sleep(1 / CHARS_PER_SECOND)

    print("\n")
    conversation_history.append({"role": "assistant", "content": assistant_message})
