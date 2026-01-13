/**
 * Facebook Reels Downloader - Frontend JavaScript
 * Bootstrap Admin Theme Version
 */

// ============================================
// Socket.IO Connection
// ============================================

const socket = io();
let isConnected = false;

socket.on('connect', () => {
    isConnected = true;
    updateConnectionStatus(true);
    addLog('Đã kết nối với server', 'success');
    loadStatus();
});

socket.on('disconnect', () => {
    isConnected = false;
    updateConnectionStatus(false);
    addLog('Mất kết nối với server', 'error');
});

socket.on('connected', (data) => {
    console.log('Server confirmed connection:', data);
});

// ============================================
// Sidebar Toggle (Mobile)
// ============================================

document.addEventListener('DOMContentLoaded', () => {
    const sidebarToggle = document.getElementById('sidebarToggle');
    const sidebar = document.getElementById('sidebar');
    const overlay = document.getElementById('sidebarOverlay');

    if (sidebarToggle) {
        sidebarToggle.addEventListener('click', () => {
            sidebar.classList.toggle('active');
            overlay.classList.toggle('active');
        });
    }

    if (overlay) {
        overlay.addEventListener('click', () => {
            sidebar.classList.remove('active');
            overlay.classList.remove('active');
        });
    }

    // Sidebar link active state
    const sidebarLinks = document.querySelectorAll('.sidebar-link');
    sidebarLinks.forEach(link => {
        link.addEventListener('click', (e) => {
            // Remove active from all
            sidebarLinks.forEach(l => l.classList.remove('active'));
            // Add active to clicked
            link.classList.add('active');
            
            // Close sidebar on mobile
            if (window.innerWidth < 992) {
                sidebar.classList.remove('active');
                overlay.classList.remove('active');
            }
        });
    });

    addLog('Ứng dụng đã sẵn sàng', 'info');
    setTimeout(loadStatus, 500);
});

// ============================================
// Login Events
// ============================================

socket.on('login_status', (data) => {
    const loginStatus = document.getElementById('loginStatus');
    const loginBtn = document.getElementById('loginBtn');
    
    switch (data.status) {
        case 'opening_browser':
            loginStatus.innerHTML = `
                <i class="bi bi-globe text-primary"></i>
                <span class="status-message">Đang mở trình duyệt... Vui lòng đăng nhập!</span>
            `;
            loginStatus.className = 'login-status-box mb-3';
            loginBtn.disabled = true;
            addLog('Đang mở trình duyệt để đăng nhập...', 'info');
            break;
            
        case 'success':
            loginStatus.innerHTML = `
                <i class="bi bi-check-circle-fill text-success"></i>
                <span class="status-message">Đã đăng nhập thành công!</span>
            `;
            loginStatus.className = 'login-status-box success mb-3';
            loginBtn.disabled = false;
            loginBtn.innerHTML = '<i class="bi bi-arrow-repeat"></i> Đăng nhập lại';
            addLog('Đăng nhập thành công! Cookie đã được lưu.', 'success');
            loadStatus();
            break;
            
        case 'failed':
        case 'error':
            loginStatus.innerHTML = `
                <i class="bi bi-x-circle-fill text-danger"></i>
                <span class="status-message">${data.message}</span>
            `;
            loginStatus.className = 'login-status-box error mb-3';
            loginBtn.disabled = false;
            addLog(`Đăng nhập thất bại: ${data.message}`, 'error');
            break;
    }
});

// ============================================
// Scrape Events
// ============================================

socket.on('scrape_progress', (data) => {
    const progressSection = document.getElementById('scrapeProgress');
    const progressFill = document.getElementById('scrapeProgressFill');
    const scrapeStatus = document.getElementById('scrapeStatus');
    const scrapeCount = document.getElementById('scrapeCount');
    const scrapeBtn = document.getElementById('scrapeBtn');
    
    progressSection.classList.remove('d-none');
    
    switch (data.status) {
        case 'starting':
            progressFill.style.width = '10%';
            scrapeStatus.textContent = data.message;
            scrapeBtn.disabled = true;
            addLog('Bắt đầu thu thập reels...', 'info');
            break;
            
        case 'scraping':
            progressFill.style.width = '50%';
            scrapeStatus.textContent = 'Đang scroll và thu thập...';
            scrapeCount.textContent = `${data.count} reels`;
            if (data.new_links && data.new_links.length > 0) {
                addLog(`Tìm thấy ${data.new_links.length} reel mới. Tổng: ${data.count}`, 'info');
            }
            break;
            
        case 'completed':
            progressFill.style.width = '100%';
            scrapeStatus.textContent = 'Hoàn thành!';
            scrapeCount.textContent = `${data.count} reels`;
            scrapeBtn.disabled = false;
            addLog(`Thu thập hoàn tất! Tổng: ${data.count} reels`, 'success');
            loadStatus();
            
            setTimeout(() => {
                progressSection.classList.add('d-none');
            }, 3000);
            break;
            
        case 'error':
            progressFill.style.width = '0%';
            scrapeStatus.textContent = `Lỗi: ${data.message}`;
            scrapeBtn.disabled = false;
            addLog(`Lỗi thu thập: ${data.message}`, 'error');
            break;
    }
});

