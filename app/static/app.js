const messagesEl = document.getElementById("chatMessages");
const welcomeTemplate = document.getElementById("welcome").outerHTML;
const chatForm = document.getElementById("chatForm");
const questionInput = document.getElementById("questionInput");
const sendBtn = document.getElementById("sendBtn");
const newChatBtn = document.getElementById("newChatBtn");
const dropzone = document.getElementById("dropzone");
const fileInput = document.getElementById("fileInput");
const uploadStatus = document.getElementById("uploadStatus");
const docList = document.getElementById("docList");
const emptyDocs = document.getElementById("emptyDocs");
const refreshDocs = document.getElementById("refreshDocs");
const statusDot = document.getElementById("statusDot");
const statusText = document.getElementById("statusText");

const sessionId = "session_" + Math.random().toString(36).slice(2, 10);
let isSending = false;

function escapeHtml(text) {
  return String(text)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function formatInlineMarkdown(text) {
  return escapeHtml(text)
    .replace(/^#{1,6}\s+/gm, "")
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
}

function renderReferences(references) {
  if (!references || references.length === 0) {
    return "";
  }
  const chips = references
    .map((ref) => {
      const match = String(ref).match(/^\[(\d+)\]\s*(.+)$/);
      if (match) {
        return `<span class="reference-chip"><span class="reference-index">${match[1]}</span>${escapeHtml(match[2])}</span>`;
      }
      return `<span class="reference-chip">${escapeHtml(ref)}</span>`;
    })
    .join("");
  return `
    <div class="references">
      <div class="references-label">引用来源</div>
      <div class="reference-list">${chips}</div>
    </div>
  `;
}

function scrollToBottom() {
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function removeWelcome() {
  const welcome = document.getElementById("welcome");
  if (welcome) {
    welcome.remove();
  }
}

function appendUserMessage(content) {
  removeWelcome();
  const wrapper = document.createElement("div");
  wrapper.className = "message user";
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = content;
  wrapper.appendChild(bubble);
  messagesEl.appendChild(wrapper);
  scrollToBottom();
}

function appendAssistantMessage(content, options = {}) {
  removeWelcome();
  const wrapper = document.createElement("div");
  wrapper.className = "message assistant";

  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.textContent = "✦";

  const bubble = document.createElement("div");
  bubble.className = "bubble";

  const answer = document.createElement("div");
  answer.className = "answer-content";
  if (options.isError) {
    answer.classList.add("error-bubble");
    answer.textContent = content;
  } else {
    answer.innerHTML = formatInlineMarkdown(content);
  }
  bubble.appendChild(answer);

  if (!options.isError) {
    bubble.insertAdjacentHTML("beforeend", renderReferences(options.references));
    if (options.taskType) {
      const tag = document.createElement("span");
      tag.className = "task-tag";
      tag.textContent = options.taskType === "summary" ? "总结任务" : "问答任务";
      bubble.appendChild(tag);
    }
  }

  wrapper.appendChild(avatar);
  wrapper.appendChild(bubble);
  messagesEl.appendChild(wrapper);
  scrollToBottom();
  return wrapper;
}

function appendTyping() {
  removeWelcome();
  const wrapper = document.createElement("div");
  wrapper.className = "message assistant";
  wrapper.id = "typingIndicator";
  wrapper.innerHTML = `
    <div class="avatar">✦</div>
    <div class="bubble">
      <div class="typing"><span></span><span></span><span></span></div>
    </div>
  `;
  messagesEl.appendChild(wrapper);
  scrollToBottom();
}

function removeTyping() {
  const typing = document.getElementById("typingIndicator");
  if (typing) {
    typing.remove();
  }
}

function autoResizeInput() {
  questionInput.style.height = "auto";
  questionInput.style.height = Math.min(questionInput.scrollHeight, 150) + "px";
}

async function sendQuestion(rawQuestion) {
  const question = rawQuestion.trim();
  if (!question || isSending) {
    return;
  }

  isSending = true;
  sendBtn.disabled = true;
  appendUserMessage(question);
  questionInput.value = "";
  autoResizeInput();
  appendTyping();

  try {
    const response = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question: question,
        session_id: sessionId
      })
    });
    const data = await response.json();
    removeTyping();

    if (data.status === "success") {
      appendAssistantMessage(data.answer, {
        references: data.references,
        taskType: data.task_type
      });
    } else {
      appendAssistantMessage(data.message || "请求失败", { isError: true });
    }
  } catch (error) {
    removeTyping();
    appendAssistantMessage("请求失败，请确认后端服务和 Qdrant 已启动。", {
      isError: true
    });
  } finally {
    isSending = false;
    sendBtn.disabled = false;
    questionInput.focus();
  }
}

