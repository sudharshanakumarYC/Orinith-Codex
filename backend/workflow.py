
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from backend.intent import classify_intent
import requests
import json


MODEL_NAME = "ornith-1.5:9b"
OLLAMA_URL = "http://localhost:11434/api/chat"

# Keep only the latest 3 conversation turns (6 messages).
MAX_HISTORY_MESSAGES = 6


class AgentState(TypedDict):
    message: str
    intent: str
    response: str
    code: str
    language: str
    history: list


def call_ollama(prompt, history, system_prompt):

    # Keep recent conversation context instead of sending everything.
    recent_history = [
        msg for msg in history
        if msg.get("role") in ("user", "assistant")
    ][-MAX_HISTORY_MESSAGES:]

    messages = [
        {
            "role": "system",
            "content": system_prompt
        },
        *recent_history,
        {
            "role": "user",
            "content": prompt
        }
    ]

    data = {
        "model": MODEL_NAME,
        "messages": messages,
        "stream": False,
        "keep_alive": "10m",
        "options": {
            "num_predict": 768
        }
    }

    try:
        response = requests.post(
            OLLAMA_URL,
            json=data,
            timeout=(10, 600)
        )

        response.raise_for_status()

        result = response.json()
        return result["message"]["content"]

    except requests.exceptions.Timeout:
        raise RuntimeError(
            "Ollama took too long to respond. "
            "Try a shorter request or reduce the code size."
        )

    except requests.exceptions.ConnectionError:
        raise RuntimeError(
            "Cannot connect to Ollama. "
            "Make sure Ollama is running."
        )


def classify_node(state):
    intent = classify_intent(state["message"])

    return {
        "intent": intent
    }


def debug_node(state: AgentState):

    system_prompt = """
    You are an expert programming debugger.

    Analyze code carefully.
    Identify errors, explain why they occur,
    and provide corrected code when appropriate.

    Keep explanations clear and technically accurate.
    """

    prompt = f"""
    Programming Language:
    {state['language']}

    User Request:
    {state['message']}

    Source Code:
    {state['code']}
    """

    answer = call_ollama(
        prompt, state["history"], system_prompt
    )

    return {"response": answer}


def generate_node(state: AgentState):

    system_prompt = """
    You are an expert software developer.

    Generate clean, readable and working code.
    Follow the user's requirements carefully.
    Explain important parts briefly.
    """

    prompt = f"""
    Programming Language:
    {state['language']}

    User Request:
    {state['message']}

    Existing Source Code:
    {state['code']}
    """

    answer = call_ollama(
        prompt, state["history"], system_prompt
    )

    return {"response": answer}


def explain_node(state: AgentState):

    system_prompt = """
    You are a friendly programming tutor.

    Explain programming concepts in simple language.
    Use examples where useful.
    Explain code step by step when requested.
    """

    prompt = f"""
    Programming Language:
    {state['language']}

    User Request:
    {state['message']}

    Source Code:
    {state['code']}
    """

    answer = call_ollama(
        prompt, state["history"], system_prompt
    )

    return {"response": answer}


def chat_node(state: AgentState):

    system_prompt = """
    You are a helpful AI coding assistant.

    Respond naturally to the user's message.
    Keep responses relevant and conversational.
    """

    prompt = f"""
    Programming Language:
    {state['language']}

    User Request:
    {state['message']}

    Source Code:
    {state['code']}
    """

    answer = call_ollama(
        prompt, state["history"], system_prompt
    )

    return {"response": answer}


def route_intent(state: AgentState):

    intent = state["intent"]

    if intent == "DEBUG":
        return "debug"

    elif intent == "GENERATE":
        return "generate"

    elif intent == "EXPLAIN":
        return "explain"

    return "chat"


graph = StateGraph(AgentState)

graph.add_node("classify", classify_node)
graph.add_node("debug", debug_node)
graph.add_node("generate", generate_node)
graph.add_node("explain", explain_node)
graph.add_node("chat", chat_node)

graph.add_edge(START, "classify")

graph.add_conditional_edges(
    "classify",
    route_intent,
    {
        "debug": "debug",
        "generate": "generate",
        "explain": "explain",
        "chat": "chat"
    }
)

graph.add_edge("debug", END)
graph.add_edge("generate", END)
graph.add_edge("explain", END)
graph.add_edge("chat", END)

workflow = graph.compile()


def prepare_stream(message, code, language, history):
    """
    Classify the request and prepare messages for Ollama streaming.
    """

    intent = classify_intent(message)

    prompts = {
        "DEBUG": """
        You are an expert programming debugger.

        Analyze code carefully.
        Identify errors, explain why they occur,
        and provide corrected code when appropriate.
        Keep explanations clear and technically accurate.
        """,

        "GENERATE": """
        You are an expert software developer.

        Generate clean, readable and working code.
        Follow the user's requirements carefully.
        Explain important parts briefly.
        """,

        "EXPLAIN": """
        You are a friendly programming tutor.

        Explain programming concepts in simple language.
        Use examples where useful.
        Explain code step by step when requested.
        """,

        "CHAT": """
        You are a helpful AI coding assistant.

        Respond naturally to the user's message.
        Keep responses relevant and conversational.
        """
    }

    prompt = f"""
    Programming Language:
    {language}

    User Request:
    {message}

    Source Code:
    {code}
    """

    # Keep recent conversation context.
    recent_history = [
        item for item in history
        if item.get("role") in ("user", "assistant")
    ][-6:]

    messages = [
        {
            "role": "system",
            "content": prompts.get(intent, prompts["CHAT"])
        },
        *recent_history,
        {
            "role": "user",
            "content": prompt
        }
    ]

    return intent, messages


def stream_ollama(messages):
    """
    Stream tokens from Ollama one chunk at a time.
    """

    data = {
        "model": MODEL_NAME,
        "messages": messages,
        "stream": True,
        "keep_alive": "10m",
        "options": {
            "num_predict": 768
        }
    }

    with requests.post(
        OLLAMA_URL,
        json=data,
        stream=True,
        timeout=(10, 600)
    ) as response:

        response.raise_for_status()

        for line in response.iter_lines(decode_unicode=True):

            if not line:
                continue

            chunk = json.loads(line)

            token = chunk.get("message", {}).get("content", "")

            if token:
                yield token
