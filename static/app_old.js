// Advanced API interactions and utilities for Meeting Insights App

class MeetingInsightsAPI {
    constructor() {
        this.baseURL = '';
        this.cache = new Map();
        this.debounceTimers = new Map();
    }

    // Debounced API calls
    debounce(key, func, delay = 300) {
        if (this.debounceTimers.has(key)) {
            clearTimeout(this.debounceTimers.get(key));
        }
        
        return new Promise((resolve, reject) => {
            const timer = setTimeout(async () => {
                try {
                    const result = await func();
                    resolve(result);
                } catch (error) {
                    reject(error);
                } finally {
                    this.debounceTimers.delete(key);
                }
            }, delay);
            
            this.debounceTimers.set(key, timer);
        });
    }

    // Enhanced API call with caching
    async cachedApiCall(endpoint, options = {}, cacheKey = null, cacheDuration = 5 * 60 * 1000) {
        const key = cacheKey || `${endpoint}_${JSON.stringify(options)}`;
        
        // Check cache first
        if (this.cache.has(key)) {
            const cached = this.cache.get(key);
            if (Date.now() - cached.timestamp < cacheDuration) {
                return cached.data;
            }
        }

        // Make API call
        const data = await apiCall(endpoint, options);
        
        // Cache the result
        this.cache.set(key, {
            data,
            timestamp: Date.now()
        });

        return data;
    }

    // Clear cache
    clearCache(pattern = null) {
        if (pattern) {
            for (const [key] of this.cache) {
                if (key.includes(pattern)) {
                    this.cache.delete(key);
                }
            }
        } else {
            this.cache.clear();
        }
    }

    // Batch API calls
    async batchCall(calls) {
        return Promise.allSettled(calls.map(call => 
            typeof call === 'function' ? call() : apiCall(call.endpoint, call.options)
        ));
    }

    // Upload with progress
    async uploadWithProgress(endpoint, file, onProgress = null) {
        return new Promise((resolve, reject) => {
            const xhr = new XMLHttpRequest();
            const formData = new FormData();
            formData.append('file', file);

            if (onProgress) {
                xhr.upload.addEventListener('progress', (e) => {
                    if (e.lengthComputable) {
                        const percentComplete = (e.loaded / e.total) * 100;
                        onProgress(percentComplete);
                    }
                });
            }

            xhr.addEventListener('load', () => {
                if (xhr.status >= 200 && xhr.status < 300) {
                    try {
                        const response = JSON.parse(xhr.responseText);
                        resolve(response);
                    } catch (error) {
                        resolve(xhr.responseText);
                    }
                } else {
                    reject(new Error(`HTTP ${xhr.status}: ${xhr.statusText}`));
                }
            });

            xhr.addEventListener('error', () => {
                reject(new Error('Network error occurred'));
            });

            xhr.open('POST', endpoint);
            xhr.withCredentials = true;
            xhr.send(formData);
        });
    }
}

// Initialize API instance
const api = new MeetingInsightsAPI();

// Enhanced UI utilities
class UIUtils {
    // Smooth scroll to element
    static scrollTo(element, offset = 0) {
        const targetElement = typeof element === 'string' 
            ? document.querySelector(element) 
            : element;
            
        if (targetElement) {
            const elementPosition = targetElement.getBoundingClientRect().top + window.pageYOffset;
            const offsetPosition = elementPosition - offset;

            window.scrollTo({
                top: offsetPosition,
                behavior: 'smooth'
            });
        }
    }

    // Animate counter
    static animateCounter(element, start, end, duration = 1000) {
        const range = end - start;
        const minTimer = 50;
        const stepTime = Math.abs(Math.floor(duration / range)) || minTimer;

        const startTime = Date.now();
        const endTime = startTime + duration;

        const timer = setInterval(() => {
            const now = Date.now();
            const remaining = Math.max((endTime - now) / duration, 0);
            const value = Math.round(end - (remaining * range));
            
            element.textContent = value;
            
            if (value === end || now >= endTime) {
                clearInterval(timer);
                element.textContent = end;
            }
        }, stepTime);
    }

    // Create progress bar
    static createProgressBar(container, initialProgress = 0) {
        const progressBar = document.createElement('div');
        progressBar.style.cssText = `
            width: 100%;
            height: 6px;
            background-color: var(--border-color);
            border-radius: 3px;
            overflow: hidden;
            margin: 0.5rem 0;
        `;

        const progressFill = document.createElement('div');
        progressFill.style.cssText = `
            height: 100%;
            background: var(--accent-gradient);
            width: ${initialProgress}%;
            transition: width 0.3s ease;
            border-radius: 3px;
        `;

        progressBar.appendChild(progressFill);
        container.appendChild(progressBar);

        return {
            setProgress: (percent) => {
                progressFill.style.width = Math.min(100, Math.max(0, percent)) + '%';
            },
            remove: () => progressBar.remove()
        };
    }

