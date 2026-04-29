/* 英语学习助手 - 全局工具函数 */

// ============ Toast 通知 ============
const Toast = {
    container: null,

    init() {
        if (!this.container) {
            this.container = document.createElement('div');
            this.container.className = 'toast-container';
            document.body.appendChild(this.container);
        }
    },

    show(message, type = 'info', duration = 3000) {
        this.init();
        const icons = {
            success: '✓',
            error: '✕',
            info: 'ℹ',
        };
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        toast.innerHTML = `<span style="font-size:1.1rem;">${icons[type] || 'ℹ'}</span><span>${message}</span>`;
        this.container.appendChild(toast);
        setTimeout(() => {
            toast.style.animation = 'slideOut 0.3s ease-in forwards';
            setTimeout(() => toast.remove(), 300);
        }, duration);
    },

    success(msg) { this.show(msg, 'success'); },
    error(msg) { this.show(msg, 'error', 4000); },
    info(msg) { this.show(msg, 'info'); },
};

// ============ API 请求封装 ============
const API = {
    async request(method, url, data = null) {
        const opts = {
            method,
            headers: { 'Content-Type': 'application/json' },
        };
        if (data) opts.body = JSON.stringify(data);
        const res = await fetch(url, opts);
        const json = await res.json();
        if (!res.ok) throw new Error(json.error || `请求失败: ${res.status}`);
        return json;
    },

    get: (url) => API.request('GET', url),
    post: (url, data) => API.request('POST', url, data),
    put: (url, data) => API.request('PUT', url, data),
    delete: (url) => API.request('DELETE', url),
};

// ============ TTS 语音播放 ============
const TTS = {
    currentAudio: null,
    currentBtn: null,

    async play(text, btn, voice = null) {
        if (!text) return;

        // 停止当前播放
        if (this.currentAudio) {
            this.currentAudio.pause();
            this.currentAudio = null;
            if (this.currentBtn) {
                this.currentBtn.classList.remove('playing');
                this.currentBtn.innerHTML = TTSIcon;
            }
        }

        if (btn === this.currentBtn) {
            this.currentBtn = null;
            return;
        }

        btn.classList.add('playing');
        this.currentBtn = btn;

        // 获取用户设置的语音
        const settings = JSON.parse(localStorage.getItem('eng_settings') || '{}');
        const selectedVoice = voice || settings.tts_voice || 'en-US-AriaNeural';

        try {
            const res = await API.post('/api/tts/', { text, voice: selectedVoice });
            const audio = new Audio(res.audio_url);
            this.currentAudio = audio;

            audio.onended = () => {
                btn.classList.remove('playing');
                btn.innerHTML = TTSIcon;
                this.currentAudio = null;
                this.currentBtn = null;
            };

            audio.onerror = () => {
                btn.classList.remove('playing');
                btn.innerHTML = TTSIcon;
                Toast.error('播放失败，请检查网络连接');
            };

            await audio.play();
        } catch (e) {
            btn.classList.remove('playing');
            btn.innerHTML = TTSIcon;
            Toast.error('语音生成失败: ' + e.message);
        }
    },
};

const TTSIcon = `<svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
  <path d="M3 9v6h4l5 5V4L7 9H3zm13.5 3c0-1.77-1.02-3.29-2.5-4.03v8.05c1.48-.73 2.5-2.25 2.5-4.02z"/>
</svg>`;

// 全局创建 TTS 按钮
function createTTSBtn(text) {
    const btn = document.createElement('button');
    btn.className = 'tts-btn';
    btn.title = '朗读';
    btn.innerHTML = TTSIcon;
    btn.addEventListener('click', (e) => {
        e.stopPropagation();
        TTS.play(text, btn);
    });
    return btn;
}

// ============ 模态框 ============
const Modal = {
    show(html, onConfirm = null) {
        const overlay = document.createElement('div');
        overlay.className = 'modal-overlay';
        overlay.innerHTML = `<div class="modal">${html}</div>`;
        document.body.appendChild(overlay);

        overlay.addEventListener('click', (e) => {
            if (e.target === overlay) this.close(overlay);
        });

        if (onConfirm) {
            const confirmBtn = overlay.querySelector('[data-confirm]');
            if (confirmBtn) confirmBtn.addEventListener('click', () => {
                onConfirm();
                this.close(overlay);
            });
        }

        const cancelBtn = overlay.querySelector('[data-cancel]');
        if (cancelBtn) cancelBtn.addEventListener('click', () => this.close(overlay));

        return overlay;
    },

    close(overlay) {
        if (overlay) overlay.remove();
    },
};

// ============ 格式化工具 ============
function formatDate(dateStr) {
    return dateStr ? dateStr.slice(0, 16).replace('T', ' ') : '';
}

function formatPercent(n) {
    return typeof n === 'number' ? n.toFixed(1) + '%' : n;
}

// ============ 词根结构高亮渲染 ============
function renderWordStructure(word) {
    const data = word;
    let html = '';
    if (data.prefix) html += `<span class="badge badge-orange" title="前缀">${data.prefix}</span>`;
    if (data.root)   html += `<span class="badge badge-blue" title="词根">${data.root}</span>`;
    if (data.suffix) html += `<span class="badge badge-green" title="后缀">${data.suffix}</span>`;
    return html || `<span class="badge badge-blue">${data.word}</span>`;
}

// ============ 导航高亮 ============
document.addEventListener('DOMContentLoaded', () => {
    const path = window.location.pathname;
    document.querySelectorAll('.navbar-nav a').forEach(a => {
        const href = a.getAttribute('href');
        if (href && href !== '/' && path.startsWith(href)) a.classList.add('active');
        if (href === '/' && path === '/') a.classList.add('active');
    });
});
