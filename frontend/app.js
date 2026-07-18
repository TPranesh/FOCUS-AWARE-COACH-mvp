// Focus-Aware Socratic AI Coach MVP Frontend Logic

// Telemetry State
let blurCount = 0;
let isFocused = true;

// Configurable Blur Threshold matching Backend
const BLUR_THRESHOLD = 3;

// DOM Elements
const blurCounterEl = document.getElementById('blur-counter');
const attentionStatusEl = document.getElementById('attention-status');
const attentionTextEl = document.getElementById('attention-text');
const codeEditorEl = document.getElementById('code-editor');
const taskSelectEl = document.getElementById('task-select');
const topicSelectorWrapper = document.getElementById('topic-selector-wrapper');
const submitCodeBtn = document.getElementById('submit-code');
const conceptChatMessagesEl = document.getElementById('concept-chat-messages');
const openChatMessagesEl = document.getElementById('open-chat-messages');
const chatInputEl = document.getElementById('chat-input');
const sendChatBtn = document.getElementById('send-chat');

// Navigation & Toggle Elements
const onboardingContainer = document.getElementById('onboarding-container');
const mainWorkspace = document.getElementById('main-workspace');
const homeBtn = document.getElementById('home-btn');
const toggleEditorBtn = document.getElementById('toggle-editor-btn');
const toggleEditorBtnText = document.getElementById('toggle-editor-btn-text');
const chatHeaderTextEl = document.getElementById('chat-header-text');
const startOpenChatBtn = document.getElementById('start-open-chat-btn');

// ==========================================
// 0. Workspace & Code Editor Visibility Controls
// ==========================================

function showCodeEditor() {
    if (mainWorkspace) {
        mainWorkspace.classList.remove('editor-hidden');
    }
    if (toggleEditorBtn) {
        toggleEditorBtn.style.display = 'flex';
    }
    if (toggleEditorBtnText) {
        toggleEditorBtnText.textContent = 'Hide Editor';
    }
}

function hideCodeEditor() {
    if (mainWorkspace) {
        mainWorkspace.classList.add('editor-hidden');
    }
    if (toggleEditorBtn) {
        toggleEditorBtn.style.display = 'flex';
    }
    if (toggleEditorBtnText) {
        toggleEditorBtnText.textContent = 'Show Editor';
    }
}

function toggleCodeEditor() {
    if (mainWorkspace && mainWorkspace.classList.contains('editor-hidden')) {
        showCodeEditor();
    } else {
        hideCodeEditor();
    }
}

// Active State
let currentMode = "concept_learning"; // default active mode

// In-Memory Chat History for Topic-based Isolation
const topicConversations = {
    variables: [],
    if_else: [],
    loops: [],
    functions: [],
    arrays: [],
    oop: [],
    recursion: []
};
let openChatConversation = [];

// Backend Configuration
const API_URL = window.location.protocol.startsWith('http')
    ? '/api/submit'
    : 'http://127.0.0.1:8001/api/submit';


// 1. Telemetry Tracking & Automated Nudge


function updateAttentionUI() {
    if (blurCounterEl) {
        blurCounterEl.textContent = blurCount;
    }

    if (attentionStatusEl && attentionTextEl) {
        if (isFocused) {
            attentionStatusEl.classList.remove('distracted');
            attentionStatusEl.classList.add('focused');
            attentionTextEl.textContent = 'Focused';
        } else {
            attentionStatusEl.classList.remove('focused');
            attentionStatusEl.classList.add('distracted');
            attentionTextEl.textContent = 'Distracted';
        }
    }
}

function triggerDistraction() {
    if (isFocused) {
        isFocused = false;
        blurCount++;
        updateAttentionUI();
        console.log(`[Telemetry] Focus lost. Current blur count: ${blurCount}`);
    }
}

