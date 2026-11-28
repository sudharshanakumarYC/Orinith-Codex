
import json
import uuid

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    Form,
    HTTPException
)

from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware

from backend.file_handler import detect_language, is_binary_file
from backend.workflow import prepare_stream, stream_ollama


chat_histories = {}

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "Orinith CodeX is running!"}


@app.get("/chat")
def chat(message: str):
    return {
        "message": "Use the /process endpoint for streaming."
    }


@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):

    language = detect_language(file.filename)

    if language == "Unsupported":
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type"
        )

    content = await file.read()
    code = content.decode("utf-8")

    return {
        "filename": file.filename,
        "language": language,
        "code": code
    }


@app.post("/process")
def process_request(
    message: str = Form(...),
    conversation_id: str | None = Form(default=None),
    file: UploadFile = File(None)
):

    if not conversation_id:
        conversation_id = str(uuid.uuid4())

    history = chat_histories.setdefault(conversation_id, [])

    code = ""
    language = "Not provided"

    # Process uploaded file.
    if file is not None:

        language = detect_language(file.filename)

        if language == "Unsupported":
            raise HTTPException(
                status_code=400,
                detail="Unsupported file format"
            )

        MAX_FILE_SIZE = 1 * 1024 * 1024

        if file.size is not None and file.size > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="File size exceeds the maximum limit of 1MB."
            )

        content = file.file.read()

        if not content:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is empty."
            )

        if is_binary_file(content):
            raise HTTPException(
                status_code=400,
                detail="Binary files are not supported."
            )

        try:
            code = content.decode("utf-8")
        except UnicodeDecodeError:
            raise HTTPException(
                status_code=400,
                detail="File must contain valid UTF-8 text."
            )

    # Prepare streaming request.
    intent, messages = prepare_stream(
        message,
        code,
        language,
        history.copy()
    )

    def generate():

        full_response = ""

        # Send metadata before generating tokens.
        yield (
            "data: "
            + json.dumps({
                "type": "meta",
                "conversation_id": conversation_id,
                "intent": intent,
                "language": language
            })
            + "\n\n"
        )

        try:

            # Stream each token from Ollama.
            for token in stream_ollama(messages):

                full_response += token

                yield (
                    "data: "
                    + json.dumps({
                        "type": "token",
                        "content": token
                    }, ensure_ascii=False)
                    + "\n\n"
                )

            # Update conversation history only after success.
            history.append({
                "role": "user",
                "content": message + (
                    "\n\nSource Code:\n" + code if code else ""
                )
            })

            history.append({
                "role": "assistant",
                "content": full_response
            })

            yield (
                "data: "
                + json.dumps({
                    "type": "done"
                })
                + "\n\n"
            )

        except Exception as error:

            print("Streaming error:", error)

            yield (
                "data: "
                + json.dumps({
                    "type": "error",
                    "message": str(error)
                })
                + "\n\n"
            )

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )
