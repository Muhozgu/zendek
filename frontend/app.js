const chatForm = document.querySelector("#chatForm");
const messageInput = document.querySelector("#messageInput");
const messageList = document.querySelector("#messageList");
const chatScrollArea = document.querySelector("#chatScrollArea");
const welcomeBlock = document.querySelector("#welcomeBlock");
const sendButton = document.querySelector("#sendButton");
const newChatButton = document.querySelector("#newChatButton");
const clearChatButton = document.querySelector("#clearChatButton");
const suggestions = document.querySelector("#suggestions");

const sampleReplies = [
  "Thanks for reaching out. This is a sample reply in the Zendek UI preview. Once the backend is connected, I’ll be able to help with your question.",
  "I’m glad you asked. This response is just a preview; the live Zendek assistant will answer here after the backend connection is in place.",
  "Got it. This chat is currently showing sample replies so you can try the interface. Your real assistant will respond here when connected.",
];

let replyIndex = 0;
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

function sendMessage(text) {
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

  window.setTimeout(() => {
    typingIndicator.remove();
    messageList.append(
      createMessage("assistant", sampleReplies[replyIndex % sampleReplies.length]),
    );
    replyIndex += 1;
    setBusy(false);
    scrollToLatest();
  }, 750);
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