function triggerFocus() {
    if (!isFocused) {
        isFocused = true;
        updateAttentionUI();
        console.log('[Telemetry] Focus restored.');

        // Automated proactive focus nudge when returning
        if (blurCount > BLUR_THRESHOLD) {
            appendChatMessage(
                "Focus Coach",
                `I noticed you've switched windows or tabs ${blurCount} times. ` +
                "Writing code requires a lot of working memory! Let's pause, take a breath, " +
                "and refocus. What is the very next line of code you're trying to write?",
                "nudge"
            );
            // Reset count immediately to give ADHD learners a clean slate
            blurCount = 0;
            updateAttentionUI();
        }
    }
}

window.addEventListener('blur', triggerDistraction);
window.addEventListener('focus', triggerFocus);

document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
        triggerDistraction();
    } else {
        triggerFocus();
    }
});


// 2. Chat Timeline Operations


/**
 * Appends a message bubble card into the active chat log timeline
 * @param {string} sender - Display name of the sender
 * @param {string} text - Message content text
 * @param {string} type - Message classification type ('user' | 'coach' | 'nudge' | 'ast-alert')
 * @param {string|null} mode - Target mode chat pane. Defaults to current active mode.
 */
function appendChatMessage(sender, text, type, mode = null) {
    const targetMode = mode || currentMode;
    const activeTopic = taskSelectEl ? taskSelectEl.value : "";

    // Save to history if not typing indicator
    if (!type.includes("typing-indicator")) {
        const messageObj = { sender, text, type };
        if (targetMode === 'concept_learning') {
            if (activeTopic && topicConversations[activeTopic]) {
                topicConversations[activeTopic].push(messageObj);
            }
        } else {
            openChatConversation.push(messageObj);
        }
    }

    const container = targetMode === 'concept_learning' ? conceptChatMessagesEl : openChatMessagesEl;
    if (!container) return;

    drawMessageToContainer(container, sender, text, type);
}

function drawMessageToContainer(container, sender, text, type) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `chat-message ${type}`;

    // Add meta header
    const metaSpan = document.createElement('span');
    metaSpan.className = 'message-meta';
    metaSpan.textContent = sender;

    // Parse MCQ Block
    let displayText = text;
    let mcqHtml = '';

    const mcqRegex = /\[MCQ\]([\s\S]*?)\[\/MCQ\]/i;
    const mcqMatch = text.match(mcqRegex);

    if (mcqMatch) {
        // Remove the MCQ block from the main text
        displayText = text.replace(mcqMatch[0], '').trim();

        const mcqContent = mcqMatch[1].trim();
        const lines = mcqContent.split('\n').map(line => line.trim()).filter(line => line);

        let questionText = "";
        let options = [];

        for (const line of lines) {
            if (line.startsWith('[OPTION_A]')) options.push({ id: 'A', text: line.replace('[OPTION_A]', '').trim() });
            else if (line.startsWith('[OPTION_B]')) options.push({ id: 'B', text: line.replace('[OPTION_B]', '').trim() });
            else if (line.startsWith('[OPTION_C]')) options.push({ id: 'C', text: line.replace('[OPTION_C]', '').trim() });
            else if (line.startsWith('[OPTION_D]')) options.push({ id: 'D', text: line.replace('[OPTION_D]', '').trim() });
            else questionText += line + " ";
        }

        // Build MCQ interactive UI
        if (options.length > 0) {
            mcqHtml = `<div class="mcq-container">
                <div class="mcq-question">${questionText}</div>
                <div class="mcq-options">`;
            for (const opt of options) {
                mcqHtml += `<button class="mcq-option-btn" data-answer="${opt.id}">
                    <span class="mcq-option-id">${opt.id}</span>
                    <span class="mcq-option-text">${opt.text}</span>
                </button>`;
            }
            mcqHtml += `</div></div>`;
        }
    }

    // Format paragraph content
    const contentDiv = document.createElement('div');
    contentDiv.innerHTML = displayText.replace(/\n/g, '<br>') + mcqHtml;

    messageDiv.appendChild(metaSpan);
    messageDiv.appendChild(contentDiv);
    container.appendChild(messageDiv);

    // Add event listeners to MCQ buttons if they exist
    if (mcqMatch && mcqHtml !== '') {
        const btns = messageDiv.querySelectorAll('.mcq-option-btn');
        btns.forEach(btn => {
            btn.addEventListener('click', () => {
                const answer = btn.getAttribute('data-answer');

                // Disable all buttons in this message after answering
                btns.forEach(b => {
                    b.disabled = true;
                    b.classList.add('disabled');
                });
                btn.classList.add('selected');

                // Append student message and submit
                appendChatMessage("Student", `I choose option ${answer}`, "user");
                submitWorkspace(`My answer is ${answer}`);
            });
        });
    }

    // Smooth scroll chat timeline to base
    container.scrollTop = container.scrollHeight;
}