// ============================================
// Download Events
// ============================================

socket.on('download_progress', (data) => {
    const progressSection = document.getElementById('downloadProgress');
    const progressFill = document.getElementById('downloadProgressFill');
    const downloadStatus = document.getElementById('downloadStatus');
    const downloadCount = document.getElementById('downloadCount');
    const currentDownload = document.getElementById('currentDownload');
    const downloadBtn = document.getElementById('downloadAllBtn');
    const stopBtnWrapper = document.getElementById('stopDownloadBtn');
    
    progressSection.classList.remove('d-none');
    
    switch (data.status) {
        case 'starting':
            progressFill.style.width = '0%';
            downloadStatus.textContent = data.message;
            downloadCount.textContent = `0/${data.total}`;
            downloadBtn.classList.add('d-none');
            stopBtnWrapper.classList.remove('d-none');
            addLog(data.message, 'info');
            break;
            
        case 'downloading':
            const progress = data.overall_progress || data.progress;
            progressFill.style.width = `${progress}%`;
            downloadStatus.textContent = `Đang download... (${Math.round(data.progress)}%)`;
            downloadCount.textContent = `${data.current}/${data.total}`;
            currentDownload.textContent = data.url;
            break;
            
        case 'completed':
            if (data.url) {
                // Individual video completed
                addLog(`✓ Download xong: ${data.url}`, 'success');
            } else {
                // All downloads completed
                progressFill.style.width = '100%';
                downloadStatus.textContent = data.message;
                downloadBtn.classList.remove('d-none');
                stopBtnWrapper.classList.add('d-none');
                currentDownload.textContent = '';
                addLog(data.message, 'success');
                loadStatus();
                
                setTimeout(() => {
                    progressSection.classList.add('d-none');
                }, 5000);
            }
            break;
            
        case 'error':
            addLog(`✗ Lỗi download: ${data.message}`, 'error');
            if (!data.url) {
                // Fatal error
                downloadBtn.classList.remove('d-none');
                stopBtnWrapper.classList.add('d-none');
            }
            break;
    }
});

// ============================================
// API Functions
// ============================================

async function loadStatus() {
    try {
        const response = await fetch('/api/status');
        const status = await response.json();
        
        updateLoginStatus(status.logged_in, status.cookie_expiry);
        updateScrapedProfiles(status.profiles);
        updateDownloadCount(status.downloads_count);
        
        // Auto-prompt login if cookies expired
        if (status.cookie_expiry && status.cookie_expiry.expired) {
            addLog(`⚠️ ${status.cookie_expiry.message}`, 'error');
        }
        
    } catch (error) {
        console.error('Error loading status:', error);
        addLog('Không thể tải trạng thái', 'error');
    }
}

function updateConnectionStatus(connected) {
    const indicator = document.getElementById('statusIndicator');
    const dot = indicator.querySelector('.status-dot');
    const text = indicator.querySelector('.status-text');
    
    if (connected) {
        dot.classList.add('connected');
        dot.classList.remove('disconnected');
        text.textContent = 'Đã kết nối';
    } else {
        dot.classList.remove('connected');
        dot.classList.add('disconnected');
        text.textContent = 'Mất kết nối';
    }
}

function updateLoginStatus(loggedIn, cookieExpiry) {
    const loginStatus = document.getElementById('loginStatus');
    const loginBtn = document.getElementById('loginBtn');
    
    if (loggedIn) {
        // Check for expiry warning (less than 1 day)
        let expiryWarning = '';
        let statusClass = 'login-status-box success mb-3';
        
        if (cookieExpiry && cookieExpiry.message) {
            if (cookieExpiry.expires_in >= 0 && cookieExpiry.expires_in < 24) {
                // Expiring soon - show warning
                expiryWarning = `<br><small class="text-warning">⏰ ${cookieExpiry.message}</small>`;
                statusClass = 'login-status-box success mb-3 border-warning';
            } else if (cookieExpiry.expires_in >= 24) {
                expiryWarning = `<br><small class="text-muted">${cookieExpiry.message}</small>`;
            }
        }
        
        loginStatus.innerHTML = `
            <i class="bi bi-check-circle-fill text-success"></i>
            <span class="status-message">Đã đăng nhập${expiryWarning}</span>
        `;
        loginStatus.className = statusClass;
        loginBtn.innerHTML = '<i class="bi bi-arrow-repeat"></i> Đăng nhập lại';
    } else {
        // Cookies expired or not logged in
        let expiryMessage = 'Chưa đăng nhập';
        if (cookieExpiry && cookieExpiry.expired && cookieExpiry.message) {
            expiryMessage = cookieExpiry.message;
        }
        
        loginStatus.innerHTML = `
            <i class="bi bi-exclamation-triangle-fill text-danger"></i>
            <span class="status-message">${expiryMessage}</span>
        `;
        loginStatus.className = 'login-status-box error mb-3';
        loginBtn.innerHTML = '<i class="bi bi-box-arrow-in-right"></i> Mở trình duyệt để đăng nhập';
    }
}

