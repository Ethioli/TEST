/**
 * ArchiveVault - Main JavaScript
 * Professional dashboard functionality
 */

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    initTooltips();
    
    // Handle session timeout warnings
    initSessionWatcher();
    
    // Enhance file upload UX
    enhanceFileUpload();
});

function initTooltips() {
    // Add tooltips to elements with data-tooltip attribute
    const tooltipElements = document.querySelectorAll('[data-tooltip]');
    tooltipElements.forEach(el => {
        el.addEventListener('mouseenter', showTooltip);
        el.addEventListener('mouseleave', hideTooltip);
    });
}

function showTooltip(e) {
    const tooltip = document.createElement('div');
    tooltip.className = 'tooltip';
    tooltip.textContent = e.target.dataset.tooltip;
    tooltip.style.position = 'absolute';
    tooltip.style.background = 'rgba(0,0,0,0.8)';
    tooltip.style.color = 'white';
    tooltip.style.padding = '5px 10px';
    tooltip.style.borderRadius = '4px';
    tooltip.style.fontSize = '0.8rem';
    tooltip.style.zIndex = '1000';
    
    const rect = e.target.getBoundingClientRect();
    tooltip.style.top = (rect.top - 30) + 'px';
    tooltip.style.left = (rect.left + rect.width / 2) + 'px';
    tooltip.style.transform = 'translateX(-50%)';
    
    tooltip.id = 'current-tooltip';
    document.body.appendChild(tooltip);
}

function hideTooltip() {
    const tooltip = document.getElementById('current-tooltip');
    if (tooltip) {
        tooltip.remove();
    }
}

function initSessionWatcher() {
    // Check JWT expiration every minute
    setInterval(() => {
        const token = getCookie('auth_token');
        if (token) {
            try {
                const payload = JSON.parse(atob(token.split('.')[1]));
                const expires = payload.exp * 1000;
                const now = Date.now();
                const timeLeft = expires - now;
                
                if (timeLeft < 300000) { // 5 minutes
                    showSessionWarning(Math.floor(timeLeft / 60000));
                }
            } catch (e) {
                // Invalid token
            }
        }
    }, 60000);
}

function showSessionWarning(minutesLeft) {
    if (!document.getElementById('session-warning')) {
        const warning = document.createElement('div');
        warning.id = 'session-warning';
        warning.style.position = 'fixed';
        warning.style.bottom = '20px';
        warning.style.right = '20px';
        warning.style.background = 'var(--warning)';
        warning.style.color = 'white';
        warning.style.padding = '15px';
        warning.style.borderRadius = '8px';
        warning.style.boxShadow = '0 4px 15px rgba(0,0,0,0.2)';
        warning.style.zIndex = '9999';
        warning.innerHTML = `
            <strong><i class="fas fa-clock"></i> Session Expiring</strong>
            <p>Your session will expire in ${minutesLeft} minutes.</p>
            <button onclick="refreshSession()" style="background: white; color: var(--warning); border: none; padding: 5px 15px; border-radius: 4px; cursor: pointer; margin-top: 5px;">
                Refresh Session
            </button>
        `;
        document.body.appendChild(warning);
    }
}

function refreshSession() {
    // In a real app, this would call a refresh endpoint
    const warning = document.getElementById('session-warning');
    if (warning) warning.remove();
    
    alert('Session refreshed for demonstration. In production, this would obtain a new JWT.');
}

function enhanceFileUpload() {
    const fileInputs = document.querySelectorAll('input[type="file"]');
    fileInputs.forEach(input => {
        input.addEventListener('change', function() {
            if (this.files.length > 0) {
                const file = this.files[0];
                const sizeMB = file.size / (1024 * 1024);
                
                if (sizeMB > 16) {
                    alert('File exceeds 16MB limit. Please select a smaller file.');
                    this.value = '';
                }
            }
        });
    });
}

function getCookie(name) {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) return parts.pop().split(';').shift();
}

// API Helper Functions
class ArchiveVaultAPI {
    static async request(endpoint, options = {}) {
        const token = getCookie('auth_token');
        const headers = {
            'Content-Type': 'application/json',
            ...options.headers
        };
        
        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }
        
        try {
            const response = await fetch(endpoint, {
                ...options,
                headers
            });
            
            if (response.status === 401) {
                // Token expired
                window.location.href = '/login?expired=true';
                return;
            }
            
            if (response.status === 403) {
                throw new Error('Insufficient permissions');
            }
            
            return await response.json();
        } catch (error) {
            console.error('API Request failed:', error);
            throw error;
        }
    }
    
    static async uploadFile(file, targetUser = null, customPath = null) {
        const formData = new FormData();
        formData.append('file', file);
        
        if (targetUser) {
            formData.append('target_user', targetUser);
        }
        
        if (customPath) {
            formData.append('custom_path', customPath);
        }
        
        const token = getCookie('auth_token');
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData,
            headers: token ? {
                'Authorization': `Bearer ${token}`
            } : {}
        });
        
        return response.json();
    }
}

// Make API helper available globally
window.ArchiveVaultAPI = ArchiveVaultAPI;

// Demo functionality for security testing
window.demoExploits = {
    showJWT() {
        const token = getCookie('auth_token');
        if (token) {
            try {
                const parts = token.split('.');
                const header = JSON.parse(atob(parts[0]));
                const payload = JSON.parse(atob(parts[1]));
                
                console.log('=== JWT Analysis ===');
                console.log('Header:', header);
                console.log('Payload:', payload);
                console.log('Algorithm:', header.alg);
                console.log('Role:', payload.role);
                console.log('===================');
                
                alert('JWT details logged to console. Check for algorithm and role claims.');
            } catch (e) {
                alert('Invalid JWT format');
            }
        } else {
            alert('No JWT token found');
        }
    },
    
    testKeyEndpoint() {
        fetch('/api/keys/public')
            .then(r => r.text())
            .then(key => {
                console.log('Public Key:', key.substring(0, 100) + '...');
                alert('Public key retrieved. Check console.');
            });
    }
};