    // Enhanced modal system
    static showModal(content, options = {}) {
        const modal = document.createElement('div');
        modal.className = 'modal-overlay';
        modal.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background-color: rgba(0, 0, 0, 0.7);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 10000;
            backdrop-filter: blur(5px);
            animation: fadeIn 0.3s ease;
        `;

        const modalContent = document.createElement('div');
        modalContent.className = 'modal-content card';
        modalContent.style.cssText = `
            width: 100%;
            max-width: ${options.maxWidth || '500px'};
            margin: 1rem;
            position: relative;
            animation: slideIn 0.3s ease;
        `;

        if (typeof content === 'string') {
            modalContent.innerHTML = content;
        } else {
            modalContent.appendChild(content);
        }

        // Close button
        if (options.closable !== false) {
            const closeBtn = document.createElement('button');
            closeBtn.innerHTML = '&times;';
            closeBtn.style.cssText = `
                position: absolute;
                top: 1rem;
                right: 1rem;
                background: none;
                border: none;
                font-size: 1.5rem;
                color: var(--text-muted);
                cursor: pointer;
                width: 2rem;
                height: 2rem;
                display: flex;
                align-items: center;
                justify-content: center;
                border-radius: 50%;
            `;
            closeBtn.addEventListener('click', () => closeModal());
            modalContent.appendChild(closeBtn);
        }

        modal.appendChild(modalContent);
        document.body.appendChild(modal);

        // Close on background click
        modal.addEventListener('click', (e) => {
            if (e.target === modal && options.closable !== false) {
                closeModal();
            }
        });

        // Close on escape key
        const escapeHandler = (e) => {
            if (e.key === 'Escape' && options.closable !== false) {
                closeModal();
            }
        };
        document.addEventListener('keydown', escapeHandler);

        function closeModal() {
            modal.style.animation = 'fadeOut 0.3s ease';
            modalContent.style.animation = 'slideOut 0.3s ease';
            setTimeout(() => {
                document.body.removeChild(modal);
                document.removeEventListener('keydown', escapeHandler);
            }, 300);
        }

        return { close: closeModal, modal, content: modalContent };
    }

    // Confirm dialog
    static async confirm(message, title = 'Confirm', options = {}) {
        return new Promise((resolve) => {
            const content = `
                <div class="card-header">
                    <h3>${title}</h3>
                </div>
                <div class="card-body">
                    <p>${message}</p>
                </div>
                <div class="card-footer" style="display: flex; gap: 0.75rem; justify-content: flex-end;">
                    <button class="btn btn-secondary" id="cancelBtn">Cancel</button>
                    <button class="btn ${options.danger ? 'btn-danger' : 'btn-primary'}" id="confirmBtn">
                        ${options.confirmText || 'Confirm'}
                    </button>
                </div>
            `;

            const modal = UIUtils.showModal(content, { closable: false });

            modal.content.querySelector('#cancelBtn').addEventListener('click', () => {
                modal.close();
                resolve(false);
            });

            modal.content.querySelector('#confirmBtn').addEventListener('click', () => {
                modal.close();
                resolve(true);
            });
        });
    }
}

// Enhanced Form handling
class FormHandler {
    constructor(formElement, options = {}) {
        this.form = formElement;
        this.options = {
            validateOnBlur: true,
            showErrors: true,
            ...options
        };
        this.validators = new Map();
        this.errors = new Map();
        
        this.init();
    }

    init() {
        if (this.options.validateOnBlur) {
            this.form.addEventListener('blur', this.handleBlur.bind(this), true);
        }
        
        this.form.addEventListener('submit', this.handleSubmit.bind(this));
    }

    addValidator(fieldName, validator, message) {
        if (!this.validators.has(fieldName)) {
            this.validators.set(fieldName, []);
        }
        this.validators.get(fieldName).push({ validator, message });
    }

    async validateField(field) {
        const fieldValidators = this.validators.get(field.name) || [];
        const errors = [];

        for (const { validator, message } of fieldValidators) {
            try {
                const isValid = typeof validator === 'function' 
                    ? await validator(field.value, field)
                    : validator.test(field.value);
                
                if (!isValid) {
                    errors.push(message);
                }
            } catch (error) {
                errors.push(message);
            }
        }

        if (errors.length > 0) {
            this.errors.set(field.name, errors);
            if (this.options.showErrors) {
                this.showFieldError(field, errors[0]);
            }
            return false;
        } else {
            this.errors.delete(field.name);
            if (this.options.showErrors) {
                this.clearFieldError(field);
            }
            return true;
        }
    }

    showFieldError(field, message) {
        this.clearFieldError(field);
        
        const errorElement = document.createElement('div');
        errorElement.className = 'field-error';
        errorElement.style.cssText = `
            color: var(--error);
            font-size: 0.75rem;
            margin-top: 0.25rem;
        `;
        errorElement.textContent = message;
        
        field.parentNode.appendChild(errorElement);
        field.style.borderColor = 'var(--error)';
    }

    clearFieldError(field) {
        const errorElement = field.parentNode.querySelector('.field-error');
        if (errorElement) {
            errorElement.remove();
        }
        field.style.borderColor = '';
    }

    async handleBlur(e) {
        if (e.target.matches('input, textarea, select')) {
            await this.validateField(e.target);
        }
    }

    async handleSubmit(e) {
        e.preventDefault();
        
        const formData = new FormData(this.form);
        const fields = Array.from(this.form.querySelectorAll('input, textarea, select'));
        
        // Validate all fields
        const validationResults = await Promise.all(
            fields.map(field => this.validateField(field))
        );
        
        const isValid = validationResults.every(result => result);
        
        if (isValid && this.options.onSubmit) {
            await this.options.onSubmit(formData, this.form);
        }
        
        return isValid;
    }

    getErrors() {
        return Object.fromEntries(this.errors);
    }
}

// Real-time search functionality
class SearchHandler {
    constructor(inputElement, searchFunction, options = {}) {
        this.input = inputElement;
        this.searchFunction = searchFunction;
        this.options = {
            debounceMs: 300,
            minLength: 2,
            showLoader: true,
            ...options
        };
        
        this.currentQuery = '';
        this.isLoading = false;
        
        this.init();
    }

    init() {
        this.input.addEventListener('input', this.handleInput.bind(this));
        this.input.addEventListener('keydown', this.handleKeydown.bind(this));
    }

    handleInput(e) {
        const query = e.target.value.trim();
        
        if (query.length < this.options.minLength) {
            this.clearResults();
            return;
        }

        api.debounce(`search_${this.input.id}`, async () => {
            await this.performSearch(query);
        }, this.options.debounceMs);
    }

    handleKeydown(e) {
        if (e.key === 'Escape') {
            this.clearResults();
        }
    }

    async performSearch(query) {
        if (this.currentQuery === query) return;
        
        this.currentQuery = query;
        this.isLoading = true;
        
        if (this.options.showLoader) {
            this.showLoader();
        }

        try {
            const results = await this.searchFunction(query);
            if (this.currentQuery === query) { // Ensure query hasn't changed
                this.displayResults(results, query);
            }
        } catch (error) {
            console.error('Search error:', error);
            this.showError('Search failed');
        } finally {
            this.isLoading = false;
        }
    }

    showLoader() {
        // Implementation depends on UI structure
    }

    displayResults(results, query) {
        // Implementation depends on UI structure
        if (this.options.onResults) {
            this.options.onResults(results, query);
        }
    }

    showError(message) {
        if (this.options.onError) {
            this.options.onError(message);
        }
    }

    clearResults() {
        this.currentQuery = '';
        if (this.options.onClear) {
            this.options.onClear();
        }
    }
}

// Keyboard shortcuts
class KeyboardShortcuts {
    constructor() {
        this.shortcuts = new Map();
        document.addEventListener('keydown', this.handleKeydown.bind(this));
    }

    register(combination, callback, description = '') {
        const key = this.normalizeKey(combination);
        this.shortcuts.set(key, { callback, description });
    }

    normalizeKey(combination) {
        return combination
            .toLowerCase()
            .replace(/\s+/g, '')
            .split('+')
            .sort()
            .join('+');
    }

    handleKeydown(e) {
        // Don't trigger shortcuts when typing in form elements
        if (e.target.matches('input, textarea, select')) {
            return;
        }

        const combination = [];
        if (e.ctrlKey || e.metaKey) combination.push('ctrl');
        if (e.altKey) combination.push('alt');
        if (e.shiftKey) combination.push('shift');
        combination.push(e.key.toLowerCase());

        const key = combination.sort().join('+');
        const shortcut = this.shortcuts.get(key);

        if (shortcut) {
            e.preventDefault();
            shortcut.callback(e);
        }
    }

    getRegisteredShortcuts() {
        return Array.from(this.shortcuts.entries()).map(([key, { description }]) => ({
            combination: key,
            description
        }));
    }
}

// Initialize keyboard shortcuts
const shortcuts = new KeyboardShortcuts();

// Register common shortcuts
shortcuts.register('ctrl+/', () => {
    // Show help modal with all shortcuts
    const shortcutsList = shortcuts.getRegisteredShortcuts()
        .map(s => `<div><code>${s.combination}</code> - ${s.description}</div>`)
        .join('');
    
    UIUtils.showModal(`
        <div class="card-header">
            <h3>Keyboard Shortcuts</h3>
        </div>
        <div class="card-body">
            ${shortcutsList || '<p>No shortcuts registered</p>'}
        </div>
    `);
}, 'Show help');

shortcuts.register('escape', () => {
    // Close any open modals or dropdowns
    document.querySelectorAll('.modal-overlay').forEach(modal => {
        modal.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
    });
    
    document.querySelectorAll('.dropdown.active').forEach(dropdown => {
        dropdown.classList.remove('active');
    });
}, 'Close modals/dropdowns');

// Export utilities for global use
window.MeetingInsights = {
    api,
    UIUtils,
    FormHandler,
    SearchHandler,
    shortcuts
};