function loadConversationHistory() {
    const activeTopic = taskSelectEl ? taskSelectEl.value : "";

    if (currentMode === 'concept_learning') {
        if (!conceptChatMessagesEl) return;
        conceptChatMessagesEl.innerHTML = "";

        if (taskSelectEl) {
            taskSelectEl.disabled = false;
        }

        if (!activeTopic) {
            // Hide the topic selector wrapper and the editor panel because no topic is chosen yet
            hideCodeEditor();
            if (toggleEditorBtn) {
                toggleEditorBtn.style.display = "none";
            }
            if (topicSelectorWrapper) {
                topicSelectorWrapper.style.display = "none";
            }

            // Render custom interactive welcome screen
            const welcomeDiv = document.createElement('div');
            welcomeDiv.className = 'chat-message coach welcome-screen';
            welcomeDiv.innerHTML = `
                <span class="message-meta">Concept Coach</span>
                <h3>Welcome to your Socratic Coding Journey! 🚀</h3>
                <p>I am your Socratic AI Coach. Let's explore coding step-by-step with real-world analogies, scaffolded hints, and focus-aware check-ins.</p>
                <p style="margin-top: 1rem; font-weight: 600; color: var(--text-primary);">Select a topic to start:</p>
                <div class="topic-options-grid">
                    <button class="topic-opt-btn" data-topic="variables">📦 Variables</button>
                    <button class="topic-opt-btn" data-topic="if_else">🔀 If Else</button>
                    <button class="topic-opt-btn" data-topic="loops">🔄 Loops</button>
                    <button class="topic-opt-btn" data-topic="functions">🧩 Functions</button>
                    <button class="topic-opt-btn" data-topic="arrays">📊 Arrays</button>
                    <button class="topic-opt-btn" data-topic="oop">🏛️ OOP (Classes)</button>
                    <button class="topic-opt-btn" data-topic="recursion">🪆 Recursion</button>
                </div>
            `;
            conceptChatMessagesEl.appendChild(welcomeDiv);

            // Disable editor input fields since no active topic is chosen yet
            if (chatInputEl) {
                chatInputEl.placeholder = "Select a topic to start Socratic coaching...";
                chatInputEl.disabled = true;
            }
            if (codeEditorEl) {
                codeEditorEl.disabled = true;
            }
            if (submitCodeBtn) {
                submitCodeBtn.disabled = true;
            }

            // Add click listeners to option buttons
            const buttons = welcomeDiv.querySelectorAll('.topic-opt-btn');
            buttons.forEach(btn => {
                btn.addEventListener('click', () => {
                    const selectedTopic = btn.getAttribute('data-topic');
                    if (taskSelectEl) {
                        taskSelectEl.value = selectedTopic;
                        taskSelectEl.dispatchEvent(new Event('change'));
                    }
                });
            });
            return;
        }

        // Active topic selected: display topic selector and enable input elements
        if (topicSelectorWrapper) {
            topicSelectorWrapper.style.display = "flex";
        }
        if (chatInputEl) {
            chatInputEl.placeholder = "Type your response to the coach...";
            chatInputEl.disabled = false;
        }
        if (codeEditorEl) {
            codeEditorEl.disabled = false;
        }
        if (submitCodeBtn) {
            submitCodeBtn.disabled = false;
        }

        // Topic selected! Show the code editor.
        showCodeEditor();

        const history = topicConversations[activeTopic] || [];
        if (history.length === 0) {
            // First time loading this topic! Initialize with Socratic intro.
            drawMessageToContainer(
                conceptChatMessagesEl,
                "Concept Coach",
                "Loading concept overview from Socratic Coach...",
                "coach typing-indicator"
            );
            submitWorkspace(""); // Empty student response triggers initial summary
        } else {
            // Render existing history
            history.forEach(msg => {
                drawMessageToContainer(conceptChatMessagesEl, msg.sender, msg.text, msg.type);
            });
        }
    } else {
        if (!openChatMessagesEl) return;
        openChatMessagesEl.innerHTML = "";

        // Hide the topic selector completely in Open Chat Mode
        if (topicSelectorWrapper) {
            topicSelectorWrapper.style.display = "none";
        }
        if (taskSelectEl) {
            taskSelectEl.disabled = true;
        }

        // Enable input elements for Open Chat
        if (chatInputEl) {
            chatInputEl.placeholder = "Ask me any programming question...";
            chatInputEl.disabled = false;
        }
        if (codeEditorEl) {
            codeEditorEl.disabled = false;
        }
        if (submitCodeBtn) {
            submitCodeBtn.disabled = false;
        }

        const history = openChatConversation || [];
        if (history.length === 0) {
            // Start Open Chat with editor hidden by default, but toggle editor button is enabled
            hideCodeEditor();

            // Render custom Open Chat welcome screen
            const welcomeDiv = document.createElement('div');
            welcomeDiv.className = 'chat-message coach welcome-screen open-welcome';
            welcomeDiv.innerHTML = `
                <span class="message-meta">Open Coach</span>
                <h3>Go ahead ask whats in your mind</h3>
                <p>clear your coding doubt</p>
            `;
            openChatMessagesEl.appendChild(welcomeDiv);
        } else {
            history.forEach(msg => {
                drawMessageToContainer(openChatMessagesEl, msg.sender, msg.text, msg.type);
            });
        }
    }
}


