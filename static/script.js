document.addEventListener('DOMContentLoaded', function() {
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(function(alert) {
        setTimeout(function() { 
            alert.style.transition = 'opacity 0.5s';
            alert.style.opacity = '0';
            setTimeout(function() {
                alert.remove();
            }, 500);
        }, 5000);
    });

    const currencyInputs = document.querySelectorAll('input[type="number"]');
    currencyInputs.forEach(function(input) {
        input.addEventListener('blur', function() {
            if (this.value) {
                this.value = parseFloat(this.value).toFixed(2);
            }
        });
    });

    const dateInputs = document.querySelectorAll('input[type="date"]');
    dateInputs.forEach(function(input) {
        if (!input.value) {
            const today = new Date().toISOString().split('T')[0];
            input.value = today;
        }
    });
});

// ============ CHATBOT CODE ============

let chatbotOpen = false;

function toggleChatbot() {
    const container = document.getElementById('chatbotContainer');
    const btn = document.querySelector('.chatbot-btn');
    chatbotOpen = !chatbotOpen;
    if (chatbotOpen) {
        container.classList.add('active');
        btn.style.display = 'none';
    } else {
        container.classList.remove('active');
        btn.style.display = 'flex';
    }
}

async function sendMessage() {
    const input = document.getElementById('chatbotInput');
    const message = input.value.trim();
    if (message) {
        addUserMessage(message);
        input.value = '';
        showTypingIndicator();
        try {
            const response = await fetch('/chatbot/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCookie('csrftoken')
                },
                body: JSON.stringify({ message: message })
            });
            const data = await response.json();
            removeTypingIndicator();
            addBotMessage(data.reply);
        } catch (error) {
            removeTypingIndicator();
            addBotMessage('Sorry, something went wrong. Please try again!');
        }
    }
}

async function askQuestion(question) {
    addUserMessage(question);
    showTypingIndicator();
    try {
        const response = await fetch('/chatbot/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCookie('csrftoken')
            },
            body: JSON.stringify({ message: question })
        });
        const data = await response.json();
        removeTypingIndicator();
        addBotMessage(data.reply);
    } catch (error) {
        removeTypingIndicator();
        addBotMessage('Sorry, something went wrong. Please try again!');
    }
}

function handleKeyPress(event) {
    if (event.key === 'Enter') sendMessage();
}

function addUserMessage(message) {
    const messagesDiv = document.getElementById('chatbotMessages');
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message user-message';
    messageDiv.innerHTML = `<div class="message-content">${message}</div>`;
    messagesDiv.appendChild(messageDiv);
    scrollToBottom();
}

function addBotMessage(message) {
    const messagesDiv = document.getElementById('chatbotMessages');
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message bot-message';
    messageDiv.innerHTML = `<div class="message-content">${message}</div>`;
    messagesDiv.appendChild(messageDiv);
    scrollToBottom();
}

function showTypingIndicator() {
    const messagesDiv = document.getElementById('chatbotMessages');
    const indicator = document.createElement('div');
    indicator.className = 'message bot-message';
    indicator.id = 'typingIndicator';
    indicator.innerHTML = `
        <div class="typing-indicator">
            <span></span>
            <span></span>
            <span></span>
        </div>
    `;
    messagesDiv.appendChild(indicator);
    scrollToBottom();
}

function removeTypingIndicator() {
    const indicator = document.getElementById('typingIndicator');
    if (indicator) indicator.remove();
}

function scrollToBottom() {
    const messagesDiv = document.getElementById('chatbotMessages');
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        document.cookie.split(';').forEach(cookie => {
            cookie = cookie.trim();
            if (cookie.startsWith(name + '=')) {
                cookieValue = decodeURIComponent(cookie.split('=')[1]);
            }
        });
    }
    return cookieValue;
}
// ============ SOUND ALERTS ============

function playAlertSound(type) {
    const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const oscillator = audioCtx.createOscillator();
    const gainNode = audioCtx.createGain();

    oscillator.connect(gainNode);
    gainNode.connect(audioCtx.destination);

    if (type === 'overdue') {
        // Urgent beeping sound for overdue bills
        oscillator.frequency.setValueAtTime(880, audioCtx.currentTime);
        oscillator.frequency.setValueAtTime(440, audioCtx.currentTime + 0.2);
        oscillator.frequency.setValueAtTime(880, audioCtx.currentTime + 0.4);
        gainNode.gain.setValueAtTime(0.3, audioCtx.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + 0.6);
        oscillator.start(audioCtx.currentTime);
        oscillator.stop(audioCtx.currentTime + 0.6);
    } else if (type === 'budget') {
        // Warning sound for budget exceeded
        oscillator.frequency.setValueAtTime(300, audioCtx.currentTime);
        oscillator.frequency.setValueAtTime(200, audioCtx.currentTime + 0.3);
        gainNode.gain.setValueAtTime(0.3, audioCtx.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + 0.5);
        oscillator.start(audioCtx.currentTime);
        oscillator.stop(audioCtx.currentTime + 0.5);
    } else if (type === 'success') {
        // Pleasant sound for paid bills
        oscillator.frequency.setValueAtTime(440, audioCtx.currentTime);
        oscillator.frequency.setValueAtTime(660, audioCtx.currentTime + 0.15);
        oscillator.frequency.setValueAtTime(880, audioCtx.currentTime + 0.3);
        gainNode.gain.setValueAtTime(0.2, audioCtx.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + 0.5);
        oscillator.start(audioCtx.currentTime);
        oscillator.stop(audioCtx.currentTime + 0.5);
    }
}

function checkAlerts() {
    // Check for overdue bills
    const overdueBadges = document.querySelectorAll('.badge.bg-danger');
    overdueBadges.forEach(badge => {
        if (badge.textContent.includes('Overdue')) {
            playAlertSound('overdue');
        }
    });

    // Check for exceeded budgets
    const progressBars = document.querySelectorAll('.progress-bar.bg-danger');
    if (progressBars.length > 0) {
        setTimeout(() => playAlertSound('budget'), 800);
    }
}

// Run alerts when page loads
document.addEventListener('DOMContentLoaded', function() {
    setTimeout(checkAlerts, 1000);
});