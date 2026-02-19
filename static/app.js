// Offenes Leuchten v5.0 - Frontend Logic

const chatContainer = document.getElementById('chat-container');
const messageInput = document.getElementById('message-input');
const sendBtn = document.getElementById('send-btn');
const clearBtn = document.getElementById('clear-btn');
const providerSelect = document.getElementById('provider-select');
const typingIndicator = document.getElementById('typing-indicator');
const statsBar = document.getElementById('stats-bar');

// State
let currentProvider = 'auto';
let messageCount = 0;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    loadProviders();
    updateStats();
    
    // Auto-resize textarea
    messageInput.addEventListener('input', () => {
        messageInput.style.height = 'auto';
        messageInput.style.height = messageInput.scrollHeight + 'px';
    });
    
    // Send on Enter (Shift+Enter for new line)
    messageInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
    
    // Event listeners
    sendBtn.addEventListener('click', sendMessage);
    clearBtn.addEventListener('click', clearChat);
    providerSelect.addEventListener('change', (e) => {
        currentProvider = e.target.value;
        addSystemMessage(`Provider gewechselt zu: ${e.target.options[e.target.selectedIndex].text}`);
    });
});

// Load available providers
async function loadProviders() {
    try {
        const response = await fetch('/api/providers');
        const providers = await response.json();
        
        providerSelect.innerHTML = '<option value="auto">Auto-Wahl</option>';
        
        for (const [key, provider] of Object.entries(providers)) {
            if (provider.available) {
                const option = document.createElement('option');
                option.value = key;
                option.textContent = `${provider.name} (${provider.model})`;
                providerSelect.appendChild(option);
            }
        }
    } catch (error) {
        console.error('Failed to load providers:', error);
    }
}

// Update stats
async function updateStats() {
    try {
        const response = await fetch('/api/stats');
        const stats = await response.json();
        
        document.getElementById('provider-status').textContent = `Provider: ${stats.provider.toUpperCase()}`;
        document.getElementById('skills-count').textContent = `Skills: ${stats.skills}`;
        document.getElementById('message-count').textContent = `Nachrichten: ${messageCount}`;
    } catch (error) {
        console.error('Failed to update stats:', error);
    }
    
    // Update every 5 seconds
    setTimeout(updateStats, 5000);
}

// Send message
async function sendMessage() {
    const message = messageInput.value.trim();
    
    if (!message) return;
    
    // Add user message
    addMessage(message, 'user');
    messageCount++;
    
    // Clear input
    messageInput.value = '';
    messageInput.style.height = 'auto';
    
    // Disable input
    messageInput.disabled = true;
    sendBtn.disabled = true;
    
    // Show typing indicator
    typingIndicator.style.display = 'flex';
    scrollToBottom();
    
    try {
        // Send to API
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                message: message,
                provider: currentProvider
            })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'API Fehler');
        }
        
        const data = await response.json();
        
        // Hide typing indicator
        typingIndicator.style.display = 'none';
        
        // Add bot response
        addMessage(
            data.response,
            'bot',
            {
                intent: data.intent,
                thought: data.thought,
                skill: data.skill,
                provider: data.provider
            }
        );
        messageCount++;
        
        // Update stats
        updateStats();
        
    } catch (error) {
        console.error('Error sending message:', error);
        typingIndicator.style.display = 'none';
        addErrorMessage(error.message);
    } finally {
        // Re-enable input
        messageInput.disabled = false;
        sendBtn.disabled = false;
        messageInput.focus();
    }
}

// Add message to chat
function addMessage(text, type, meta = {}) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}-message`;
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    
    if (type === 'bot') {
        contentDiv.innerHTML = `<strong>Ilija:</strong><br>${escapeHtml(text)}`;
    } else {
        contentDiv.textContent = text;
    }
    
    messageDiv.appendChild(contentDiv);
    
    // Add metadata
    if (meta.intent || meta.thought || meta.skill) {
        const metaDiv = document.createElement('div');
        metaDiv.className = 'message-meta';
        
        if (meta.intent) {
            const intentBadge = document.createElement('span');
            intentBadge.className = 'intent-badge';
            intentBadge.textContent = meta.intent;
            metaDiv.appendChild(intentBadge);
        }
        
        if (meta.skill) {
            const skillBadge = document.createElement('span');
            skillBadge.className = 'skill-badge';
            skillBadge.textContent = `🔧 ${meta.skill}`;
            metaDiv.appendChild(skillBadge);
        }
        
        if (meta.thought) {
            const thoughtSpan = document.createElement('span');
            thoughtSpan.className = 'thought-text';
            thoughtSpan.textContent = `💭 ${meta.thought}`;
            metaDiv.appendChild(thoughtSpan);
        }
        
        messageDiv.appendChild(metaDiv);
    }
    
    chatContainer.appendChild(messageDiv);
    scrollToBottom();
}

// Add system message
function addSystemMessage(text) {
    const messageDiv = document.createElement('div');
    messageDiv.style.textAlign = 'center';
    messageDiv.style.padding = '10px';
    messageDiv.style.color = '#718096';
    messageDiv.style.fontSize = '13px';
    messageDiv.textContent = text;
    
    chatContainer.appendChild(messageDiv);
    scrollToBottom();
}

// Add error message
function addErrorMessage(text) {
    const errorDiv = document.createElement('div');
    errorDiv.className = 'error-message';
    errorDiv.textContent = `❌ Fehler: ${text}`;
    
    chatContainer.appendChild(errorDiv);
    scrollToBottom();
}

// Clear chat
async function clearChat() {
    if (!confirm('Chat-Verlauf wirklich löschen?')) {
        return;
    }
    
    try {
        await fetch('/api/clear', { method: 'POST' });
        
        // Clear UI
        chatContainer.innerHTML = '';
        messageCount = 0;
        
        // Add welcome message
        addMessage(
            'Chat gelöscht. Wie kann ich dir helfen?',
            'bot',
            { intent: 'SYSTEM' }
        );
        
        updateStats();
    } catch (error) {
        console.error('Failed to clear chat:', error);
        addErrorMessage('Fehler beim Löschen');
    }
}

// Scroll to bottom
function scrollToBottom() {
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

// Escape HTML
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
