# 🦉 Orinith CodeX

**An AI-powered code assistant that helps developers debug, generate, and understand code using locally hosted Large Language Models.**

Orinith CodeX is a locally powered AI coding assistant built with Python, FastAPI, LangGraph, and Ollama. It provides an interactive chat interface where users can ask programming questions, upload source code files, generate code, debug errors, and understand existing code.

Unlike traditional request-response applications, Orinith CodeX uses **real-time token streaming** to display AI-generated responses as they are produced.

---

## ✨ Features

- **AI Code Debugging** – Analyze source code, identify errors, and suggest corrections.
- **Code Generation** – Generate readable code based on natural-language requirements.
- **Code Explanation** – Understand programming concepts and existing source code.
- **AI Chat Assistant** – Ask general programming-related questions.
- **File Upload Support** – Upload source code files for analysis.
- **Real-Time Response Streaming** – Receive AI responses token by token instead of waiting for the entire response.
- **Conversation History** – Maintain context across messages within a conversation.
- **Intent Classification** – Automatically identify whether a request involves debugging, generation, explanation, or general chat.
- **Local AI Inference** – Run the language model locally through Ollama.

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| FastAPI | Backend API development |
| LangGraph | Workflow and intent-based routing |
| Ollama | Local LLM inference |
| Ornith 1.5 9B | Language model |
| HTML | Frontend structure |
| CSS | Frontend styling |
| JavaScript | Frontend interactions and streaming |
| Server-Sent Events (SSE) | Real-time response delivery |

## 🏗️ Project Architecture

```text
Orinith CodeX
│
├── frontend/
│   ├── home.html
│   ├── style.css
│   └── script.js
│
├── backend/
│   ├── main.py
│   ├── workflow.py
│   ├── intent.py
│   └── file_handler.py
│
├── requirements.txt
├── .gitignore
└── README.md
```

### Request Processing Workflow

```text
             User Input
                  |
                  v
           FastAPI Backend
                  |
                  v
          Intent Classification
                  |
        +---------+---------+
        |         |         |
      DEBUG    GENERATE   EXPLAIN
        |         |         |
        +---------+---------+
                  |
                  v
           Prompt Preparation
                  |
                  v
             Ollama LLM
                  |
                  v
          Token-by-Token Output
                  |
                  v
          FastAPI SSE Streaming
                  |
                  v
           JavaScript Frontend
                  |
                  v
          Real-Time AI Response
```

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/Orinith-CodeX.git

cd Orinith-CodeX
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it:

**Windows:**

```bash
venv\Scripts\activate
```

**Linux / macOS:**

```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Install and configure Ollama

Download Ollama:

https://ollama.com/

Make sure your configured model is available locally:

```bash
ollama list
```

Orinith CodeX is configured to use:

```text
ornith-1.5:9b
```

If this is a custom model, make sure it has been created or imported into your Ollama installation before starting the application.

### 5. Start the backend

From the project root:

```bash
python -m uvicorn backend.main:app --reload
```

Backend URL:

```text
http://127.0.0.1:8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

### 6. Start the frontend

Open another terminal:

```bash
cd frontend

python -m http.server 5500
```

Open the application:

```text
http://127.0.0.1:5500/home.html
```

**Orinith CodeX is now running locally!**

---

## 🔄 Real-Time Streaming

Orinith CodeX uses Ollama's streaming API together with FastAPI's `StreamingResponse` to deliver generated responses progressively.

Instead of waiting for the complete AI response, the frontend receives and displays generated text as it arrives.

### Streaming Workflow

1. The frontend sends a request to the FastAPI backend.
2. The backend prepares the prompt and conversation context.
3. Ollama generates the response in streaming mode.
4. FastAPI forwards the generated chunks using Server-Sent Events.
5. JavaScript reads the incoming stream and updates the chat interface.

### SSE Event Types

| Event | Description |
|---|---|
| `meta` | Provides conversation metadata |
| `token` | Delivers generated text |
| `done` | Indicates successful completion |
| `error` | Reports a streaming error |

---

## 📂 Supported File Formats

Orinith CodeX supports the following source code file extensions:

- Python (`.py`)
- Java (`.java`)
- JavaScript (`.js`)
- C (`.c`)
- C++ (`.cpp`)
- Header (`.h`)
- HTML (`.html`)
- CSS (`.css`)
- SQL (`.sql`)

Maximum upload size: **1 MB**

---

## 🔌 API Overview

### POST `/process`

Main endpoint for processing user messages and uploaded source code.

**Request:** `multipart/form-data`

| Parameter | Type | Description |
|---|---|---|
| `message` | String | User's message or instruction |
| `conversation_id` | String (optional) | Existing conversation identifier |
| `file` | File (optional) | Source code attachment |

**Response:** Server-Sent Events (`text/event-stream`)

### GET `/`

Checks whether the backend is running.

### POST `/upload`

Processes an uploaded source code file.

---

## 🔐 Privacy and Local Execution

Orinith CodeX is designed around local AI inference using Ollama.

The configured language model runs on the user's machine, allowing code analysis and generation without relying on a hosted LLM API.

Conversation history is maintained in backend memory and is cleared when the backend process restarts.

---

## 🚀 Future Improvements

- Retrieval-Augmented Generation (RAG) for project-level code understanding.
- Multi-file project analysis.
- Improved code context management.
- Advanced debugging and error detection.
- Persistent conversation storage.
- More efficient local model inference.
- Code execution and validation.
- Enhanced agent-based workflows.

---

## 👨‍💻 Author

**Sudhan**

B.Tech – Artificial Intelligence and Data Science

---

⭐ If you find this project interesting, consider giving the repository a star!

**Orinith CodeX – Your Local AI Coding Companion.**