// Track expand state
let showAllProfiles = false;
const MAX_VISIBLE_PROFILES = 5;

function updateScrapedProfiles(profiles) {
    const container = document.getElementById('scrapedProfiles');
    
    if (!profiles || profiles.length === 0) {
        container.innerHTML = '<p class="text-muted">Chưa có profile nào được thu thập</p>';
        return;
    }
    
    // Sort by scraped_at descending (newest first) and filter out empty ones
    const sortedProfiles = profiles
        .filter(p => p.count > 0)
        .sort((a, b) => new Date(b.scraped_at) - new Date(a.scraped_at));
    
    if (sortedProfiles.length === 0) {
        container.innerHTML = '<p class="text-muted">Chưa có profile nào có reels</p>';
        return;
    }
    
    // Limit display
    const visibleProfiles = showAllProfiles 
        ? sortedProfiles 
        : sortedProfiles.slice(0, MAX_VISIBLE_PROFILES);
    
    const hiddenCount = sortedProfiles.length - MAX_VISIBLE_PROFILES;
    
    let html = `
        <div class="profile-list-header">
            <span class="profile-count">${sortedProfiles.length} profiles</span>
        </div>
    `;
    
    html += visibleProfiles.map(p => {
        const downloaded = p.downloaded || 0;
        const pending = p.count - downloaded;
        const isComplete = pending <= 0;
        const badgeClass = isComplete ? 'badge-success' : (downloaded > 0 ? 'badge-warning' : 'list-item-badge');
        const statusText = isComplete ? '✓ done' : `${downloaded}/${p.count}`;
        
        return `
        <div class="list-item ${isComplete ? 'list-item-complete' : ''}" data-profile="${p.id}">
            <div class="list-item-info">
                <span class="list-item-title">${p.id}</span>
                <span class="list-item-meta">${p.scraped_at}</span>
            </div>
            <div class="list-item-actions">
                <span class="list-item-badge ${badgeClass}">${statusText}</span>
                ${pending > 0 ? `<button class="btn-download" onclick="downloadProfile('${p.id}')" title="Download ${pending} còn lại">⬇️</button>` : ''}
                <button class="btn-delete" onclick="deleteProfile('${p.id}')" title="Xóa">❌</button>
            </div>
        </div>
    `}).join('');
    
    // Show "Xem thêm" button if needed
    if (hiddenCount > 0 && !showAllProfiles) {
        html += `
            <button class="btn-expand" onclick="toggleShowAllProfiles()">
                📋 Xem thêm ${hiddenCount} profiles
            </button>
        `;
    } else if (showAllProfiles && sortedProfiles.length > MAX_VISIBLE_PROFILES) {
        html += `
            <button class="btn-expand" onclick="toggleShowAllProfiles()">
                ⬆️ Thu gọn
            </button>
        `;
    }
    
    container.innerHTML = html;
}

function toggleShowAllProfiles() {
    showAllProfiles = !showAllProfiles;
    loadStatus();
}

async function deleteProfile(profileId) {
    if (!confirm(`Xóa profile "${profileId}" và tất cả reels đã thu thập?`)) {
        return;
    }
    
    try {
        const response = await fetch(`/api/reels/${encodeURIComponent(profileId)}`, {
            method: 'DELETE'
        });
        const data = await response.json();
        
        if (data.error) {
            addLog(`Lỗi xóa: ${data.error}`, 'error');
        } else {
            addLog(`Đã xóa profile: ${profileId}`, 'success');
            loadStatus();
        }
    } catch (error) {
        addLog(`Lỗi: ${error.message}`, 'error');
    }
}

function updateDownloadCount(count) {
    const container = document.getElementById('downloadsList');
    
    if (count === 0) {
        container.innerHTML = '<p class="text-muted">Chưa có video nào được download</p>';
    } else {
        container.innerHTML = `
            <div class="list-item">
                <div class="list-item-info">
                    <span class="list-item-title">Đã download</span>
                    <span class="list-item-meta">Lưu trong thư mục downloads/</span>
                </div>
                <span class="list-item-badge badge-success">${count} videos</span>
            </div>
        `;
    }
}

// ============================================
// Action Functions
// ============================================