// 3. API Submissions & Socratic Pipeline


/**
 * Sends code, telemetry, and message history payload to the FastAPI submit endpoint
 * @param {string} studentResponse - Text entered in the Socratic chat dialogue box
 */
async function submitWorkspace(studentResponse = "") {
    const code = codeEditorEl ? codeEditorEl.value : "";
    const initiatingMode = currentMode;
    const initiatingTopic = taskSelectEl ? taskSelectEl.value : "";
    const problemId = initiatingMode === "concept_learning" ? initiatingTopic : "open_chat";

    // Safety check: if concept learning mode but no topic is selected yet, do not query
    if (initiatingMode === "concept_learning" && !initiatingTopic) {
        return;
    }

    // Disable submit interactions during call loading
    if (submitCodeBtn) submitCodeBtn.disabled = true;
    if (sendChatBtn) sendChatBtn.disabled = true;

    // Display Socratic typing indicator mock bubble if none exists
    const activeContainer = initiatingMode === 'concept_learning' ? conceptChatMessagesEl : openChatMessagesEl;
    let typingBubbles = activeContainer ? activeContainer.getElementsByClassName('typing-indicator') : [];
    if (typingBubbles.length === 0) {
        appendChatMessage("Socratic Coach", "Thinking...", "coach typing-indicator", initiatingMode);
        typingBubbles = activeContainer ? activeContainer.getElementsByClassName('typing-indicator') : [];
    }

    try {
        const response = await fetch(API_URL, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                code: code,
                problem_id: problemId,
                blur_count: blurCount,
                student_response: studentResponse,
                learning_mode: initiatingMode,
                active_topic: initiatingTopic
            })
        });

        const currentActiveTopic = taskSelectEl ? taskSelectEl.value : "";
        const isContextMatch = currentMode === initiatingMode && (initiatingMode !== 'concept_learning' || currentActiveTopic === initiatingTopic);

        // Remove typing indicator bubble ONLY if we are still on the initiating context
        if (isContextMatch && typingBubbles.length > 0) {
            typingBubbles[0].remove();
        }

        if (!response.ok) {
            throw new Error(`Server returned HTTP status ${response.status}`);
        }

        const data = await response.json();

        // Map guidance category to layout card classes
        let messageClass = 'coach';
        let senderName = initiatingMode === 'concept_learning' ? 'Concept Coach' : 'Socratic Coach';

        if (data.guidance_type === 'FOCUS_NUDGE') {
            messageClass = 'nudge';
            senderName = 'Focus Coach';
        } else if (data.guidance_type === 'DEBUGGING_GUIDANCE') {
            messageClass = 'ast-alert';
            senderName = 'Debugging Assistant';
        }

        // Save response directly to the initiating topic's conversation history array (not the current/modified one)
        const messageObj = { sender: senderName, text: data.guidance, type: messageClass };
        if (initiatingMode === 'concept_learning') {
            if (topicConversations[initiatingTopic]) {
                topicConversations[initiatingTopic].push(messageObj);
            }
        } else {
            openChatConversation.push(messageObj);
        }

        // Reset local telemetry tracking counts to offer ADHD learners a fresh start
        blurCount = 0;
        updateAttentionUI();

        // Render response feedback guidance ONLY if the user is still on the same tab and topic!
        if (isContextMatch) {
            drawMessageToContainer(activeContainer, senderName, data.guidance, messageClass);
        }

    } catch (error) {
        console.error('[Network Error]', error);

        const fallbackText = "I couldn't reach the backend server, but let's keep working! " +
            "Look at the problem statement again. What are the key variables we need to keep track of?";
        const messageObj = { sender: "Socratic Coach (Offline)", text: fallbackText, type: "coach" };

        if (initiatingMode === 'concept_learning') {
            if (topicConversations[initiatingTopic]) {
                topicConversations[initiatingTopic].push(messageObj);
            }
        } else {
            openChatConversation.push(messageObj);
        }

        const currentActiveTopic = taskSelectEl ? taskSelectEl.value : "";
        const isContextMatch = currentMode === initiatingMode && (initiatingMode !== 'concept_learning' || currentActiveTopic === initiatingTopic);

        if (isContextMatch) {
            if (typingBubbles.length > 0) {
                typingBubbles[0].remove();
            }
            drawMessageToContainer(activeContainer, "Socratic Coach (Offline)", fallbackText, "coach");
        }
    } finally {
        // Re-enable actions only if no other loader is overriding it or just re-enable to keep UI interactive
        if (submitCodeBtn) submitCodeBtn.disabled = false;
        if (sendChatBtn) sendChatBtn.disabled = false;
    }
}


