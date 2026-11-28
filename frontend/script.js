
/* ==========================================
   ORINITH CODEX - COMPLETE FRONTEND
========================================== */

const API_URL = "http://127.0.0.1:8000/process";

// DOM
const app = document.querySelector(".app");
const sidebarToggle = document.getElementById("sidebarToggle");
const newChatBtn = document.getElementById("newChatBtn");
const clearChatBtn = document.getElementById("clearChatBtn");

const messageInput = document.getElementById("messageInput");
const sendBtn = document.getElementById("sendBtn");
const uploadBtn = document.getElementById("uploadBtn");
const fileInput = document.getElementById("fileInput");
const selectedFile = document.getElementById("selectedFile");

const chatMessages = document.getElementById("chatMessages");
const chatHistory = document.getElementById("chatHistory");
const welcomeScreen = document.getElementById("welcomeScreen");

// STATE
let chats = [];
let currentChat = createChat();
let attachedFile = null;
let isLoading = false;
let streamStarted = false;

function createChat() {
    return {
        id: null,
        title: "New Chat",
        messages: []
    };
}

/* ==========================================
   SIDEBAR
========================================== */

sidebarToggle.addEventListener("click", () => {
    app.classList.toggle("sidebar-collapsed");

    const collapsed = app.classList.contains("sidebar-collapsed");

    sidebarToggle.setAttribute("aria-expanded", String(!collapsed));
});

/* ==========================================
   NEW CHAT
========================================== */

function startNewChat() {
    if (isLoading) return;

    currentChat = createChat();
    attachedFile = null;

    messageInput.value = "";
    messageInput.style.height = "auto";

    fileInput.value = "";
    selectedFile.replaceChildren();

    renderMessages();
    renderChatHistory();

    messageInput.focus();
}

newChatBtn.addEventListener("click", startNewChat);
clearChatBtn.addEventListener("click", startNewChat);

/* ==========================================
   FILE ATTACHMENTS
========================================== */

uploadBtn.addEventListener("click", () => {
    if (!isLoading) {
        fileInput.click();
    }
});

fileInput.addEventListener("change", () => {
    const file = fileInput.files[0];

    if (!file) return;

    const allowedExtensions = [
        ".py", ".java", ".js", ".c", ".cpp",
        ".h", ".html", ".css", ".sql"
    ];

    const extension = "." + file.name.split(".").pop().toLowerCase();

    if (!allowedExtensions.includes(extension)) {
        alert("Unsupported file type. Please attach a supported code file.");
        fileInput.value = "";
        return;
    }

    attachedFile = file;
    showSelectedFile(file);
});

function showSelectedFile(file) {
    selectedFile.replaceChildren();

    const chip = document.createElement("div");
    chip.className = "file-chip";

    const icon = document.createElement("i");
    icon.className = "fa-solid fa-file-code";

    const name = document.createElement("span");
    name.className = "file-chip-name";
    name.textContent = file.name;

    const remove = document.createElement("button");
    remove.className = "remove-file";
    remove.type = "button";
    remove.title = "Remove attachment";
    remove.setAttribute("aria-label", "Remove attachment");
    remove.textContent = "×";

    remove.addEventListener("click", () => {
        attachedFile = null;
        fileInput.value = "";
        selectedFile.replaceChildren();
    });

    chip.append(icon, name, remove);
    selectedFile.appendChild(chip);
}

/* ==========================================
   TEXTAREA
========================================== */

messageInput.addEventListener("input", () => {
    messageInput.style.height = "auto";
    messageInput.style.height =
        Math.min(messageInput.scrollHeight, 160) + "px";
});

messageInput.addEventListener("keydown", (event) => {
    if (
        event.key === "Enter" &&
        !event.shiftKey &&
        !event.isComposing
    ) {
        event.preventDefault();
        sendMessage();
    }
});

sendBtn.addEventListener("click", sendMessage);

/* ==========================================
   SEND MESSAGE TO FASTAPI
========================================== */