async function startLogin() {
    try {
        const response = await fetch('/api/login/start', {
            method: 'POST'
        });
        const data = await response.json();
        
        if (data.error) {
            addLog(data.error, 'error');
        } else {
            addLog(data.message, 'info');
        }
    } catch (error) {
        addLog(`Lỗi: ${error.message}`, 'error');
    }
}

async function startScrape() {
    const profileUrl = document.getElementById('profileUrl').value.trim();
    const maxScrolls = parseInt(document.getElementById('maxScrolls').value) || 200;
    const showBrowser = document.getElementById('showBrowser').checked;
    
    if (!profileUrl) {
        addLog('Vui lòng nhập URL profile', 'error');
        return;
    }
    
    try {
        const response = await fetch('/api/scrape/start', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ 
                profile_url: profileUrl, 
                max_scrolls: maxScrolls,
                show_browser: showBrowser
            })
        });
        const data = await response.json();
        
        if (data.error) {
            addLog(data.error, 'error');
        } else {
            addLog(data.message, 'info');
        }
    } catch (error) {
        addLog(`Lỗi: ${error.message}`, 'error');
    }
}

// Store last scraped profile for download
let lastScrapedProfileId = null;

async function startDownload() {
    const maxConcurrent = parseInt(document.getElementById('downloadThreads').value) || 1;
    
    try {
        // Get last scraped profile from status or use saved profiles
        const statusResponse = await fetch('/api/status');
        const status = await statusResponse.json();
        
        // Find the most recent profile
        if (status.profiles && status.profiles.length > 0) {
            const sortedProfiles = status.profiles.sort((a, b) => 
                new Date(b.scraped_at) - new Date(a.scraped_at)
            );
            lastScrapedProfileId = sortedProfiles[0].id;
        }
        
        let url = '/api/download/start';
        let body = { max_concurrent: maxConcurrent };
        
        if (lastScrapedProfileId) {
            url = `/api/download/profile/${encodeURIComponent(lastScrapedProfileId)}`;
            body.profile_id = lastScrapedProfileId;
            addLog(`Downloading from ${lastScrapedProfileId} (${maxConcurrent} threads)`, 'info');
        }
        
        const response = await fetch(url, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(body)
        });
        const data = await response.json();
        
        if (data.error) {
            addLog(data.error, 'error');
        } else {
            addLog(data.message, 'info');
            if (data.profile_id) {
                lastScrapedProfileId = data.profile_id;
            }
        }
    } catch (error) {
        addLog(`Lỗi: ${error.message}`, 'error');
    }
}

async function stopDownload() {
    try {
        await fetch('/api/download/stop', { method: 'POST' });
        addLog('Đã dừng download', 'info');
        
        document.getElementById('downloadAllBtn').classList.remove('d-none');
        document.getElementById('stopDownloadBtn').classList.add('d-none');
    } catch (error) {
        addLog(`Lỗi: ${error.message}`, 'error');
    }
}

async function openDownloadFolder() {
    try {
        const response = await fetch('/api/open-folder', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ profile_id: lastScrapedProfileId })
        });
        const data = await response.json();
        
        if (data.error) {
            addLog(`Lỗi mở folder: ${data.error}`, 'error');
        } else {
            addLog(`Đã mở folder: ${data.folder}`, 'success');
        }
    } catch (error) {
        addLog(`Lỗi: ${error.message}`, 'error');
    }
}

async function downloadProfile(profileId) {
    const maxConcurrent = parseInt(document.getElementById('downloadThreads').value) || 1;
    
    try {
        lastScrapedProfileId = profileId;
        addLog(`Downloading ${profileId} (${maxConcurrent} threads)`, 'info');
        
        const response = await fetch(`/api/download/profile/${encodeURIComponent(profileId)}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ max_concurrent: maxConcurrent })
        });
        const data = await response.json();
        
        if (data.error) {
            addLog(data.error, 'error');
        } else {
            addLog(data.message, 'info');
        }
    } catch (error) {
        addLog(`Lỗi: ${error.message}`, 'error');
    }
}

// ============================================
// Log Functions
// ============================================

function addLog(message, type = 'info') {
    const logContent = document.getElementById('logContent');
    const time = new Date().toLocaleTimeString('vi-VN');
    
    const entry = document.createElement('div');
    entry.className = `log-entry ${type}`;
    entry.innerHTML = `
        <span class="log-time">[${time}]</span>
        <span class="log-message">${message}</span>
    `;
    
    logContent.appendChild(entry);
    logContent.scrollTop = logContent.scrollHeight;
    
    // Keep only last 100 entries
    while (logContent.children.length > 100) {
        logContent.removeChild(logContent.firstChild);
    }
}

function clearLog() {
    document.getElementById('logContent').innerHTML = '';
    addLog('Log đã được xóa', 'info');
}