// 4. Action Event Handlers


// Handle submit code panel click action
if (submitCodeBtn) {
    submitCodeBtn.addEventListener('click', () => {
        const isConceptMode = currentMode === 'concept_learning';
        if (isConceptMode) {
            const problemName = taskSelectEl ? taskSelectEl.options[taskSelectEl.selectedIndex].text : "Code";
            appendChatMessage("Student", `Submitted code for: ${problemName}`, "user");
        } else {
            appendChatMessage("Student", `Submitted code for open chat review`, "user");
        }

        submitWorkspace("");
    });
}

// Handle dialogue send chat trigger function
function handleSendChat() {
    if (!chatInputEl) return;
    const chatText = chatInputEl.value.trim();
    if (!chatText) return;

    // Append student reply message bubble
    appendChatMessage("Student", chatText, "user");

    // Clear dialogue input text bar
    chatInputEl.value = "";

    // Submit conversation message to backend Socratic loop
    submitWorkspace(chatText);
}

if (sendChatBtn) {
    sendChatBtn.addEventListener('click', handleSendChat);
}

if (chatInputEl) {
    chatInputEl.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            handleSendChat();
        }
    });
}

// Wire the onboarding topic selectors (Card 1)
const onboardingTopicButtons = document.querySelectorAll('#onboarding-container .topic-opt-btn');
onboardingTopicButtons.forEach(btn => {
    btn.addEventListener('click', () => {
        const selectedTopic = btn.getAttribute('data-topic');
        currentMode = "concept_learning";

        if (taskSelectEl) {
            taskSelectEl.value = selectedTopic;
        }

        // Show Workspace / Hide Onboarding
        if (onboardingContainer) onboardingContainer.style.display = 'none';
        if (mainWorkspace) mainWorkspace.style.display = 'grid';
        if (homeBtn) homeBtn.style.display = 'flex';

        // Ensure correct chat panel visibility
        if (conceptChatMessagesEl) conceptChatMessagesEl.style.display = "flex";
        if (openChatMessagesEl) openChatMessagesEl.style.display = "none";

        if (chatHeaderTextEl) chatHeaderTextEl.textContent = "Concept Socratic Coach";

        // Automatically show code editor on topic selection
        showCodeEditor();

        loadConversationHistory();
        console.log(`[Onboarding] Started Concept learning for: ${selectedTopic}`);
    });
});