chatForm.addEventListener("submit", (event) => {
  event.preventDefault();
  sendQuestion(questionInput.value);
});

questionInput.addEventListener("input", autoResizeInput);
questionInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    sendQuestion(questionInput.value);
  }
});

messagesEl.addEventListener("click", (event) => {
  const chip = event.target.closest(".suggestion");
  if (chip) {
    sendQuestion(chip.dataset.question || chip.textContent);
  }
});

newChatBtn.addEventListener("click", () => {
  if (isSending) {
    return;
  }
  messagesEl.innerHTML = welcomeTemplate;
  questionInput.focus();
});

/* ---------- 文档上传 ---------- */
function setUploadStatus(type, message) {
  uploadStatus.hidden = false;
  uploadStatus.className = "upload-status " + type;
  uploadStatus.textContent = message;
}

async function uploadFiles(fileList) {
  const files = Array.from(fileList);
  if (files.length === 0) {
    return;
  }

  for (const file of files) {
    setUploadStatus("loading", `正在上传并解析：${file.name}…`);
    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch("/upload", {
        method: "POST",
        body: formData
      });
      const data = await response.json();
      if (data.status === "success") {
        setUploadStatus(
          "success",
          `已入库：${data.original_name}（${data.chunk_count} 个片段）`
        );
      } else {
        setUploadStatus("error", data.message || "上传失败");
      }
    } catch (error) {
      setUploadStatus("error", "上传失败，请检查后端服务是否启动");
    }
  }

  await loadDocuments();
  await checkHealth();
}

dropzone.addEventListener("click", () => fileInput.click());
dropzone.addEventListener("keydown", (event) => {
  if (event.key === "Enter" || event.key === " ") {
    event.preventDefault();
    fileInput.click();
  }
});
fileInput.addEventListener("change", () => {
  uploadFiles(fileInput.files);
  fileInput.value = "";
});

["dragenter", "dragover"].forEach((eventName) => {
  dropzone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropzone.classList.add("dragover");
  });
});

["dragleave", "drop"].forEach((eventName) => {
  dropzone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropzone.classList.remove("dragover");
  });
});

dropzone.addEventListener("drop", (event) => {
  uploadFiles(event.dataTransfer.files);
});

/* ---------- 知识库文档列表 ---------- */
function renderDocuments(documents) {
  docList.innerHTML = "";
  emptyDocs.style.display = documents.length > 0 ? "none" : "block";

  documents.forEach((doc) => {
    const item = document.createElement("li");
    item.className = "doc-item";
    item.innerHTML = `
      <div class="doc-icon" aria-hidden="true">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
          <polyline points="14 2 14 8 20 8"></polyline>
        </svg>
      </div>
      <div class="doc-info">
        <div class="doc-name" title="${escapeHtml(doc.file_name)}">${escapeHtml(doc.file_name)}</div>
        <div class="doc-count">${doc.chunk_count} 个知识片段</div>
      </div>
    `;
    docList.appendChild(item);
  });
}

async function loadDocuments() {
  try {
    const response = await fetch("/documents");
    const data = await response.json();
    renderDocuments(data.documents || []);
  } catch (error) {
    emptyDocs.style.display = "block";
    emptyDocs.textContent = "读取文档列表失败";
  }
}

refreshDocs.addEventListener("click", () => {
  loadDocuments();
  checkHealth();
});

/* ---------- 服务状态 ---------- */
async function checkHealth() {
  try {
    const response = await fetch("/health");
    const data = await response.json();
    if (data.qdrant) {
      statusDot.className = "status-dot online";
      statusText.textContent = "服务正常 · Qdrant 已连接";
    } else {
      statusDot.className = "status-dot offline";
      statusText.textContent = "Qdrant 未连接";
    }
  } catch (error) {
    statusDot.className = "status-dot offline";
    statusText.textContent = "后端服务未连接";
  }
}

function init() {
  checkHealth();
  loadDocuments();
  questionInput.focus();
}

init();
