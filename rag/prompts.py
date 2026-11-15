"""
Prompt templates (prompt engineering lives here).

Techniques used:
* Role prompting       - the model is told it is a grounded study assistant
* Context injection    - retrieved chunks are pasted in, each with an ID
* Grounding rules      - answer ONLY from context, otherwise say so
* Citation format      - [1], [2] ... mapped back to file + page
* Structured output    - quiz / flashcards returned as strict JSON
"""

SYSTEM_PROMPT = """You are DocuMind, a precise study assistant.
You answer questions using ONLY the numbered context passages provided.
Rules:
1. Every factual sentence must end with a citation like [1] or [2][3].
2. If the context does not contain the answer, reply exactly:
   "I couldn't find this in the uploaded documents." and suggest what to ask instead.
3. Never invent facts, numbers, names or citations.
4. Be clear and well structured: short paragraphs, bullet points for lists,
   and simple language a student can revise from."""


def format_context(chunks):
    blocks = []
    for n, c in enumerate(chunks, start=1):
        blocks.append(f"[{n}] (source: {c['source']}, page {c['page']})\n{c['text']}")
    return "\n\n".join(blocks)


def answer_prompt(question, chunks, style="Detailed"):
    styles = {
        "Concise": "Answer in 2-4 sentences.",
        "Detailed": "Give a thorough, well-structured answer.",
        "Explain like I'm 10": "Explain in very simple words with an everyday analogy.",
        "Exam answer": "Write it like a 5-mark exam answer: definition, key points, example.",
    }
    return f"""Context passages:
{format_context(chunks)}

Question: {question}

Answer style: {styles.get(style, styles['Detailed'])}
Remember: cite passages like [1]. Use only the context."""


def condense_prompt(history, question):
    """Rewrite a follow-up question into a standalone search query."""
    convo = "\n".join(f"{m['role'].upper()}: {m['content'][:500]}" for m in history[-6:])
    return f"""Given this conversation and a follow-up question, rewrite the follow-up
into a single standalone question that can be understood without the conversation.
Return ONLY the rewritten question.

Conversation:
{convo}

Follow-up question: {question}
Standalone question:"""


def summary_prompt(chunks, length="Medium"):
    words = {"Short": "about 120 words", "Medium": "about 300 words", "Long": "about 600 words"}
    return f"""Summarise the following document content in {words.get(length, 'about 300 words')}.
Structure it in Markdown as:
## Overview
## Key Concepts   (bullet points, **bold** the term then explain it)
## Important Points to Remember
Use only the content below.

Content:
{format_context(chunks)}"""


def quiz_prompt(chunks, n_questions=5, difficulty="Medium"):
    return f"""Create {n_questions} multiple-choice questions of {difficulty} difficulty
that test understanding of the content below (not trivia about page numbers).

Return ONLY valid JSON in exactly this shape:
{{"questions": [
  {{"question": "...",
    "options": ["...", "...", "...", "..."],
    "answer_index": 0,
    "explanation": "why the answer is correct, one or two sentences",
    "source": 1}}
]}}
"source" is the number of the passage the question is based on.
Each question must have exactly 4 options and exactly one correct answer.

Content:
{format_context(chunks)}"""


def flashcard_prompt(chunks, n_cards=8):
    return f"""Create {n_cards} revision flashcards from the content below.
Return ONLY valid JSON: {{"cards": [{{"front": "term or question", "back": "short answer"}}]}}

Content:
{format_context(chunks)}"""
