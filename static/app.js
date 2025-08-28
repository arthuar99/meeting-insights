// Meeting Insights App - JWT Authentication & API Management

// Authentication Manager
const Auth = {
    TOKEN_KEY: 'meeting_insights_token',
    
    setToken(token) {
        localStorage.setItem(this.TOKEN_KEY, token);
    },
    
    getToken() {
        return localStorage.getItem(this.TOKEN_KEY);
    },
    
    removeToken() {
        localStorage.removeItem(this.TOKEN_KEY);
    },
    
    isAuthenticated() {
        const token = this.getToken();
        if (!token) return false;
        
        try {
            // Basic JWT validation (check if it's not expired)
            const payload = JSON.parse(atob(token.split('.')[1]));
            return payload.exp > Date.now() / 1000;
        } catch {
            return false;
        }
    },
    
    getCurrentUser() {
        const token = this.getToken();
        if (!token) return null;
        
        try {
            const payload = JSON.parse(atob(token.split('.')[1]));
            return {
                email: payload.sub,
                exp: payload.exp
            };
        } catch {
            return null;
        }
    },
    
    logout() {
        this.removeToken();
        window.location.href = '/login';
    }
};

// API Manager
const API = {
    BASE_URL: '',
    
    async request(endpoint, options = {}) {
        const token = Auth.getToken();
        const url = this.BASE_URL + endpoint;
        
        const config = {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            },
            ...options
        };
        
        // Add authorization header if token exists
        if (token) {
            config.headers.Authorization = `Bearer ${token}`;
        }
        
        try {
            const response = await fetch(url, config);
            
            // Handle authentication errors
            if (response.status === 401) {
                Auth.logout();
                return;
            }
            
            // Handle other errors
            if (!response.ok) {
                let errorMessage;
                try {
                    const errorData = await response.json();
                    errorMessage = errorData.detail || errorData.message || `HTTP ${response.status}`;
                } catch {
                    errorMessage = `HTTP Error ${response.status}`;
                }
                throw new Error(errorMessage);
            }
            
            // Handle empty responses
            const contentType = response.headers.get('content-type');
            if (contentType && contentType.includes('application/json')) {
                return await response.json();
            }
            
            return await response.text();
            
        } catch (error) {
            console.error('API Error:', error);
            throw error;
        }
    },
    
    // Convenience methods
    async get(endpoint) {
        return this.request(endpoint, { method: 'GET' });
    },
    
    async post(endpoint, data) {
        return this.request(endpoint, {
            method: 'POST',
            body: JSON.stringify(data)
        });
    },
    
    async patch(endpoint, data) {
        return this.request(endpoint, {
            method: 'PATCH',
            body: JSON.stringify(data)
        });
    },
    
    async delete(endpoint) {
        return this.request(endpoint, { method: 'DELETE' });
    },
    
    // File upload method
    async upload(endpoint, formData) {
        const token = Auth.getToken();
        const url = this.BASE_URL + endpoint;
        
        const config = {
            method: 'POST',
            body: formData
        };
        
        if (token) {
            config.headers = {
                'Authorization': `Bearer ${token}`
            };
        }
        
        try {
            const response = await fetch(url, config);
            
            if (response.status === 401) {
                Auth.logout();
                return
            }
            
            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(errorData.detail || `Upload failed: ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('Upload Error:', error);
            throw error;
        }
    }
};

// Global apiFetch function for easy API calls
async function apiFetch(url, options = {}, { auth = true } = {}) {
    const token = Auth.getToken();
    const config = {
        headers: {
            'Content-Type': 'application/json',
            ...options.headers
        },
        ...options
    };
    
    // Add authorization header if auth is true and token exists
    if (auth && token) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    
    try {
        const response = await fetch(url, config);
        
        // Handle authentication errors
        if (response.status === 401) {
            Auth.logout();
            return;
        }
        
        // Handle other errors
        if (!response.ok) {
            let errorMessage;
            try {
                const errorData = await response.json();
                // Handle validation errors array
                if (Array.isArray(errorData.detail)) {
                    errorMessage = errorData.detail[0]?.msg || 'Validation error';
                } else {
                    errorMessage = errorData.detail || errorData.message || `HTTP ${response.status}`;
                }
            } catch {
                errorMessage = `HTTP Error ${response.status}`;
            }
            throw new Error(errorMessage);
        }
        
        // Handle empty responses
        const contentType = response.headers.get('content-type');
        if (contentType && contentType.includes('application/json')) {
            return await response.json();
        }
        
        return await response.text();
        
    } catch (error) {
        console.error('API Error:', error);
        throw error;
    }
}

// Toast Notification System
const Toast = {
    container: null,
    
    init() {
        this.container = document.getElementById('toastContainer');
        if (!this.container) {
            this.container = document.createElement('div');
            this.container.id = 'toastContainer';
            this.container.className = 'toast-container';
            document.body.appendChild(this.container);
        }
    },
    
    show(message, type = 'info', duration = 5000) {
        if (!this.container) this.init();
        
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        
        const icon = this.getIcon(type);
        toast.innerHTML = `
            <div class="toast-content">
                <div class="toast-icon">${icon}</div>
                <div class="toast-message">${message}</div>
                <button class="toast-close" onclick="this.parentElement.parentElement.remove()">
                    <svg width="16" height="16" fill="currentColor">
                        <path d="M8 15A7 7 0 1 1 8 1a7 7 0 0 1 0 14zm0 1A8 8 0 1 0 8 0a8 8 0 0 0 0 16z"/>
                        <path d="M4.646 4.646a.5.5 0 0 1 .708 0L8 7.293l2.646-2.647a.5.5 0 0 1 .708.708L8.707 8l2.647 2.646a.5.5 0 0 1-.708.708L8 8.707l-2.646 2.647a.5.5 0 0 1-.708-.708L7.293 8 4.646 5.354a.5.5 0 0 1 0-.708z"/>
                    </svg>
                </button>
            </div>
        `;
        
        this.container.appendChild(toast);
        
        // Auto-remove after duration
        if (duration > 0) {
            setTimeout(() => {
                if (toast.parentNode) {
                    toast.classList.add('toast-exit');
                    setTimeout(() => toast.remove(), 300);
                }
            }, duration);
        }
        
        return toast;
    },
    
    getIcon(type) {
        const icons = {
            success: '✅',
            error: '❌',
            warning: '⚠️',
            info: 'ℹ️'
        };
        return icons[type] || icons.info;
    },
    
    success(message, duration) {
        return this.show(message, 'success', duration);
    },
    
    error(message, duration) {
        return this.show(message, 'error', duration);
    },
    
    warning(message, duration) {
        return this.show(message, 'warning', duration);
    },
    
    info(message, duration) {
        return this.show(message, 'info', duration);
    }
};

// Loading Manager
const Loading = {
    overlay: null,
    
    show() {
        if (!this.overlay) {
            this.overlay = document.getElementById('loadingOverlay');
        }
        if (this.overlay) {
            this.overlay.classList.remove('hidden');
        }
    },
    
    hide() {
        if (this.overlay) {
            this.overlay.classList.add('hidden');
        }
    }
};

// Utility Functions
const Utils = {
    formatDate(dateString) {
        return new Date(dateString).toLocaleDateString('en-US', {
            year: 'numeric',
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    },
    
    formatRelativeTime(dateString) {
        const date = new Date(dateString);
        const now = new Date();
        const diffInSeconds = Math.floor((now - date) / 1000);
        
        if (diffInSeconds < 60) return 'Just now';
        if (diffInSeconds < 3600) return `${Math.floor(diffInSeconds / 60)} minutes ago`;
        if (diffInSeconds < 86400) return `${Math.floor(diffInSeconds / 3600)} hours ago`;
        return `${Math.floor(diffInSeconds / 86400)} days ago`;
    },
    
    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    },
    
    escapeHtml(text) {
        const map = {
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#039;'
        };
        return text.replace(/[&<>"']/g, function(m) { return map[m]; });
    },
    
    truncate(str, length = 100) {
        return str.length > length ? str.substring(0, length) + '...' : str;
    }
};

// Navigation Manager
const Navigation = {
    updateAuthState() {
        const authLinks = document.getElementById('authLinks');
        const userMenu = document.getElementById('userMenu');
        const userName = document.getElementById('userName');
        const authRequiredElements = document.querySelectorAll('[data-auth="required"]');
        
        if (Auth.isAuthenticated()) {
            // Show authenticated state
            if (authLinks) authLinks.style.display = 'none';
            if (userMenu) userMenu.style.display = 'block';
            
            // Show user name
            const user = Auth.getCurrentUser();
            if (userName && user) {
                userName.textContent = user.email.split('@')[0]; // Show part before @
            }
            
            // Show auth-required elements
            authRequiredElements.forEach(el => {
                el.style.display = el.dataset.originalDisplay || 'block';
            });
        } else {
            // Show unauthenticated state
            if (authLinks) authLinks.style.display = 'flex';
            if (userMenu) userMenu.style.display = 'none';
            
            // Hide auth-required elements
            authRequiredElements.forEach(el => {
                el.dataset.originalDisplay = el.style.display || 'block';
                el.style.display = 'none';
            });
        }
    }
};

// Modal Manager
const Modal = {
    show(content, options = {}) {
        const modal = document.createElement('div');
        modal.className = 'modal-overlay';
        modal.innerHTML = `
            <div class="modal-content">
                <div class="modal-header">
                    <h3>${options.title || ''}</h3>
                    <button class="modal-close" onclick="this.closest('.modal-overlay').remove()">
                        <svg width="24" height="24" fill="currentColor">
                            <path d="M8 15A7 7 0 1 1 8 1a7 7 0 0 1 0 14zm0 1A8 8 0 1 0 8 0a8 8 0 0 0 0 16z"/>
                            <path d="M4.646 4.646a.5.5 0 0 1 .708 0L8 7.293l2.646-2.647a.5.5 0 0 1 .708.708L8.707 8l2.647 2.646a.5.5 0 0 1-.708.708L8 8.707l-2.646 2.647a.5.5 0 0 1-.708-.708L7.293 8 4.646 5.354a.5.5 0 0 1 0-.708z"/>
                        </svg>
                    </button>
                </div>
                <div class="modal-body">
                    ${content}
                </div>
            </div>
        `;
        
        document.body.appendChild(modal);
        
        // Close on background click
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                modal.remove();
            }
        });
        
        return modal;
    }
};

// Global dropdown functionality
function toggleUserMenu() {
    const dropdown = document.getElementById('userDropdown');
    dropdown.classList.toggle('active');
}

// Close dropdowns when clicking outside
document.addEventListener('click', function(event) {
    const dropdowns = document.querySelectorAll('.dropdown-menu');
    dropdowns.forEach(dropdown => {
        const button = dropdown.previousElementSibling;
        if (!dropdown.contains(event.target) && !button?.contains(event.target)) {
            dropdown.classList.remove('active');
        }
    });
});

// Global logout function
function logout() {
    Auth.logout();
}

// Main App Object
const App = {
    init() {
        // Initialize components
        Toast.init();
        Navigation.updateAuthState();
        
        // Set up global error handler
        window.addEventListener('unhandledrejection', (event) => {
            console.error('Unhandled promise rejection:', event.reason);
            const reason = event?.reason;
            const message = reason && (reason.message || reason.detail || String(reason))
                ? (reason.message || reason.detail || String(reason))
                : 'An unexpected error occurred';
            Toast.error(message);
        });
        
        // Check authentication on protected pages
        this.checkPageAuth();
        
        // Set up periodic token validation
        this.setupTokenValidation();
    },
    
    checkPageAuth() {
        const protectedPaths = ['/dashboard', '/meeting', '/tasks'];
        const currentPath = window.location.pathname;
        
        const isProtectedPage = protectedPaths.some(path => 
            currentPath.startsWith(path)
        );
        
        if (isProtectedPage && !Auth.isAuthenticated()) {
            window.location.href = '/login';
        }
        
        // Redirect authenticated users away from auth pages
        const authPaths = ['/login', '/register'];
        if (authPaths.includes(currentPath) && Auth.isAuthenticated()) {
            window.location.href = '/dashboard';
        }
    },
    
    setupTokenValidation() {
        // Check token validity every 5 minutes
        setInterval(() => {
            if (!Auth.isAuthenticated()) {
                const protectedPaths = ['/dashboard', '/meeting', '/tasks'];
                const currentPath = window.location.pathname;
                
                if (protectedPaths.some(path => currentPath.startsWith(path))) {
                    Auth.logout();
                }
            }
        }, 5 * 60 * 1000);
    }
};

// Theme manager - interactive color selection and persistence
const Theme = {
    KEY: 'meeting_insights_theme',
    init() {
        this.panel = document.getElementById('themePanel');
        this.toggleBtn = document.getElementById('themeToggleBtn');
        this.status = document.getElementById('navbarStatus');

        if (!this.toggleBtn) return;

        this.toggleBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            this.panel.classList.toggle('hidden');
        });

        // close panel when clicking outside
        document.addEventListener('click', (e) => {
            if (!this.panel) return;
            if (!this.panel.contains(e.target) && e.target !== this.toggleBtn) {
                this.panel.classList.add('hidden');
            }
        });

        // bind swatches
        this.panel?.querySelectorAll('.theme-swatch')?.forEach(el => {
            el.addEventListener('click', (evt) => {
                const color = el.dataset.color;
                this.applyColor(color);
                this.save(color);
                Toast.success(`Accent color set to ${color}`);
            });
        });

        // custom color input + apply button
        this.colorInput = document.getElementById('themeColorInput');
        this.saveBtn = document.getElementById('themeSaveBtn');
        this.contrastEl = document.getElementById('colorContrast');
        this.previewBadge = document.getElementById('previewBadge');
        this.previewBtn = document.getElementById('previewBtn');

        if (this.colorInput) {
            this.colorInput.addEventListener('input', (e) => {
                const hex = e.target.value;
                this._updatePreview(hex);
            });
        }

        if (this.saveBtn) {
            this.saveBtn.addEventListener('click', (e) => {
                const hex = this.colorInput?.value || '#14b8a6';
                this.applyColor(hex);
                this.save(hex);
                Toast.success(`Custom accent saved: ${hex}`);
            });
        }

        // apply saved theme on load
        const saved = localStorage.getItem(this.KEY);
        if (saved) this.applyColor(saved);
    },

    applyColor(hex) {
        if (!hex) return;
        document.documentElement.style.setProperty('--accent-color', hex);
        // derive second/third accents with slight modifications
        document.documentElement.style.setProperty('--accent-2', this._shade(hex, -10));
        document.documentElement.style.setProperty('--accent-3', this._shade(hex, 10));
        if (this.status) {
            this.status.textContent = `Accent: ${hex}`;
        }
    // update preview contrast info
    this._updateContrast(hex);
    },

    save(hex) {
        localStorage.setItem(this.KEY, hex);
    },

    _shade(hex, percent) {
        // simple shade function: percent between -100..100
        const v = hex.replace('#','');
        const num = parseInt(v,16);
        let r = (num >> 16) + Math.round(255 * (percent/100));
        let g = (num >> 8 & 0x00FF) + Math.round(255 * (percent/100));
        let b = (num & 0x0000FF) + Math.round(255 * (percent/100));
        r = Math.max(0, Math.min(255, r));
        g = Math.max(0, Math.min(255, g));
        b = Math.max(0, Math.min(255, b));
        return `#${((1<<24) + (r<<16) + (g<<8) + b).toString(16).slice(1)}`;
    }
,
    _luminance(hex) {
        // return relative luminance
        const c = hex.replace('#','');
        const num = parseInt(c,16);
        const r = (num>>16) & 255;
        const g = (num>>8) & 255;
        const b = num & 255;
        const srgb = [r,g,b].map(v => {
            v /= 255;
            return v <= 0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4);
        });
        return 0.2126*srgb[0] + 0.7152*srgb[1] + 0.0722*srgb[2];
    },

    _contrastRatio(hexA, hexB = '#ffffff') {
        const L1 = this._luminance(hexA) + 0.05;
        const L2 = this._luminance(hexB) + 0.05;
        const ratio = L1 > L2 ? (L1 / L2) : (L2 / L1);
        return Number(ratio.toFixed(2));
    },

    _updateContrast(hex) {
        if (!this.contrastEl) return;
        const contrastWithWhite = this._contrastRatio(hex, '#ffffff');
        const contrastWithBlack = this._contrastRatio(hex, '#000000');
        this.contrastEl.textContent = `Contrast — white: ${contrastWithWhite}:1, black: ${contrastWithBlack}:1`;
        // set preview styles
        if (this.previewBadge) this.previewBadge.style.background = hex;
        if (this.previewBtn) this.previewBtn.style.background = `linear-gradient(90deg, ${hex} 0%, ${this._shade(hex, -8)} 100%)`;
    },

    _updatePreview(hex) {
        // live update preview without saving
        if (this.previewBadge) this.previewBadge.style.background = hex;
        if (this.previewBtn) this.previewBtn.style.background = `linear-gradient(90deg, ${hex} 0%, ${this._shade(hex, -8)} 100%)`;
        if (this.contrastEl) {
            const contrastWithWhite = this._contrastRatio(hex, '#ffffff');
            const contrastWithBlack = this._contrastRatio(hex, '#000000');
            this.contrastEl.textContent = `Contrast — white: ${contrastWithWhite}:1, black: ${contrastWithBlack}:1`;
        }
    }
};

// initialize theme from App
const _oldInit = App.init;
App.init = function() {
    _oldInit.call(this);
    Theme.init();
};

// Export for global access
window.App = App;
window.Auth = Auth;
window.API = API;
window.Toast = Toast;
window.Loading = Loading;
window.Utils = Utils;
window.Navigation = Navigation;
window.Modal = Modal;
// Backwards-compatible wrapper for legacy templates that call showToast
function showToast(message, type = 'success') {
    try {
        if (window.Toast && typeof window.Toast[type] === 'function') {
            window.Toast[type](message);
            return;
        }
        if (window.Toast && typeof window.Toast.show === 'function') {
            window.Toast.show(message, type === 'error' ? 'error' : 'info');
            return;
        }
    } catch (e) {
        console.warn('showToast fallback failed', e);
    }
    // Last-resort alert
    if (type === 'error') {
        console.error(message);
    } else {
        console.log(message);
    }
}
window.showToast = showToast;
