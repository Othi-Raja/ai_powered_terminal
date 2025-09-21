class Terminal {
    constructor() {
        this.socket = io();
        this.commandHistory = [];
        this.historyIndex = -1;
        this.currentSuggestions = [];
        this.aiMode = false;
        this.currentDirectory = '~';
        this.initializeElements();
        this.bindEvents();
        this.loadHistory();
        this.startSystemMonitoring();
        this.displayWelcomeMessage();
    }
    initializeElements() {
        this.terminalOutput = document.getElementById('terminal-output');
        this.commandInput = document.getElementById('command-input');
        this.promptSpan = document.getElementById('prompt');
        this.historyList = document.getElementById('history-list');
        this.suggestionsList = document.getElementById('suggestions-list');
        this.aiToggle = document.getElementById('ai-toggle');
        this.statusElements = {
            cpu: document.getElementById('cpu-status'),
            memory: document.getElementById('memory-status'),
            processes: document.getElementById('process-status')
        };
    }
    bindEvents() {
        // Command input events
        this.commandInput.addEventListener('keydown', this.handleKeyDown.bind(this));
        this.commandInput.addEventListener('input', this.handleInput.bind(this));
        // AI toggle
        this.aiToggle.addEventListener('click', this.toggleAIMode.bind(this));
        // Socket events
        this.socket.on('command_result', this.handleCommandResult.bind(this));
        this.socket.on('command_history', this.updateHistory.bind(this));
        this.socket.on('command_suggestions', this.updateSuggestions.bind(this));
        // History item clicks
        this.historyList.addEventListener('click', this.handleHistoryClick.bind(this));
        // Suggestion item clicks
        this.suggestionsList.addEventListener('click', this.handleSuggestionClick.bind(this));
        // Window controls
        document.querySelector('.close').addEventListener('click', () => {
            if (confirm('Close terminal?')) {
                window.close();
            }
        });
        document.querySelector('.minimize').addEventListener('click', () => {
            document.body.style.transform = 'scale(0.1)';
            document.body.style.opacity = '0.1';
            setTimeout(() => {
                document.body.style.transform = 'scale(1)';
                document.body.style.opacity = '1';
            }, 1000);
        });
        document.querySelector('.maximize').addEventListener('click', () => {
            if (document.fullscreenElement) {
                document.exitFullscreen();
            } else {
                document.documentElement.requestFullscreen();
            }
        });
    }
    handleKeyDown(event) {
        switch (event.key) {
            case 'Enter':
                event.preventDefault();
                this.executeCommand();
                break;
            case 'ArrowUp':
                event.preventDefault();
                this.navigateHistory(-1);
                break;
            case 'ArrowDown':
                event.preventDefault();
                this.navigateHistory(1);
                break;
            case 'Tab':
                event.preventDefault();
                this.autocomplete();
                break;
            case 'Escape':
                this.commandInput.value = '';
                this.clearSuggestions();
                break;
        }
    }
    handleInput() {
        const command = this.commandInput.value;
        if (command.length > 0) {
            this.getSuggestions(command);
        } else {
            this.clearSuggestions();
        }
    }
    executeCommand() {
        const command = this.commandInput.value.trim();
        if (!command) return;
        // Add to local history immediately
        this.commandHistory.unshift(command);
        this.historyIndex = -1;
        // Display command in terminal
        this.addToTerminal(`${this.getCurrentPrompt()} ${command}`, 'command-input');
        // Clear input
        this.commandInput.value = '';
        this.clearSuggestions();
        // Show loading
        this.addToTerminal('Processing...', 'loading');
        // Send to server
        this.socket.emit('execute_command', { command: command });
    }
    handleCommandResult(data) {
        // Remove loading message
        const loadingElements = this.terminalOutput.querySelectorAll('.loading');
        loadingElements.forEach(el => el.remove());
        if (data.output === 'CLEAR_SCREEN') {
            this.clearScreen();
            return;
        }
        if (data.output === 'EXIT_TERMINAL') {
            this.addToTerminal('Terminal session ended.', 'command-output');
            this.commandInput.disabled = true;
            return;
        }
        // Handle AI interpretation
        if (data.ai_interpreted) {
            this.addToTerminal(`AI: "${data.original_command}" → ${data.interpreted_command}`, 'ai-interpretation');
        }
        // Display output
        if (data.output) {
            const className = data.error ? 'command-error' : 'command-output';
            this.addToTerminal(data.output, className);
        }
        // Update directory from pwd if cd was used
        if (data.output && data.output.startsWith('Changed directory to:')) {
            this.currentDirectory = data.output.split(': ')[1];
            this.updatePrompt();
        }
        // Scroll to bottom
        this.scrollToBottom();
    }
    addToTerminal(text, className = '') {
        const div = document.createElement('div');
        div.className = `command-line ${className}`;
        div.textContent = text;
        this.terminalOutput.appendChild(div);
        // Limit terminal output to prevent memory issues
        const maxLines = 1000;
        while (this.terminalOutput.children.length > maxLines) {
            this.terminalOutput.removeChild(this.terminalOutput.firstChild);
        }
    }
    scrollToBottom() {
        this.terminalOutput.scrollTop = this.terminalOutput.scrollHeight;
    }
    navigateHistory(direction) {
        if (this.commandHistory.length === 0) return;
        this.historyIndex += direction;
        if (this.historyIndex < 0) {
            this.historyIndex = -1;
            this.commandInput.value = '';
        } else if (this.historyIndex >= this.commandHistory.length) {
            this.historyIndex = this.commandHistory.length - 1;
        }
        if (this.historyIndex >= 0) {
            this.commandInput.value = this.commandHistory[this.historyIndex];
        }
    }
    autocomplete() {
        if (this.currentSuggestions.length > 0) {
            this.commandInput.value = this.currentSuggestions[0];
            this.clearSuggestions();
        }
    }
    getSuggestions(command) {
        this.socket.emit('get_suggestions', { command: command });
    }
    updateSuggestions(data) {
        this.currentSuggestions = data.suggestions;
        this.suggestionsList.innerHTML = '';
        data.suggestions.forEach(suggestion => {
            const div = document.createElement('div');
            div.className = 'suggestion-item';
            div.textContent = suggestion;
            this.suggestionsList.appendChild(div);
        });
    }
    clearSuggestions() {
        this.suggestionsList.innerHTML = '';
        this.currentSuggestions = [];
    }
    handleSuggestionClick(event) {
        if (event.target.classList.contains('suggestion-item')) {
            this.commandInput.value = event.target.textContent;
            this.commandInput.focus();
            this.clearSuggestions();
        }
    }
    loadHistory() {
        this.socket.emit('get_history');
    }
    updateHistory(data) {
        this.commandHistory = data.history;
        this.historyList.innerHTML = '';
        data.history.slice(-20).reverse().forEach(command => {
            const div = document.createElement('div');
            div.className = 'history-item';
            div.textContent = command;
            this.historyList.appendChild(div);
        });
    }
    handleHistoryClick(event) {
        if (event.target.classList.contains('history-item')) {
            this.commandInput.value = event.target.textContent;
            this.commandInput.focus();
        }
    }
    toggleAIMode() {
        this.aiMode = !this.aiMode;
        this.aiToggle.textContent = this.aiMode ? 'AI: ON' : 'AI: OFF';
        this.aiToggle.classList.toggle('active', this.aiMode);
        const placeholder = this.aiMode 
            ? 'Type natural language commands (e.g., "create a folder called test")...'
            : 'Type commands...';
        this.commandInput.placeholder = placeholder;
    }
    getCurrentPrompt() {
        const user = 'user';
        const host = 'terminal';
        const dir = this.currentDirectory.replace(process.env.HOME || '', '~');
        return `${user}@${host}:${dir}`;
    }
}
