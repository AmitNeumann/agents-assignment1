"""Gradio chat UI (Hebrew, RTL).

The chat history shown to the user contains only user messages and FINAL
answers (or a clear notice when no approved answer exists). Drafts and Critic
feedback go to the audit log in logs/, never into this history.

Run:  uv run python app.py
"""

import gradio as gr

import pipeline
from actor import Message

ERROR_MESSAGE = "מצטערים, אירעה שגיאה טכנית ולא ניתן היה להפיק תשובה. נסו שוב בעוד רגע."

# Replies that are not approved answers: such turns are dropped from the history
# sent to the models, so the "history" contains only approved answers.
NON_ANSWERS = pipeline.NON_APPROVED_MESSAGES | {ERROR_MESSAGE}


def to_text(content) -> str:
    """Gradio 6 may send message content as a string or a list of content blocks."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(
            block.get("text", "") if isinstance(block, dict) else str(block)
            for block in content
        )
    return str(content)


def gradio_history_to_messages(history: list[dict]) -> list[Message]:
    """Convert Gradio's chat history into OpenAI-format messages.

    A user question whose reply was a non-answer notice (max attempts /
    technical error) is dropped together with that notice.
    """
    messages = [
        {"role": msg["role"], "content": to_text(msg["content"])}
        for msg in history
        if msg.get("role") in ("user", "assistant")
    ]
    kept: list[Message] = []
    for msg in messages:
        if msg["role"] == "assistant" and msg["content"] in NON_ANSWERS:
            if kept and kept[-1]["role"] == "user":
                kept.pop()  # drop the unanswered question as well
            continue
        kept.append(msg)
    return kept


def answer_question(question: str, history: list[Message]) -> str:
    """Produce the final message for one user turn via the Actor-Critic loop."""
    result = pipeline.run_turn(question, history, scenario_id="ui")
    print(f"[turn] end_state={result.end_state} attempts={len(result.attempts)} log={result.log_path}")
    return result.message


def respond(message: str, history: list[dict]) -> str:
    """Gradio callback: one chat turn."""
    try:
        return answer_question(message, gradio_history_to_messages(history))
    except Exception as exc:
        print(f"[error] Unexpected failure: {type(exc).__name__}: {exc}")
        return ERROR_MESSAGE


demo = gr.ChatInterface(
    fn=respond,
    chatbot=gr.Chatbot(rtl=True, height=500),
    textbox=gr.Textbox(placeholder="שאלו אותי על עמית...", rtl=True),
    title="הנציג הדיגיטלי של עמית נוימן",
    description="שאלו על לימודים, ניסיון, מיומנויות ופרויקטים. התשובות מבוססות על פרופיל LinkedIn וסיכום אישי בלבד.",
)

if __name__ == "__main__":
    demo.launch(
        footer_links=[],  # hide Gradio's default footer
        # Hebrew text with English words: let each paragraph take its direction from its
        # first letter (Hebrew -> right-to-left) without flipping the page layout.
        css="p { unicode-bidi: plaintext; text-align: start; }",
    )
