const chatForm = document.querySelector("#chatForm");
const messageInput = document.querySelector("#messageInput");
const messageList = document.querySelector("#messageList");
const chatScrollArea = document.querySelector("#chatScrollArea");
const welcomeBlock = document.querySelector("#welcomeBlock");
const sendButton = document.querySelector("#sendButton");
const newChatButton = document.querySelector("#newChatButton");
const clearChatButton = document.querySelector("#clearChatButton");
const suggestions = document.querySelector("#suggestions");


let isReplying = false;

function getTimeLabel() {
  return new Intl.DateTimeFormat(undefined, {
    hour: "numeric",
    minute: "2-digit",
  }).format(new Date());
}

function scrollToLatest() {
  chatScrollArea.scrollTop = chatScrollArea.scrollHeight;
}

function createMessage(role, content) {
  const row = document.createElement("article");
  row.className = `message-row ${role}`;

  const avatar = document.createElement("span");
  avatar.className = "message-avatar";
  avatar.setAttribute("aria-hidden", "true");
  avatar.textContent = role === "assistant" ? "z" : "JD";

  const body = document.createElement("div");
  body.className = "message-body";

  const meta = document.createElement("div");
  meta.className = "message-meta";

  const name = document.createElement("strong");
  name.textContent = role === "assistant" ? "Zendek · Sample reply" : "You";
  const time = document.createElement("span");
  time.textContent = getTimeLabel();
  meta.append(name, time);

  const bubble = document.createElement("div");
  bubble.className = "message-bubble";
  bubble.textContent = content;

  body.append(meta, bubble);
  row.append(avatar, body);
  return row;
}

function createTypingIndicator() {
  const row = document.createElement("article");
  row.className = "message-row assistant";
  row.setAttribute("aria-label", "Zendek is typing");

  const avatar = document.createElement("span");
  avatar.className = "message-avatar";
  avatar.setAttribute("aria-hidden", "true");
  avatar.textContent = "z";

  const body = document.createElement("div");
  body.className = "message-body";

  const meta = document.createElement("div");
  meta.className = "message-meta";
  const name = document.createElement("strong");
  name.textContent = "Zendek";
  meta.append(name);

  const bubble = document.createElement("div");
  bubble.className = "message-bubble typing-bubble";
  bubble.setAttribute("aria-hidden", "true");
  for (let index = 0; index < 3; index += 1) {
    bubble.append(document.createElement("span"));
  }

  body.append(meta, bubble);
  row.append(avatar, body);
  return row;
}

function setBusy(busy) {
  isReplying = busy;
  messageInput.disabled = busy;
  sendButton.disabled = busy || !messageInput.value.trim();
  if (!busy) {
    messageInput.focus();
  }
}

async function sendMessage(text) {
  const message = text.trim();
  if (!message || isReplying) return;

  welcomeBlock.hidden = true;
  suggestions.hidden = true;
  messageList.append(createMessage("user", message));
  messageInput.value = "";
  messageInput.style.height = "auto";
  setBusy(true);

  const typingIndicator = createTypingIndicator();
  messageList.append(typingIndicator);
  scrollToLatest();

  try {
    const response = await fetch("http://127.0.0.1:8000/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    });

    if (!response.ok) {
      throw new Error(`Chat API returned status ${response.status}`);
    }

    const data = await response.json();
    if (typeof data.reply !== "string") {
      throw new Error("Chat API returned an invalid response.");
    }

    messageList.append(createMessage("assistant", data.reply));
  } catch (error) {
    console.error("Failed to get a chat reply:", error);
    window.alert("Couldn't get a reply. Check that the backend is running, then try again.");
  } finally {
    typingIndicator.remove();
    setBusy(false);
    scrollToLatest();
  }
}

function resetChat() {
  messageList.replaceChildren();
  welcomeBlock.hidden = false;
  suggestions.hidden = false;
  messageInput.value = "";
  messageInput.style.height = "auto";
  setBusy(false);
  chatScrollArea.scrollTop = 0;
}

chatForm.addEventListener("submit", (event) => {
  event.preventDefault();
  sendMessage(messageInput.value);
});

messageInput.addEventListener("input", () => {
  messageInput.style.height = "auto";
  messageInput.style.height = `${Math.min(messageInput.scrollHeight, 150)}px`;
  sendButton.disabled = isReplying || !messageInput.value.trim();
});

messageInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    chatForm.requestSubmit();
  }
});

suggestions.addEventListener("click", (event) => {
  const button = event.target.closest("[data-prompt]");
  if (button) {
    sendMessage(button.dataset.prompt);
  }
});

newChatButton.addEventListener("click", resetChat);
clearChatButton.addEventListener("click", resetChat);

document.addEventListener("keydown", (event) => {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
    event.preventDefault();
    resetChat();
    messageInput.focus();
  }
});