// Wire the start open chat button (Card 2)
if (startOpenChatBtn) {
    startOpenChatBtn.addEventListener('click', () => {
        currentMode = "open_chat";

        // Show Workspace / Hide Onboarding
        if (onboardingContainer) onboardingContainer.style.display = 'none';
        if (mainWorkspace) mainWorkspace.style.display = 'grid';
        if (homeBtn) homeBtn.style.display = 'flex';

        // Ensure correct chat panel visibility
        if (conceptChatMessagesEl) conceptChatMessagesEl.style.display = "none";
        if (openChatMessagesEl) openChatMessagesEl.style.display = "flex";

        if (chatHeaderTextEl) chatHeaderTextEl.textContent = "Open Socratic Coach";

        // Hide code editor initially for Open Chat
        hideCodeEditor();

        loadConversationHistory();
        console.log('[Onboarding] Started Open Programming Chat.');
    });
};

// Wire the Home button (Change Mode)
if (homeBtn) {
    homeBtn.addEventListener('click', () => {
        // Show Onboarding / Hide Workspace
        if (onboardingContainer) onboardingContainer.style.display = 'flex';
        if (mainWorkspace) mainWorkspace.style.display = 'none';
        if (homeBtn) homeBtn.style.display = 'none';
        if (toggleEditorBtn) toggleEditorBtn.style.display = 'none';

        // Reset selected topic
        if (taskSelectEl) taskSelectEl.value = "";

        console.log('[Navigation] Returned to mode onboarding.');
    });
}

// Wire the Toggle Editor button
if (toggleEditorBtn) {
    toggleEditorBtn.addEventListener('click', () => {
        toggleCodeEditor();
    });
}

// Topic dropdown change event handler (inside code editor header)
if (taskSelectEl) {
    taskSelectEl.addEventListener('change', () => {
        loadConversationHistory();
    });
}

// Clear all backend histories on startup to ensure fresh sync
fetch(API_URL.replace('/submit', '/clear_all'), { method: 'POST' })
    .then(r => console.log('[App] Backend chat history cache cleared.'))
    .catch(e => console.error('[App] Failed to clear backend cache:', e));

// Initialize workspace load layout indicators
updateAttentionUI();
// Ensure editor is hidden on startup since we are on onboarding landing screen
hideCodeEditor();
if (toggleEditorBtn) {
    toggleEditorBtn.style.display = 'none';
}
console.log('[App] Workspace interaction script fully loaded.');
