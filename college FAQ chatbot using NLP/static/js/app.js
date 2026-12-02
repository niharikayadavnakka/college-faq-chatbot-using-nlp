/**
 * CampusConnect AI - Frontend Logic
 * Connects UI interactions to Python Flask NLP backend.
 * Features: Clickable suggestions, chat history persistence, Clear Chat, Export, Audio/visual cues.
 */

document.addEventListener("DOMContentLoaded", () => {
  // DOM Elements
  const chatMessages = document.getElementById("chatMessages");
  const chatForm = document.getElementById("chatForm");
  const userInput = document.getElementById("userInput");
  const sendBtn = document.getElementById("sendBtn");
  const clearInputBtn = document.getElementById("clearInputBtn");
  const clearChatBtn = document.getElementById("clearChatBtn");
  const exportChatBtn = document.getElementById("exportChatBtn");
  const themeToggleBtn = document.getElementById("themeToggleBtn");
  const welcomeBanner = document.getElementById("welcomeBanner");
  const contextSuggestionBar = document.getElementById("contextSuggestionBar");
  const contextChipsScroll = document.getElementById("contextChipsScroll");
  const categoryPillsList = document.getElementById("categoryPillsList");
  const sidebarSuggestionsCloud = document.getElementById("sidebarSuggestionsCloud");
  const toastContainer = document.getElementById("toastContainer");

  // Modal Elements
  const faqModal = document.getElementById("faqModal");
  const openFaqModalBtn = document.getElementById("openFaqModalBtn");
  const closeFaqModalBtn = document.getElementById("closeFaqModalBtn");
  const faqModalBody = document.getElementById("faqModalBody");
  const faqSearchInput = document.getElementById("faqSearchInput");

  // State Variables
  const STORAGE_KEY = "campusconnect_chat_history";
  const THEME_KEY = "campusconnect_theme";
  let chatHistory = [];
  let isAwaitingResponse = false;
  let allFaqsCache = [];

  // ----------------------------------------------------
  // 1. Initialization
  // ----------------------------------------------------
  initTheme();
  loadChatHistory();
  setupEventListeners();

  // ----------------------------------------------------
  // 2. Theme Management
  // ----------------------------------------------------
  function initTheme() {
    const savedTheme = localStorage.getItem(THEME_KEY) || "theme-light";
    document.body.className = savedTheme;
    updateThemeIcon(savedTheme);
  }

  function toggleTheme() {
    const isDark = document.body.classList.contains("theme-dark");
    const nextTheme = isDark ? "theme-light" : "theme-dark";
    document.body.className = nextTheme;
    localStorage.setItem(THEME_KEY, nextTheme);
    updateThemeIcon(nextTheme);
    showToast(isDark ? "Switched to Light theme" : "Switched to Dark theme", "info");
  }

  function updateThemeIcon(theme) {
    if (!themeToggleBtn) return;
    const icon = themeToggleBtn.querySelector("i");
    if (icon) {
      icon.className = theme === "theme-dark" ? "fa-solid fa-sun" : "fa-solid fa-moon";
    }
  }

  // ----------------------------------------------------
  // 3. Chat History (localStorage)
  // ----------------------------------------------------
  function loadChatHistory() {
    try {
      const stored = localStorage.getItem(STORAGE_KEY);
      if (stored) {
        chatHistory = JSON.parse(stored);
      }
    } catch (e) {
      console.warn("Could not read chat history from localStorage", e);
      chatHistory = [];
    }

    if (chatHistory && chatHistory.length > 0) {
      if (welcomeBanner) welcomeBanner.style.display = "none";
      chatHistory.forEach((msg) => {
        if (msg.role === "user") {
          renderUserBubble(msg.text, msg.time, false);
        } else {
          renderAssistantBubble(msg, false);
        }
      });
      scrollToBottom();
    } else {
      if (welcomeBanner) welcomeBanner.style.display = "flex";
    }
  }

  function saveChatHistory() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(chatHistory));
    } catch (e) {
      console.warn("Could not save chat history to localStorage", e);
    }
  }

  function clearChat() {
    if (chatHistory.length === 0) {
      showToast("Chat is already empty", "info");
      return;
    }

    if (confirm("Are you sure you want to clear your entire chat conversation?")) {
      chatHistory = [];
      localStorage.removeItem(STORAGE_KEY);
      
      // Clear DOM
      chatMessages.innerHTML = "";
      if (welcomeBanner) {
        welcomeBanner.style.display = "flex";
        chatMessages.appendChild(welcomeBanner);
      }

      if (contextSuggestionBar) {
        contextSuggestionBar.style.display = "none";
      }

      showToast("Chat history cleared successfully!", "success");
    }
  }

  function exportChat() {
    if (chatHistory.length === 0) {
      showToast("No conversation to export!", "warning");
      return;
    }

    let transcript = "========================================================\n";
    transcript += "  CampusConnect AI - College FAQ Chat Transcript\n";
    transcript += "  Generated on: " + new Date().toLocaleString() + "\n";
    transcript += "========================================================\n\n";

    chatHistory.forEach((msg, idx) => {
      const speaker = msg.role === "user" ? "STUDENT" : "CAMPUS BOT";
      const time = msg.time || "";
      transcript += `[${time}] ${speaker}:\n${msg.text}\n`;
      if (msg.category && msg.role !== "user") {
        transcript += `[Category: ${msg.category} | Confidence: ${msg.confidence_percent || 0}%]\n`;
      }
      transcript += "\n--------------------------------------------------------\n\n";
    });

    const blob = new Blob([transcript], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const downloadAnchor = document.createElement("a");
    downloadAnchor.href = url;
    downloadAnchor.download = `CampusConnect_Chat_${Date.now()}.txt`;
    document.body.appendChild(downloadAnchor);
    downloadAnchor.click();
    document.body.removeChild(downloadAnchor);
    URL.revokeObjectURL(url);

    showToast("Chat transcript downloaded!", "success");
  }

  // ----------------------------------------------------
  // 4. Send Message & NLP Backend Integration
  // ----------------------------------------------------
  async function submitQuestion(questionText) {
    const query = (questionText || "").trim();
    if (!query || isAwaitingResponse) return;

    // Reset input field
    userInput.value = "";
    if (clearInputBtn) clearInputBtn.style.display = "none";
    sendBtn.disabled = true;
    isAwaitingResponse = true;

    // Hide welcome banner if visible
    if (welcomeBanner) welcomeBanner.style.display = "none";

    // Format current time
    const timeStr = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

    // 1. Render User Message
    renderUserBubble(query, timeStr, true);
    chatHistory.push({ role: "user", text: query, time: timeStr });
    saveChatHistory();
    scrollToBottom();

    // 2. Render Typing Indicator
    const typingId = showTypingIndicator();
    scrollToBottom();

    try {
      // 3. Call Python Flask NLP Backend
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: query }),
      });

      removeTypingIndicator(typingId);

      if (!response.ok) {
        throw new Error(`Server responded with status: ${response.status}`);
      }

      const data = await response.json();

      // 4. Render Assistant Bubble
      const assistantMessage = {
        role: "assistant",
        text: data.answer || "Sorry, I could not retrieve an answer at this time.",
        category: data.category || "General",
        matched_question: data.matched_question || "",
        confidence: data.confidence || 0,
        confidence_percent: data.confidence_percent || 0,
        is_fallback: Boolean(data.is_fallback),
        suggestions: data.suggestions || [],
        time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
      };

      renderAssistantBubble(assistantMessage, true);
      chatHistory.push(assistantMessage);
      saveChatHistory();

      // Update contextual suggestion bar
      if (assistantMessage.suggestions && assistantMessage.suggestions.length > 0) {
        updateContextSuggestions(assistantMessage.suggestions);
      }

    } catch (err) {
      removeTypingIndicator(typingId);
      console.error("Chat API error:", err);

      const errorMessage = {
        role: "assistant",
        text: "I'm having trouble connecting to the college NLP service. Please check your network or try again shortly.",
        category: "System Notice",
        confidence_percent: 0,
        is_fallback: true,
        suggestions: [
          "How can I apply for undergraduate (UG) admission?",
          "When are the end-semester examinations conducted?",
          "What are the central library working hours?"
        ],
        time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
      };

      renderAssistantBubble(errorMessage, true);
      showToast("Unable to reach NLP backend.", "warning");
    } finally {
      isAwaitingResponse = false;
      sendBtn.disabled = false;
      userInput.focus();
      scrollToBottom();
    }
  }

  // ----------------------------------------------------
  // 5. Bubble Rendering Helpers
  // ----------------------------------------------------
  function renderUserBubble(text, time, animate) {
    const row = document.createElement("div");
    row.className = `chat-row user ${animate ? "animated" : ""}`;

    row.innerHTML = `
      <div class="chat-avatar" title="You">
        <i class="fa-solid fa-user"></i>
      </div>
      <div class="message-bubble">
        <div class="message-text">${escapeHtml(text)}</div>
        <div class="message-meta">${time || ""}</div>
      </div>
    `;

    chatMessages.appendChild(row);
  }

  function renderAssistantBubble(msg, animate) {
    const row = document.createElement("div");
    row.className = `chat-row assistant ${animate ? "animated" : ""}`;

    const isFallback = msg.is_fallback;
    const confScore = msg.confidence_percent || 0;
    let badgeClass = "confidence-badge";
    if (isFallback) badgeClass += " fallback";
    else if (confScore < 30) badgeClass += " low";

    // Format suggestions if available
    let suggestionsHtml = "";
    if (msg.suggestions && msg.suggestions.length > 0) {
      suggestionsHtml = `
        <div class="message-suggestions">
          <div class="suggestions-title">
            <i class="fa-solid fa-wand-magic-sparkles"></i> ${isFallback ? "Try one of these questions:" : "Related questions:"}
          </div>
          ${msg.suggestions
            .map(
              (s) => `
            <button class="bot-suggestion-btn" data-question="${escapeHtml(s)}">
              <i class="fa-regular fa-comments"></i>
              <span>${escapeHtml(s)}</span>
            </button>
          `
            )
            .join("")}
        </div>
      `;
    }

    row.innerHTML = `
      <div class="chat-avatar" title="CampusConnect AI">
        <i class="fa-solid fa-graduation-cap"></i>
      </div>
      <div class="message-bubble">
        <div class="assistant-header">
          <div class="meta-badges">
            <span class="category-tag">${escapeHtml(msg.category || "FAQ")}</span>
            <span class="${badgeClass}">
              ${isFallback ? "Fallback Mode" : `${confScore}% Match`}
            </span>
          </div>
          <span class="message-time">${msg.time || ""}</span>
        </div>

        <div class="message-text">
          ${formatMarkdownText(msg.text)}
        </div>

        ${suggestionsHtml}

        <div class="message-actions">
          <button class="action-icon-btn copy-btn" title="Copy answer to clipboard">
            <i class="fa-regular fa-copy"></i>
          </button>
          <button class="action-icon-btn like-btn" title="Helpful response">
            <i class="fa-regular fa-thumbs-up"></i>
          </button>
          <button class="action-icon-btn dislike-btn" title="Needs improvement">
            <i class="fa-regular fa-thumbs-down"></i>
          </button>
        </div>
      </div>
    `;

    // Hook up internal buttons for this bubble
    const copyBtn = row.querySelector(".copy-btn");
    copyBtn.addEventListener("click", () => {
      navigator.clipboard.writeText(msg.text).then(() => {
        showToast("Answer copied to clipboard!", "success");
      });
    });

    const likeBtn = row.querySelector(".like-btn");
    likeBtn.addEventListener("click", () => {
      likeBtn.classList.toggle("liked");
      showToast("Thank you for your feedback!", "info");
    });

    const dislikeBtn = row.querySelector(".dislike-btn");
    dislikeBtn.addEventListener("click", () => {
      dislikeBtn.classList.toggle("disliked");
      showToast("Feedback noted. We will refine this FAQ.", "info");
    });

    // Hook up any nested suggestion buttons
    row.querySelectorAll(".bot-suggestion-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const q = btn.getAttribute("data-question");
        if (q) submitQuestion(q);
      });
    });

    chatMessages.appendChild(row);
  }

  function showTypingIndicator() {
    const id = "typing-" + Date.now();
    const row = document.createElement("div");
    row.id = id;
    row.className = "chat-row assistant";
    row.innerHTML = `
      <div class="chat-avatar">
        <i class="fa-solid fa-graduation-cap"></i>
      </div>
      <div class="message-bubble typing-bubble">
        <div class="typing-indicator">
          <div class="typing-dot"></div>
          <div class="typing-dot"></div>
          <div class="typing-dot"></div>
        </div>
      </div>
    `;
    chatMessages.appendChild(row);
    return id;
  }

  function removeTypingIndicator(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
  }

  function scrollToBottom() {
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  // ----------------------------------------------------
  // 6. Context & Dynamic Suggestions
  // ----------------------------------------------------
  function updateContextSuggestions(suggestions) {
    if (!contextSuggestionBar || !contextChipsScroll) return;

    if (!suggestions || suggestions.length === 0) {
      contextSuggestionBar.style.display = "none";
      return;
    }

    contextChipsScroll.innerHTML = "";
    suggestions.forEach((q) => {
      const chip = document.createElement("button");
      chip.className = "context-chip";
      chip.textContent = q;
      chip.addEventListener("click", () => submitQuestion(q));
      contextChipsScroll.appendChild(chip);
    });

    contextSuggestionBar.style.display = "flex";
  }

  // ----------------------------------------------------
  // 7. Event Listeners & Suggestions Delegation
  // ----------------------------------------------------
  function setupEventListeners() {
    // Form submit
    chatForm.addEventListener("submit", (e) => {
      e.preventDefault();
      submitQuestion(userInput.value);
    });

    // Input input changes
    userInput.addEventListener("input", () => {
      if (clearInputBtn) {
        clearInputBtn.style.display = userInput.value.trim() ? "block" : "none";
      }
    });

    if (clearInputBtn) {
      clearInputBtn.addEventListener("click", () => {
        userInput.value = "";
        clearInputBtn.style.display = "none";
        userInput.focus();
      });
    }

    // Top action buttons
    if (clearChatBtn) clearChatBtn.addEventListener("click", clearChat);
    if (exportChatBtn) exportChatBtn.addEventListener("click", exportChat);
    if (themeToggleBtn) themeToggleBtn.addEventListener("click", toggleTheme);

    // Welcome banner suggestion pills
    document.querySelectorAll(".welcome-pill").forEach((pill) => {
      pill.addEventListener("click", () => {
        const q = pill.getAttribute("data-question");
        if (q) submitQuestion(q);
      });
    });

    // Sidebar suggestion chips
    if (sidebarSuggestionsCloud) {
      sidebarSuggestionsCloud.querySelectorAll(".suggestion-chip").forEach((chip) => {
        chip.addEventListener("click", () => {
          const q = chip.getAttribute("data-question");
          if (q) submitQuestion(q);
        });
      });
    }

    // Category pills filter
    if (categoryPillsList) {
      categoryPillsList.querySelectorAll(".cat-pill").forEach((pill) => {
        pill.addEventListener("click", () => {
          categoryPillsList.querySelectorAll(".cat-pill").forEach((p) => p.classList.remove("active"));
          pill.classList.add("active");
          const category = pill.getAttribute("data-category");
          filterSidebarSuggestions(category);
        });
      });
    }

    // Modal Events
    if (openFaqModalBtn) openFaqModalBtn.addEventListener("click", openFaqModal);
    if (closeFaqModalBtn) closeFaqModalBtn.addEventListener("click", closeFaqModal);
    if (faqModal) {
      faqModal.addEventListener("click", (e) => {
        if (e.target === faqModal) closeFaqModal();
      });
    }
    if (faqSearchInput) {
      faqSearchInput.addEventListener("input", (e) => {
        renderFaqListInModal(e.target.value);
      });
    }
  }

  // Filter sidebar suggestions by selected category
  async function filterSidebarSuggestions(category) {
    try {
      const url = category && category !== "All" ? `/api/faqs?category=${encodeURIComponent(category)}` : "/api/faqs";
      const res = await fetch(url);
      const data = await res.json();

      if (data.status === "success" && sidebarSuggestionsCloud) {
        sidebarSuggestionsCloud.innerHTML = "";
        const sampleList = data.faqs.slice(0, 7);
        sampleList.forEach((item) => {
          const chip = document.createElement("button");
          chip.className = "suggestion-chip";
          chip.setAttribute("data-question", item.question);
          chip.innerHTML = `
            <i class="fa-regular fa-circle-question"></i>
            <span>${escapeHtml(item.question)}</span>
          `;
          chip.addEventListener("click", () => submitQuestion(item.question));
          sidebarSuggestionsCloud.appendChild(chip);
        });
      }
    } catch (e) {
      console.error("Failed to load category FAQs", e);
    }
  }

  // ----------------------------------------------------
  // 8. FAQ Directory Modal
  // ----------------------------------------------------
  async function openFaqModal() {
    faqModal.classList.add("open");
    faqModal.setAttribute("aria-hidden", "false");
    document.body.style.overflow = "hidden";

    if (allFaqsCache.length === 0) {
      try {
        const res = await fetch("/api/faqs");
        const data = await res.json();
        if (data.status === "success") {
          allFaqsCache = data.faqs;
          renderFaqListInModal();
        }
      } catch (err) {
        faqModalBody.innerHTML = `<div class="error-notice">Could not load FAQ database.</div>`;
      }
    } else {
      renderFaqListInModal(faqSearchInput ? faqSearchInput.value : "");
    }
  }

  function closeFaqModal() {
    faqModal.classList.remove("open");
    faqModal.setAttribute("aria-hidden", "true");
    document.body.style.overflow = "";
  }

  function renderFaqListInModal(searchTerm = "") {
    if (!faqModalBody) return;
    const term = searchTerm.trim().toLowerCase();

    const filtered = allFaqsCache.filter(
      (f) =>
        f.question.toLowerCase().includes(term) ||
        f.answer.toLowerCase().includes(term) ||
        f.category.toLowerCase().includes(term)
    );

    if (filtered.length === 0) {
      faqModalBody.innerHTML = `
        <div style="text-align:center; padding: 40px; color: var(--text-muted);">
          <i class="fa-solid fa-search" style="font-size: 28px; margin-bottom: 10px; display:block;"></i>
          No FAQ entries matched "${escapeHtml(searchTerm)}".
        </div>
      `;
      return;
    }

    faqModalBody.innerHTML = "";
    filtered.forEach((faq) => {
      const card = document.createElement("div");
      card.className = "faq-item-card";
      card.innerHTML = `
        <div class="faq-card-header">
          <h4>${escapeHtml(faq.question)}</h4>
          <span class="category-tag">${escapeHtml(faq.category)}</span>
        </div>
        <p>${escapeHtml(faq.answer)}</p>
        <button class="faq-ask-now-btn" data-question="${escapeHtml(faq.question)}">
          <i class="fa-solid fa-paper-plane"></i> Ask Chatbot
        </button>
      `;

      card.querySelector(".faq-ask-now-btn").addEventListener("click", () => {
        closeFaqModal();
        submitQuestion(faq.question);
      });

      faqModalBody.appendChild(card);
    });
  }

  // ----------------------------------------------------
  // 9. Toast Notifications
  // ----------------------------------------------------
  function showToast(message, type = "info") {
    if (!toastContainer) return;

    const toast = document.createElement("div");
    toast.className = `toast ${type}`;

    let icon = "fa-info-circle";
    if (type === "success") icon = "fa-check-circle";
    if (type === "warning") icon = "fa-triangle-exclamation";

    toast.innerHTML = `
      <i class="fa-solid ${icon}"></i>
      <span>${escapeHtml(message)}</span>
    `;

    toastContainer.appendChild(toast);

    setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transform = "translateY(10px)";
      toast.style.transition = "all 0.3s ease";
      setTimeout(() => toast.remove(), 300);
    }, 3200);
  }

  // ----------------------------------------------------
  // 10. Utilities
  // ----------------------------------------------------
  function escapeHtml(str) {
    if (!str) return "";
    return str
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }

  function formatMarkdownText(text) {
    if (!text) return "";
    // Basic Markdown formatting (bold, links, breaks)
    let formatted = escapeHtml(text);
    formatted = formatted.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
    formatted = formatted.replace(/\*(.*?)\*/g, "<em>$1</em>");
    formatted = formatted.replace(/\n\n/g, "<br><br>");
    formatted = formatted.replace(/\n/g, "<br>");
    return formatted;
  }
});