async function sendMessage() {

    if (isLoading) return;

    const message = messageInput.value.trim();
    const fileToSend = attachedFile;

    if (!message && !fileToSend) return;

    const chatBeingSent = currentChat;

    if (chatBeingSent.messages.length === 0) {
        chatBeingSent.title = message
            ? message.slice(0, 38)
            : fileToSend.name;

        if (message.length > 38) {
            chatBeingSent.title += "...";
        }
    }

    chatBeingSent.messages.push({
        role: "user",
        content: message,
        file: fileToSend ? fileToSend.name : null
    });

    if (!chats.includes(chatBeingSent)) {
        chats.unshift(chatBeingSent);
    }

    messageInput.value = "";
    messageInput.style.height = "auto";

    attachedFile = null;
    fileInput.value = "";
    selectedFile.replaceChildren();

    isLoading = true;
    streamStarted = false;

    updateComposerState();
    renderMessages();
    renderChatHistory();

    let assistantMessage = null;
    let assistantContent = null;

    try {

        const formData = new FormData();

        formData.append("message", message);

        if (chatBeingSent.id) {
            formData.append(
                "conversation_id",
                chatBeingSent.id
            );
        }

        if (fileToSend) {
            formData.append("file", fileToSend);
        }

        const response = await fetch(API_URL, {
            method: "POST",
            body: formData
        });

        if (!response.ok) {

            let detail = `HTTP ${response.status}`;

            try {
                const errorData = await response.json();
                detail = errorData.detail || detail;
            } catch (_) {}

            throw new Error(detail);
        }

        if (!response.body) {
            throw new Error("Streaming is not supported by this response.");
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();

        let buffer = "";

        function handleEvent(eventText) {

            const lines = eventText.split("\n");

            for (const line of lines) {

                if (!line.startsWith("data: ")) continue;

                const data = JSON.parse(line.slice(6));

                // Initial metadata.
                if (data.type === "meta") {

                    chatBeingSent.id = data.conversation_id;

                    assistantMessage = {
                        role: "assistant",
                        content: "",
                        intent: data.intent,
                        language: data.language
                    };

                    chatBeingSent.messages.push(assistantMessage);

                    streamStarted = true;

                    renderMessages();

                    assistantContent = chatMessages.querySelector(
                        ".message-list .message-wrapper.assistant:last-child .message-content"
                    );
                }

                // Receive generated tokens.
                else if (data.type === "token") {

                    if (!assistantMessage || !assistantContent) {
                        throw new Error("Received a token before stream initialization.");
                    }

                    assistantMessage.content += data.content;

                    // Display text immediately.
                    assistantContent.textContent += data.content;

                    chatMessages.scrollTop =
                        chatMessages.scrollHeight;
                }

                // Generation completed.
                else if (data.type === "done") {
                    return;
                }

                // Backend streaming error.
                else if (data.type === "error") {
                    throw new Error(data.message);
                }
            }
        }

        while (true) {

            const { value, done } = await reader.read();

            if (done) break;

            buffer += decoder.decode(value, {
                stream: true
            });

            const events = buffer.split("\n\n");

            buffer = events.pop() || "";

            for (const eventText of events) {
                if (eventText.trim()) {
                    handleEvent(eventText);
                }
            }
        }

        // Process any remaining buffered event.
        buffer += decoder.decode();

        if (buffer.trim()) {
            handleEvent(buffer);
        }

        if (!assistantMessage) {
            throw new Error("The server did not initialize the response stream.");
        }

        // Render final response with code formatting.
        renderMessages();

    } catch (error) {

        console.error("Orinith Streaming Error:", error);

        if (assistantMessage) {
            assistantMessage.isError = true;
        }

        chatBeingSent.messages.push({
            role: "assistant",
            content: "Error: " + error.message,
            isError: true
        });

    } finally {

        isLoading = false;
        streamStarted = false;

        updateComposerState();

        renderMessages();
        renderChatHistory();

        messageInput.focus();
    }
}

/* ==========================================
   COMPOSER LOADING STATE
========================================== */

function updateComposerState() {
    sendBtn.disabled = isLoading;
    uploadBtn.disabled = isLoading;
    messageInput.disabled = isLoading;

    sendBtn.innerHTML = isLoading
        ? '<i class="fa-solid fa-spinner fa-spin"></i>'
        : '<i class="fa-solid fa-arrow-up"></i>';

    sendBtn.title = isLoading
        ? "Orinith is responding..."
        : "Send message";
}

/* ==========================================
   ASSISTANT AVATAR
========================================== */

function createAssistantAvatar() {
    const avatar = document.createElement("div");
    avatar.className = "assistant-avatar";

    const icon = document.createElement("i");
    icon.className = "fa-solid fa-robot";

    avatar.appendChild(icon);

    return avatar;
}

/* ==========================================
   SAFE MESSAGE CONTENT RENDERING
========================================== */

function renderMessageContent(container, text) {
    // Supports fenced code blocks and inline code.
    // All user/model text is inserted using textContent.
    const parts = String(text || "").split(/(```[\s\S]*?```)/g);

    parts.forEach((part) => {
        if (part.startsWith("```") && part.endsWith("```")) {
            const codeText = part.slice(3, -3);
            const firstNewline = codeText.indexOf("\n");

            let code = codeText;
            if (firstNewline !== -1) {
                const possibleLanguage = codeText
                    .slice(0, firstNewline)
                    .trim();

                if (/^[a-zA-Z0-9_+#.-]*$/.test(possibleLanguage)) {
                    code = codeText.slice(firstNewline + 1);
                }
            }

            const pre = document.createElement("pre");
            const codeElement = document.createElement("code");

            codeElement.textContent = code.replace(/\n$/, "");
            pre.appendChild(codeElement);
            container.appendChild(pre);

        } else {
            appendInlineText(container, part);
        }
    });
}

function appendInlineText(container, text) {
    const tokens = text.split(/(`[^`\n]+`)/g);

    tokens.forEach((token) => {
        if (token.startsWith("`") && token.endsWith("`")) {
            const code = document.createElement("code");
            code.textContent = token.slice(1, -1);
            container.appendChild(code);
        } else {
            const span = document.createElement("span");
            span.textContent = token;
            container.appendChild(span);
        }
    });
}

/* ==========================================
   CREATE MESSAGE BUBBLE
========================================== */

function createMessageElement(message) {
    const wrapper = document.createElement("div");
    wrapper.className = "message-wrapper " + message.role;

    if (message.role === "assistant") {
        wrapper.appendChild(createAssistantAvatar());
    }

    const bubble = document.createElement("div");
    bubble.className = "message-bubble";

    if (message.isError) {
        bubble.style.borderColor = "#8b4141";
    }

    if (message.file) {
        const fileLabel = document.createElement("div");
        fileLabel.className = "message-file";

        const fileIcon = document.createElement("i");
        fileIcon.className = "fa-solid fa-paperclip";

        const fileName = document.createElement("span");
        fileName.textContent = message.file;

        fileLabel.append(fileIcon, fileName);
        bubble.appendChild(fileLabel);
    }

    const content = document.createElement("div");
    content.className = "message-content";

    renderMessageContent(content, message.content);
    bubble.appendChild(content);

    if (message.intent) {
        const meta = document.createElement("div");
        meta.className = "message-meta";

        meta.textContent =
            message.intent +
            (
                message.language &&
                message.language !== "Unknown"
                    ? " · " + message.language
                    : ""
            );

        bubble.appendChild(meta);
    }

    wrapper.appendChild(bubble);

    return wrapper;
}

/* ==========================================
   TYPING INDICATOR
========================================== */

function createTypingIndicator() {
    const wrapper = document.createElement("div");
    wrapper.className = "message-wrapper assistant typing-wrapper";

    wrapper.appendChild(createAssistantAvatar());

    const content = document.createElement("div");

    const bubble = document.createElement("div");
    bubble.className = "typing-bubble";
    bubble.setAttribute("aria-label", "Orinith is typing");

    for (let i = 0; i < 3; i++) {
        const dot = document.createElement("span");
        bubble.appendChild(dot);
    }

    const label = document.createElement("span");
    label.className = "typing-label";
    label.textContent = "Orinith is thinking";

    content.append(bubble, label);
    wrapper.appendChild(content);

    return wrapper;
}

/* ==========================================
   RENDER CHAT MESSAGES
========================================== */

function renderMessages() {
    chatMessages.replaceChildren();

    if (currentChat.messages.length === 0) {
        welcomeScreen.style.display = "flex";
        chatMessages.appendChild(welcomeScreen);
        return;
    }

    welcomeScreen.style.display = "none";

    const messageList = document.createElement("div");
    messageList.className = "message-list";

    currentChat.messages.forEach((message) => {
        messageList.appendChild(
            createMessageElement(message)
        );
    });

    if (isLoading && !streamStarted) {
    messageList.appendChild(createTypingIndicator());
    }

    chatMessages.appendChild(messageList);

    requestAnimationFrame(() => {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    });
}

/* ==========================================
   CHAT HISTORY
========================================== */

function renderChatHistory() {
    chatHistory.replaceChildren();

    chats.forEach((chat) => {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = chat.title;
        button.title = chat.title;

        if (chat === currentChat) {
            button.classList.add("active");
        }

        button.addEventListener("click", () => {
            if (isLoading) return;

            currentChat = chat;

            attachedFile = null;
            messageInput.value = "";
            messageInput.style.height = "auto";

            fileInput.value = "";
            selectedFile.replaceChildren();

            renderMessages();
            renderChatHistory();
        });

        chatHistory.appendChild(button);
    });
}

/* ==========================================
   SUGGESTION BUTTONS
========================================== */

const suggestions = document.querySelectorAll(".suggestion");

suggestions.forEach((button) => {
    button.addEventListener("click", () => {
        if (isLoading) return;

        const title = button.querySelector("strong").textContent;

        const prompts = {
            "Debug my code":
                "Please debug my code and explain the errors.",

            "Generate code":
                "Help me generate code for the following requirement:",

            "Explain code":
                "Please explain this code step by step."
        };

        messageInput.value = prompts[title] || "";
        messageInput.focus();

        messageInput.dispatchEvent(new Event("input"));
    });
});

/* ==========================================
   INITIALIZE
========================================== */

renderMessages();
renderChatHistory();
updateComposerState();
messageInput.focus();

console.log("Orinith CodeX frontend initialized.");
