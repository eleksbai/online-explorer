/* ============================================================
   Online Explorer - front-end application
   ============================================================ */
(() => {
  'use strict';

  // ---------------------------------------------------------- icons

  const ICONS = {
    panel: '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M9 3v18"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    x: '<path d="M18 6 6 18M6 6l12 12"/>',
    chevron: '<path d="m9 18 6-6-6-6"/>',
    'chevron-down': '<path d="m6 9 6 6 6-6"/>',
    moon: '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    auto: '<circle cx="12" cy="12" r="9"/><path fill="currentColor" stroke="none" d="M12 3a9 9 0 0 0 0 18Z"/>',
    folder: '<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/>',
    'folder-open': '<path d="m6 14 1.5-2.9A2 2 0 0 1 9.24 10H20a2 2 0 0 1 1.94 2.5l-1.54 6a2 2 0 0 1-1.95 1.5H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h3.9a2 2 0 0 1 1.69.9l.81 1.2a2 2 0 0 0 1.67.9H18a2 2 0 0 1 2 2v2"/>',
    file: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/>',
    image: '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.1-3.1a2 2 0 0 0-2.8 0L6 21"/>',
    video: '<path d="m22 8-6 4 6 4V8Z"/><rect x="2" y="6" width="14" height="12" rx="2"/>',
    audio: '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
    pdf: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M8 13h8M8 17h5"/>',
    archive: '<rect x="2" y="4" width="20" height="5" rx="1"/><path d="M4 9v9a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9M10 13h4"/>',
    font: '<path d="M4 7V4h16v3M9 20h6M12 4v16"/>',
    office: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M8 13h8M8 17h8"/>',
    text: '<path d="M17 6.1H3M21 12.1H3M15.1 18H3"/>',
    table: '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M3 15h18M9 3v18M15 3v18"/>',
    braces: '<path d="M8 3H7a2 2 0 0 0-2 2v5a2 2 0 0 1-2 2 2 2 0 0 1 2 2v5c0 1.1.9 2 2 2h1"/><path d="M16 21h1a2 2 0 0 0 2-2v-5c0-1.1.9-2 2-2a2 2 0 0 1-2-2V5a2 2 0 0 0-2-2h-1"/>',
    markdown: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M7 15v-4l2 2 2-2v4M15 11v4M13.5 13.5 15 15l1.5-1.5"/>',
    download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/><path d="M12 15V3"/>',
    edit: '<path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.12 2.12 0 0 1 3 3L12 15l-4 1 1-4Z"/>',
    rename: '<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/>',
    trash: '<path d="M3 6h18"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/><path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><path d="M10 11v6M14 11v6"/>',
    info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>',
    upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m17 8-5-5-5 5"/><path d="M12 3v12"/>',
    copy: '<rect x="8" y="8" width="14" height="14" rx="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/>',
    link: '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
    refresh: '<path d="M21 12a9 9 0 1 1-2.64-6.36"/><path d="M21 3v6h-6"/>',
    save: '<path d="M15.2 3a2 2 0 0 1 1.4.6l3.8 3.8a2 2 0 0 1 .6 1.4V19a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/><path d="M17 21v-7a1 1 0 0 0-1-1H8a1 1 0 0 0-1 1v7"/><path d="M7 3v4a1 1 0 0 0 1 1h7"/>',
    check: '<path d="M20 6 9 17l-5-5"/>',
    alert: '<path d="m21.73 18-8-14a2 2 0 0 0-3.46 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><path d="M12 9v4M12 17h.01"/>',
    external: '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
    play: '<path d="m7 4 13 8-13 8Z"/>',
    folderPlus: '<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/><path d="M12 10v6M9 13h6"/>',
    imageOff: '<path d="M2 2l20 20"/><path d="M9 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-4"/><circle cx="9" cy="9" r="2"/>',
    github: '<path fill="currentColor" stroke="none" d="M12 .5C5.65.5.5 5.65.5 12c0 5.08 3.29 9.39 7.86 10.91.58.11.79-.25.79-.56 0-.28-.01-1.02-.02-2-3.2.7-3.88-1.54-3.88-1.54-.52-1.33-1.28-1.68-1.28-1.68-1.05-.72.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.77 2.7 1.26 3.36.96.1-.75.4-1.26.73-1.55-2.55-.29-5.23-1.28-5.23-5.7 0-1.26.45-2.29 1.19-3.1-.12-.29-.52-1.46.11-3.05 0 0 .97-.31 3.18 1.18a11 11 0 0 1 5.8 0c2.2-1.49 3.17-1.18 3.17-1.18.63 1.59.23 2.76.11 3.05.74.81 1.19 1.84 1.19 3.1 0 4.43-2.69 5.41-5.25 5.69.41.36.78 1.06.78 2.14 0 1.55-.01 2.79-.01 3.17 0 .31.21.68.8.56A11.51 11.51 0 0 0 23.5 12C23.5 5.65 18.35.5 12 .5Z"/>',
    lock: '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    eye: '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/>',
    'eye-off': '<path d="M9.88 4.24A9.7 9.7 0 0 1 12 4c6.5 0 10 7 10 7a13.2 13.2 0 0 1-1.67 2.68"/><path d="M6.61 6.61A13.5 13.5 0 0 0 2 12s3.5 7 10 7a9.7 9.7 0 0 0 5.39-1.61"/><path d="M2 2l20 20"/><path d="M14.12 14.12a3 3 0 1 1-4.24-4.24"/>',
    logo: '<path fill="currentColor" stroke="none" d="M20.5 21h-17A2.5 2.5 0 0 1 1 18.5v-13A2.5 2.5 0 0 1 3.5 3h6.2c.7 0 1.35.35 1.74.94l.62.93c.17.25.45.4.75.4h7.69A2.5 2.5 0 0 1 23 7.77v10.73A2.5 2.5 0 0 1 20.5 21Z"/><path d="m12.6 9.5-2.8 4.2h2.9L11.4 18l4.2-5.3h-3.1l1.4-3.2Z" fill="#fff" stroke="none"/>',
  };

  function icon(name, cls = '') {
    const body = ICONS[name] || ICONS.file;
    return `<svg class="ico ${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}</svg>`;
  }

  function paintIcons(root = document) {
    root.querySelectorAll('[data-icon]').forEach((el) => {
      const name = el.getAttribute('data-icon');
      if (ICONS[name]) el.insertAdjacentHTML('afterbegin', icon(name));
      el.removeAttribute('data-icon');
    });
  }

  // ---------------------------------------------------------- helpers

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

  const ESCAPES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
  function esc(value) {
    return String(value == null ? '' : value).replace(/[&<>"']/g, (c) => ESCAPES[c]);
  }

  function fmtSize(bytes) {
    if (bytes == null) return '—';
    if (bytes < 1024) return `${bytes} B`;
    const units = ['KB', 'MB', 'GB', 'TB'];
    let value = bytes / 1024;
    let index = 0;
    while (value >= 1024 && index < units.length - 1) {
      value /= 1024;
      index += 1;
    }
    return `${value >= 100 ? value.toFixed(0) : value.toFixed(1)} ${units[index]}`;
  }

  const pad = (n) => String(n).padStart(2, '0');

  function fmtDate(ts) {
    if (!ts) return '—';
    const d = new Date(ts * 1000);
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
  }

  function fmtRelative(ts) {
    if (!ts) return '—';
    const diff = Date.now() / 1000 - ts;
    if (diff < 60) return '刚刚';
    if (diff < 3600) return `${Math.floor(diff / 60)} 分钟前`;
    if (diff < 86400) return `${Math.floor(diff / 3600)} 小时前`;
    if (diff < 86400 * 30) return `${Math.floor(diff / 86400)} 天前`;
    return fmtDate(ts).slice(0, 10);
  }

  function extOf(name) {
    const base = String(name).split('/').pop();
    const dot = base.lastIndexOf('.');
    if (dot <= 0) return '';
    return base.slice(dot + 1).toLowerCase();
  }

  function debounce(fn, wait) {
    let timer = null;
    return (...args) => {
      clearTimeout(timer);
      timer = setTimeout(() => fn(...args), wait);
    };
  }

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text);
    }
    const area = document.createElement('textarea');
    area.value = text;
    area.style.position = 'fixed';
    area.style.opacity = '0';
    document.body.appendChild(area);
    area.select();
    let ok = false;
    try {
      ok = document.execCommand('copy');
    } finally {
      area.remove();
    }
    if (!ok) throw new Error('浏览器拒绝了剪贴板写入');
    return Promise.resolve();
  }

  // ---------------------------------------------------------- api

  async function api(path, options = {}) {
    const init = { method: options.method || 'GET', headers: {} };
    if (options.body != null) {
      init.body = options.body;
      init.headers['Content-Type'] = 'application/json';
    }
    const res = await fetch(path, init);
    if (res.status === 401 && path !== '/api/session') handleAuthLost();
    if (!res.ok) {
      let detail = `${res.status} ${res.statusText}`;
      try {
        const payload = await res.json();
        if (payload && payload.detail) {
          detail = typeof payload.detail === 'string' ? payload.detail : JSON.stringify(payload.detail);
        }
      } catch (err) { /* keep default */ }
      const error = new Error(detail);
      error.status = res.status;
      throw error;
    }
    if (res.status === 204) return null;
    return res.json();
  }

  function toast(message, type = 'info', timeout = 3200) {
    const stack = $('#toasts');
    const node = document.createElement('div');
    node.className = `toast ${type}`;
    const ico = type === 'success' ? 'check' : type === 'error' ? 'alert' : 'info';
    node.innerHTML = `${icon(ico)}<span>${esc(message)}</span>`;
    stack.appendChild(node);
    setTimeout(() => {
      node.style.transition = 'opacity .2s';
      node.style.opacity = '0';
      setTimeout(() => node.remove(), 220);
    }, timeout);
  }

  // ---------------------------------------------------------- state

  const DIR_VIEWS = ['list', 'grid'];
  // A tile narrower than TILE_MIN cannot show its name. The server owns one
  // thumbnail size (480px long edge), so TILE_MAX is the widest tile that stays
  // sharp at 2x density - the grid only ever *downscales* the same bytes.
  // TILE_DEFAULT is the tile width a listing starts at when nothing was picked.
  const TILE_MIN = 100;
  const TILE_MAX = 260;
  const TILE_DEFAULT = 160;
  const THUMB_CACHE_LIMIT = 600;
  const NO_THUMB_EXTS = ['heic', 'heif', 'avif'];

  // Preview pane width and how much of a file it renders before asking the
  // user to open the full view.
  const PREVIEW_DEFAULT = 460;
  const PREVIEW_MIN = 280;
  const PREVIEW_LINES = 600;
  const PREVIEW_CHARS = 60000;
  const PREVIEW_DIR_SHOWN = 60;

  const state = {
    roots: [],
    root: null,
    path: '',
    capabilities: { edit: false, upload: false, version: '', max_preview_size: 0 },
    file: null,
    dir: null,
    dirStat: null,
    dirView: 'list',
    tileColumns: null, // picked density; null means "whatever suits the current width"
    editing: false,
    dirty: false,
    editor: null,
    theme: 'system',
    navToken: 0,
    filter: '',
    searchKind: 'name',
    grepMode: 'fast',
    jumpLine: 0,
    selected: null, // listing entry shown in the preview pane
    previewToken: 0, // cancels a preview paint that a newer selection replaced
  };

  const treeState = {
    dirs: new Map(), // `${root}:${path}` -> { status, items, error }
    expanded: new Set(), // `${root}:${path}` for every expanded directory
  };

  const keyOf = (path, root = state.root) => `${root}:${path}`;

  // ---------------------------------------------------------- session auth

  const authState = { required: false, authenticated: true };
  let appStarted = false;

  function updateLockButton() {
    const btn = $('#btn-logout');
    if (btn) btn.hidden = !(authState.required && authState.authenticated);
  }

  function showLogin(message) {
    authState.authenticated = false;
    updateLockButton();
    const screen = $('#login-screen');
    if (!screen) return;
    screen.hidden = false;
    if (message) $('#login-hint').textContent = message;
    const error = $('#login-error');
    error.hidden = true;
    error.textContent = '';
    const input = $('#login-password');
    input.value = '';
    setTimeout(() => { try { input.focus(); } catch (err) { /* ignore */ } }, 30);
  }

  function hideLogin() {
    const screen = $('#login-screen');
    if (screen) screen.hidden = true;
    const error = $('#login-error');
    if (error) { error.hidden = true; error.textContent = ''; }
  }

  function handleAuthLost() {
    if (!authState.required) return;
    const screen = $('#login-screen');
    if (screen && !screen.hidden) return;
    showLogin('会话已失效，请重新输入访问口令。');
  }

  function clearTreeCache() {
    treeState.dirs.clear();
    treeState.expanded.clear();
  }

  async function submitLogin(event) {
    event.preventDefault();
    const input = $('#login-password');
    const error = $('#login-error');
    const submit = $('#login-submit');
    const password = input.value;
    error.hidden = true;
    if (!password) {
      error.textContent = '请输入访问口令。';
      error.hidden = false;
      input.focus();
      return;
    }
    submit.disabled = true;
    try {
      await api('/api/session', { method: 'POST', body: JSON.stringify({ password }) });
      input.value = '';
      authState.authenticated = true;
      updateLockButton();
      hideLogin();
      if (!appStarted) {
        await startApp();
      } else if (!state.editing) {
        clearTreeCache();
        await renderCurrent();
      }
    } catch (err) {
      error.textContent = err.status === 401 ? '口令不正确，请重试。' : `登录失败：${err.message}`;
      error.hidden = false;
      input.select();
    } finally {
      submit.disabled = false;
    }
  }

  async function lockSession() {
    if (state.editing && state.dirty && !window.confirm('当前文件有未保存的修改，锁定将丢失这些修改，继续？')) return;
    try { await api('/api/session', { method: 'DELETE' }); } catch (err) { /* ignore */ }
    authState.authenticated = false;
    updateLockButton();
    state.editing = false;
    state.dirty = false;
    state.file = null;
    state.dir = null;
    state.dirStat = null;
    clearTreeCache();
    closeDrawer();
    closePreview();
    clearSearch(true);
    const tree = $('#tree');
    if (tree) tree.innerHTML = '';
    const viewport = $('#viewport');
    if (viewport) viewport.innerHTML = '';
    const crumbs = $('#breadcrumbs');
    if (crumbs) crumbs.innerHTML = '';
    const actions = $('#toolbar-actions');
    if (actions) actions.innerHTML = '';
    showLogin('已锁定，请输入访问口令继续浏览。');
  }

  // ---------------------------------------------------------- theme

  const THEME_MODES = ['system', 'light', 'dark'];
  const THEME_LABELS = { system: '跟随系统', light: '浅色', dark: '深色' };
  const THEME_ICONS = { system: 'auto', light: 'sun', dark: 'moon' };
  const schemeQuery = window.matchMedia('(prefers-color-scheme: dark)');

  // What is remembered is the *mode*; the attribute always carries one of the two
  // palettes the stylesheet defines, so following the system is resolved here and
  // reacts when the OS switches underneath the page.
  function applyTheme(mode, persist) {
    state.theme = THEME_MODES.indexOf(mode) >= 0 ? mode : 'system';
    const resolved = state.theme === 'system'
      ? (schemeQuery.matches ? 'dark' : 'light')
      : state.theme;
    document.documentElement.setAttribute('data-theme', resolved);
    const btn = $('#btn-theme');
    if (btn) {
      const label = state.theme === 'system'
        ? `${THEME_LABELS.system}（${THEME_LABELS[resolved]}）`
        : THEME_LABELS[state.theme];
      btn.innerHTML = icon(THEME_ICONS[state.theme]);
      btn.title = `主题：${label}，点击切换`;
      btn.setAttribute('aria-label', `主题：${label}`);
    }
    if (persist) storeValue('oe-theme', state.theme);
  }

  function initTheme() {
    applyTheme(readStorage('oe-theme') || 'system', false);
    const onChange = () => { if (state.theme === 'system') applyTheme('system', false); };
    if (schemeQuery.addEventListener) schemeQuery.addEventListener('change', onChange);
    else if (schemeQuery.addListener) schemeQuery.addListener(onChange);
  }

  // ---------------------------------------------------------- sidebar

  const SIDEBAR_DEFAULT = 292;
  const SIDEBAR_MIN = 200;
  const SIDEBAR_MAX = 560;
  const navQuery = window.matchMedia('(max-width: 900px)');

  const isMobileLayout = () => navQuery.matches;

  function readStorage(key) {
    try { return localStorage.getItem(key); } catch (err) { return null; }
  }

  function storeValue(key, value) {
    try { localStorage.setItem(key, String(value)); } catch (err) { /* ignore */ }
  }

  function maxSidebarWidth() {
    return Math.max(SIDEBAR_MIN, Math.min(SIDEBAR_MAX, Math.floor(window.innerWidth * 0.5)));
  }

  function applySidebarWidth(width, persist) {
    const next = Math.round(Math.min(Math.max(width, SIDEBAR_MIN), maxSidebarWidth()));
    document.documentElement.style.setProperty('--sidebar-w', `${next}px`);
    const handle = $('#sidebar-resizer');
    if (handle) {
      handle.setAttribute('aria-valuenow', String(next));
      handle.setAttribute('aria-valuemax', String(maxSidebarWidth()));
    }
    if (persist) storeValue('oe-sidebar-width', next);
    return next;
  }

  function navHidden() {
    const app = document.querySelector('.app');
    return !!(app && app.classList.contains('nav-hidden'));
  }

  function setNavHidden(hidden, persist = true) {
    const app = document.querySelector('.app');
    if (!app) return;
    app.classList.toggle('nav-hidden', hidden);
    const backdrop = $('#sidebar-backdrop');
    if (backdrop) backdrop.hidden = !(isMobileLayout() && !hidden);
    const btn = $('#btn-sidebar');
    if (btn) {
      const label = hidden ? '展开侧栏 (Ctrl+B)' : '折叠侧栏 (Ctrl+B)';
      btn.title = label;
      btn.setAttribute('aria-label', label);
      btn.setAttribute('aria-expanded', String(!hidden));
    }
    if (persist && !isMobileLayout()) storeValue('oe-nav-hidden', hidden ? '1' : '0');
  }

  function toggleNav() {
    setNavHidden(!navHidden());
  }

  function closeNavOnMobile() {
    if (isMobileLayout() && !navHidden()) setNavHidden(true, false);
  }

  function restoreDesktopNav() {
    setNavHidden(readStorage('oe-nav-hidden') === '1', false);
  }

  function initSidebar() {
    const savedWidth = Number.parseFloat(readStorage('oe-sidebar-width') || '');
    let width = applySidebarWidth(Number.isFinite(savedWidth) ? savedWidth : SIDEBAR_DEFAULT, false);

    if (isMobileLayout()) setNavHidden(true, false);
    else restoreDesktopNav();

    const handle = $('#sidebar-resizer');
    if (handle) {
      let startX = 0;
      let startWidth = 0;
      let dragging = false;

      handle.addEventListener('pointerdown', (event) => {
        if (isMobileLayout() || event.button !== 0) return;
        dragging = true;
        startX = event.clientX;
        startWidth = width;
        document.body.classList.add('resizing');
        try { handle.setPointerCapture(event.pointerId); } catch (err) { /* ignore */ }
        event.preventDefault();
      });
      handle.addEventListener('pointermove', (event) => {
        if (!dragging) return;
        width = applySidebarWidth(startWidth + (event.clientX - startX), false);
      });
      const finishDrag = () => {
        if (!dragging) return;
        dragging = false;
        document.body.classList.remove('resizing');
        storeValue('oe-sidebar-width', width);
      };
      handle.addEventListener('pointerup', finishDrag);
      handle.addEventListener('pointercancel', finishDrag);
      handle.addEventListener('lostpointercapture', finishDrag);
      handle.addEventListener('dblclick', () => {
        width = applySidebarWidth(SIDEBAR_DEFAULT, true);
      });
      handle.addEventListener('keydown', (event) => {
        const step = event.key === 'ArrowLeft' ? -16 : event.key === 'ArrowRight' ? 16 : 0;
        if (step) {
          event.preventDefault();
          width = applySidebarWidth(width + step, true);
        } else if (event.key === 'Home') {
          event.preventDefault();
          width = applySidebarWidth(SIDEBAR_DEFAULT, true);
        }
      });
    }

    const backdrop = $('#sidebar-backdrop');
    if (backdrop) backdrop.addEventListener('click', () => setNavHidden(true, false));

    const btn = $('#btn-sidebar');
    if (btn) btn.addEventListener('click', toggleNav);

    const onLayoutChange = () => {
      width = applySidebarWidth(width, false);
      if (isMobileLayout()) setNavHidden(true, false);
      else restoreDesktopNav();
    };
    if (navQuery.addEventListener) navQuery.addEventListener('change', onLayoutChange);
    else if (navQuery.addListener) navQuery.addListener(onLayoutChange);
    window.addEventListener('resize', () => { width = applySidebarWidth(width, false); });
  }

  // ---------------------------------------------------------- routing

  function safeDecode(value) {
    try {
      return decodeURIComponent(value);
    } catch (err) {
      return value;
    }
  }

  function parseLocation() {
    const pathname = location.pathname;
    if (pathname === '/' || pathname === '') return { root: null, path: '' };
    if (pathname.startsWith('/r/')) {
      const rest = pathname.slice(3).split('/');
      const root = safeDecode(rest.shift() || '');
      const path = rest.filter(Boolean).map(safeDecode).join('/');
      return { root, path };
    }
    return { root: null, path: '' };
  }

  function encodePath(path) {
    return String(path).split('/').filter(Boolean).map(encodeURIComponent).join('/');
  }

  function fileUrl(root, path, raw = false) {
    const base = raw ? '/raw/' : '/r/';
    return `${base}${encodeURIComponent(root)}${path ? `/${encodePath(path)}` : ''}`;
  }

  // Versioned /raw URL: the query pins the mtime so a changed file gets a new
  // URL (fresh download) while an unchanged one can stay in the browser cache.
  function rawUrl(path, mtime, query = '') {
    const base = fileUrl(state.root, path, true);
    const params = [];
    if (mtime) params.push(`v=${Number(mtime).toFixed(3)}`);
    if (query) params.push(query);
    return params.length ? `${base}?${params.join('&')}` : base;
  }

  // ---------------------------------------------------------- thumbnails
  //
  // The server fixes the thumbnail size and quality; a request only names the
  // variant and pins the file version. That makes every URL immutable, so the
  // browser cache is the primary layer and this module adds one more in front of
  // it: the <img> element itself, reused across re-renders and navigation.
  //
  // One request per tile, put straight on the element: the page keeps no queue,
  // no timer and no retry. Concurrency is the server's job — it holds a request on
  // a fair decode queue until a slot frees, so a photo directory opens with
  // latency instead of broken tiles, and the browser's own connection limit is
  // the only throttle the client needs.

  const thumbCache = new Map();

  function thumbVariant() {
    const caps = state.capabilities.thumbs;
    if (!caps) return null;
    return caps.type || 'tile';
  }

  function thumbUrl(item) {
    const params = new URLSearchParams({
      root: state.root,
      path: item.path,
      type: thumbVariant() || 'tile',
      v: Number(item.mtime).toFixed(3),
    });
    return `/api/thumb?${params.toString()}`;
  }

  function tileSource(item) {
    const caps = state.capabilities.thumbs;
    if (item.type === 'dir') return null;
    // Browsers rasterize SVG on their own and /raw is already immutable.
    if (item.kind === 'image' && extOf(item.name) === 'svg') return rawUrl(item.path, item.mtime);
    if (!caps) return null;
    // Still images need Pillow, first frames need ffmpeg; either can be missing,
    // and the tile keeps its icon when it is.
    if (item.kind === 'video') return caps.video ? thumbUrl(item) : null;
    if (item.kind !== 'image' || !caps.enabled) return null;
    return NO_THUMB_EXTS.indexOf(extOf(item.name)) < 0 ? thumbUrl(item) : null;
  }

  function syncThumb(el) {
    const box = el.parentElement;
    if (!box) return;
    const failed = el.dataset.failed === '1';
    box.classList.toggle('no-img', failed);
    box.classList.toggle('has-img', !failed && el.complete && el.naturalWidth > 0);
  }

  function tileThumb(item) {
    const src = tileSource(item);
    if (!src) return null;
    const key = `${state.root}|${item.path}|${item.mtime}`;
    const cached = thumbCache.get(key);
    if (cached) return cached;
    const el = document.createElement('img');
    // The browser picks when a tile is worth fetching and how many run at once;
    // the server picks how many it decodes. Nothing has to be coordinated here.
    el.loading = 'lazy';
    el.decoding = 'async';
    el.alt = '';
    el.dataset.thumbKey = key;
    el.addEventListener('load', () => syncThumb(el));
    el.addEventListener('error', () => {
      // Remember it: a file that cannot be tiled must not be asked again on every
      // repaint. A new version changes the key and gets a fresh chance.
      el.dataset.failed = '1';
      syncThumb(el);
    });
    el.src = src;
    thumbCache.set(key, el);
    while (thumbCache.size > THUMB_CACHE_LIMIT) {
      thumbCache.delete(thumbCache.keys().next().value);
    }
    return el;
  }

  // What the listing has to work with. The grid is its own measure: its width
  // already excludes the listing padding, the preview pane and the scrollbar, and its
  // gap comes from the stylesheet instead of a copy of the breakpoints in here.
  function tileRoom() {
    const grid = $('.dir-grid');
    if (!grid) return null;
    const style = getComputedStyle(grid);
    return {
      avail: grid.clientWidth - (parseFloat(style.paddingLeft) || 0) - (parseFloat(style.paddingRight) || 0),
      gap: parseFloat(style.columnGap) || parseFloat(style.gap) || 0,
    };
  }

  // The grid stretches its tiles to fill the row, so a tile width only looks
  // different when it changes the number of columns; the slider therefore counts
  // columns. Both limits come from the room the listing has - the loosest and the
  // densest layout a tile between TILE_MIN and TILE_MAX can make - so every position
  // is a layout worth showing instead of a stretch that appears to do nothing.
  function tileLimits(room) {
    const span = room.avail + room.gap;
    const min = Math.max(1, Math.floor(span / (TILE_MAX + room.gap)));
    return { min, max: Math.max(min, Math.floor(span / (TILE_MIN + room.gap))) };
  }

  function applyTileColumns(persist) {
    const room = tileRoom();
    if (!room) return;
    const limits = tileLimits(room);
    // With nothing picked the listing starts at the tile width it handles best, so a
    // phone opens on two or three readable tiles rather than a desktop leftover.
    const wanted = state.tileColumns
      || Math.round((room.avail + room.gap) / (TILE_DEFAULT + room.gap));
    const columns = Math.min(limits.max, Math.max(limits.min, wanted));
    // The widest tile that still fits `columns` of them: one pixel wider and the last
    // one wraps, which is the whole layout.
    const width = Math.max(TILE_MIN, Math.min(TILE_MAX, Math.floor((room.avail - (columns - 1) * room.gap) / columns)));
    document.documentElement.style.setProperty('--tile-min', `${width}px`);
    const slider = $('#tile-size');
    if (slider) {
      slider.min = String(limits.min);
      slider.max = String(limits.max);
      slider.step = '1';
      slider.value = String(columns);
      slider.title = `缩略图大小：${columns} 列`;
    }
    // A picked density is a column count, which survives a resized window; an
    // unpicked one keeps following the width.
    if (persist) {
      state.tileColumns = columns;
      storeValue('oe-tile-columns', columns);
    }
  }

  function applyDirView(view, options = {}) {
    if (DIR_VIEWS.indexOf(view) < 0 || (state.dirView === view && options.force !== true)) return;
    state.dirView = view;
    storeValue('oe-dir-view', view);
    // Re-paint from the listing that is already in memory: no new request.
    if (state.dirStat) renderToolbar(state.dirStat);
    if (state.dir) paintListing(state.dir);
  }

  function initDirView() {
    const savedView = readStorage('oe-dir-view');
    if (DIR_VIEWS.indexOf(savedView) >= 0) state.dirView = savedView;
    const savedColumns = Number.parseInt(readStorage('oe-tile-columns') || '', 10);
    if (Number.isFinite(savedColumns) && savedColumns > 0) state.tileColumns = savedColumns;
    // The limits follow the width of the listing, so a resized window moves them
    // (the grid itself reflows on its own and keeps the scroll position).
    window.addEventListener('resize', debounce(() => applyTileColumns(false), 120));
  }

  function dirViewControls() {
    const labels = { list: '列表', grid: '网格' };
    const hints = { list: '列表视图', grid: '网格视图（图片显示缩略图）' };
    const seg = DIR_VIEWS.map((view) => (
      `<button type="button" data-view="${view}" class="${state.dirView === view ? 'active' : ''}" ` +
      `title="${hints[view]}" aria-pressed="${state.dirView === view}">${labels[view]}</button>`
    )).join('');
    const density = state.dirView === 'grid'
      ? '<span class="tool-sep"></span><span class="tile-size">' +
        // The listing has to be on screen before its width - and with it the limits
        // and the starting position - can be measured.
        '<input type="range" id="tile-size" min="1" max="1" step="1" value="1" ' +
        'title="缩略图大小" aria-label="缩略图大小"></span>'
      : '';
    return `<span class="seg dir-view-seg">${seg}</span>${density}`;
  }

  function updateHistory(root, path, replace) {
    const url = fileUrl(root, path);
    if (replace) history.replaceState({ root, path }, '', url);
    else history.pushState({ root, path }, '', url);
  }

  function setDocumentTitle(path) {
    const rel = String(path || '').replace(/^\/+|\/+$/g, '');
    document.title = rel || 'Online Explorer';
  }

  async function navigate(root, path, options = {}) {
    if (!root) root = state.roots[0] ? state.roots[0].name : null;
    if (!root) return;
    path = String(path || '').replace(/^\/+|\/+$/g, '');
    if (state.editing && state.dirty) {
      if (!window.confirm('当前文件有未保存的修改，确定要离开吗？')) return;
    }
    // Navigating abandons the listing, so the preview has nothing to show.
    closePreview();
    state.root = root;
    state.path = path;
    state.editing = false;
    state.dirty = false;
    state.file = null;
    state.dir = null;
    state.dirStat = null;
    state.jumpLine = Number(options.line) || 0;
    updateHistory(root, path, options.replace);
    syncRootTabs();
    await renderCurrent();
    closeNavOnMobile();
  }

  function parentOf(path) {
    if (!path) return '';
    const idx = path.lastIndexOf('/');
    return idx === -1 ? '' : path.slice(0, idx);
  }

  // ---------------------------------------------------------- tree

  // The sidebar lists every mounted root at once, so each helper takes the
  // root explicitly instead of assuming the active one.

  function dirCache(root, path) {
    return treeState.dirs.get(keyOf(path, root));
  }

  async function loadDir(root, path, force = false) {
    const key = keyOf(path, root);
    const cached = treeState.dirs.get(key);
    if (cached && cached.status === 'ready' && !force) return cached.items;
    if (cached && cached.status === 'loading') return cached.items || [];
    treeState.dirs.set(key, { status: 'loading', items: cached ? cached.items : [] });
    renderTree();
    try {
      const query = `?root=${encodeURIComponent(root)}&path=${encodeURIComponent(path)}`;
      const data = await api(`/api/list${query}`);
      treeState.dirs.set(key, { status: 'ready', items: data.items });
    } catch (err) {
      treeState.dirs.set(key, { status: 'error', items: [], error: err.message });
    }
    renderTree();
    return (treeState.dirs.get(key) || {}).items || [];
  }

  function invalidateDir(path) {
    treeState.dirs.delete(keyOf(path));
  }

  async function ensureExpanded(root, path, includeSelf) {
    // The root is a node itself; keep it open for the mount being visited.
    treeState.expanded.add(keyOf('', root));
    const segments = String(path).split('/').filter(Boolean);
    const limit = includeSelf ? segments.length : segments.length - 1;
    await loadDir(root, '');
    let current = '';
    for (let i = 0; i < limit; i += 1) {
      current = current ? `${current}/${segments[i]}` : segments[i];
      treeState.expanded.add(keyOf(current, root));
      await loadDir(root, current);
    }
    renderTree();
  }

  function matchesFilter(name) {
    if (!state.filter) return true;
    return String(name).toLowerCase().includes(state.filter);
  }

  function renderTree() {
    const container = $('#tree');
    if (!container) return;
    const fragment = document.createDocumentFragment();
    state.roots.forEach((root) => {
      fragment.appendChild(
        buildTreeNode({ name: root.name, path: '', type: 'dir', kind: 'dir' }, 0, root.name, true),
      );
    });
    container.replaceChildren(fragment);
    bindTreeEvents();
    highlightActive();
  }

  function bindTreeEvents() {
    $$('.tree-row', $('#tree')).forEach((row) => {
      row.addEventListener('click', (event) => {
        const root = row.dataset.nodeRoot;
        const isDir = row.dataset.type === 'dir';
        const path = row.dataset.path;
        // Modified clicks on the link fall through to the browser so that
        // Ctrl/⌘-click and "open in new tab" keep their native behaviour.
        const modified = event.metaKey || event.ctrlKey || event.shiftKey || event.altKey;
        if (event.target.closest('.tree-link') && modified) return;
        event.preventDefault();
        if (isDir && event.target.closest('.twisty')) {
          // The twisty only collapses/expands the branch; it never navigates.
          event.stopPropagation();
          toggleDir(root, path);
          return;
        }
        // Clicking the row opens the directory and reloads it; the tree
        // expands along the way through renderDirView -> ensureExpanded.
        navigate(root, path);
      });
    });
  }

  function buildTreeNode(item, depth, root, isRoot) {
    const wrapper = document.createElement('div');
    wrapper.className = isRoot ? 'tree-node tree-root' : 'tree-node';
    wrapper.setAttribute('role', 'treeitem');

    const row = document.createElement('div');
    row.className = 'tree-row';
    row.style.setProperty('--depth', depth);
    row.dataset.path = item.path;
    row.dataset.type = item.type;
    row.dataset.nodeRoot = root;
    if (isRoot) row.dataset.root = '1';

    const expanded = treeState.expanded.has(keyOf(item.path, root));
    const isDir = item.type === 'dir';
    const twisty = isDir
      ? `<button class="twisty ${expanded ? 'open' : ''}" data-twisty title="${expanded ? '收起' : '展开'}">${icon('chevron')}</button>`
      : '<span class="twisty leaf"></span>';
    const rowIcon = isRoot
      ? `<span class="file-ico" style="color:var(--folder)">${icon(root === state.root ? 'folder-open' : 'folder')}</span>`
      : fileIcon(item);
    // The label is a real link so the browser context menu can open the
    // node in a new tab; clicks are intercepted to stay inside the SPA.
    const href = fileUrl(root, item.path);
    row.innerHTML = `${twisty}<a class="tree-link" href="${href}" draggable="false">${rowIcon}<span class="tree-name">${esc(item.name)}</span></a>`;
    wrapper.appendChild(row);

    if (isDir && expanded) {
      const entry = dirCache(root, item.path);
      const children = document.createElement('div');
      children.setAttribute('role', 'group');
      if (!entry || entry.status === 'loading') {
        children.innerHTML = '<div class="tree-loading">加载中…</div>';
      } else if (entry.status === 'error') {
        children.innerHTML = `<div class="tree-empty">${esc(entry.error || '无法读取目录')}</div>`;
      } else if (!entry.items.length) {
        children.innerHTML = '<div class="tree-empty">空目录</div>';
      } else {
        const visible = entry.items.filter((child) => matchesFilter(child.name));
        if (!visible.length) {
          children.innerHTML = '<div class="tree-empty">无匹配项</div>';
        } else {
          visible.forEach((child) => children.appendChild(buildTreeNode(child, depth + 1, root, false)));
        }
      }
      wrapper.appendChild(children);
    }
    return wrapper;
  }

  function highlightActive() {
    $$('.tree-row', $('#tree')).forEach((row) => {
      const active = row.dataset.nodeRoot === state.root && row.dataset.path === state.path;
      row.classList.toggle('active', active);
    });
  }

  function revealActiveRow() {
    const row = $$('.tree-row', $('#tree')).find(
      (el) => el.dataset.nodeRoot === state.root && el.dataset.path === state.path,
    );
    if (row) row.scrollIntoView({ block: 'nearest' });
  }

  async function toggleDir(root, path, forceOpen) {
    const key = keyOf(path, root);
    const isOpen = treeState.expanded.has(key);
    const shouldOpen = forceOpen === undefined ? !isOpen : forceOpen;
    if (shouldOpen) {
      treeState.expanded.add(key);
      // Always refresh on expand so changes made outside the browser show up.
      await loadDir(root, path, true);
      renderTree();
    } else {
      treeState.expanded.delete(key);
      renderTree();
    }
  }

  // ---------------------------------------------------------- file icons

  const EXT_META = {
    js: ['JS', '#b58900'], mjs: ['MJS', '#b58900'], cjs: ['CJS', '#b58900'], jsx: ['JSX', '#0284c7'],
    ts: ['TS', '#2563eb'], tsx: ['TSX', '#2563eb'], vue: ['VUE', '#059669'], svelte: ['SVELTE', '#e11d48'],
    py: ['PY', '#0369a1'], pyi: ['PYI', '#0369a1'], ipynb: ['IPYNB', '#ea580c'],
    html: ['HTML', '#dc2626'], htm: ['HTML', '#dc2626'], css: ['CSS', '#7c3aed'], scss: ['SCSS', '#be185d'],
    less: ['LESS', '#4c1d95'], json: ['JSON', '#64748b'], jsonc: ['JSON', '#64748b'], geojson: ['GEO', '#16a34a'],
    md: ['MD', '#0891b2'], markdown: ['MD', '#0891b2'], mdx: ['MDX', '#0891b2'],
    yml: ['YML', '#a16207'], yaml: ['YAML', '#a16207'], toml: ['TOML', '#9a3412'], xml: ['XML', '#65a30d'],
    ini: ['INI', '#6b7280'], cfg: ['CFG', '#6b7280'], conf: ['CONF', '#6b7280'], env: ['ENV', '#a16207'],
    sh: ['SH', '#15803d'], bash: ['BASH', '#15803d'], zsh: ['ZSH', '#15803d'], fish: ['FISH', '#15803d'],
    ps1: ['PS1', '#1d4ed8'], bat: ['BAT', '#475569'], cmd: ['CMD', '#475569'],
    java: ['JAVA', '#c2410c'], kt: ['KT', '#7e22ce'], kts: ['KTS', '#7e22ce'], scala: ['SCALA', '#b91c1c'],
    c: ['C', '#475569'], h: ['H', '#475569'], cc: ['C++', '#be123c'], cpp: ['C++', '#be123c'], hpp: ['HPP', '#be123c'],
    cs: ['C#', '#512da8'], go: ['GO', '#0891b2'], rs: ['RS', '#b45309'], rb: ['RB', '#be123c'],
    php: ['PHP', '#4f46e5'], swift: ['SWIFT', '#ea580c'], dart: ['DART', '#0e7490'], lua: ['LUA', '#1e3a8a'],
    r: ['R', '#1d4ed8'], sql: ['SQL', '#b45309'], graphql: ['GQL', '#d946ef'], proto: ['PROTO', '#64748b'],
    txt: ['TXT', '#94a3b8'], text: ['TXT', '#94a3b8'], log: ['LOG', '#94a3b8'], csv: ['CSV', '#059669'],
    tsv: ['TSV', '#059669'], diff: ['DIFF', '#64748b'], patch: ['PATCH', '#64748b'], lock: ['LOCK', '#64748b'],
    dockerfile: ['DOCKER', '#0284c7'], makefile: ['MAKE', '#64748b'], gitignore: ['GIT', '#f97316'],
    license: ['LIC', '#64748b'], readme: ['README', '#64748b'],
  };

  const KIND_ICONS = {
    image: ['image', '#22a06b'],
    video: ['video', '#7c3aed'],
    audio: ['audio', '#d97706'],
    pdf: ['pdf', '#dc2626'],
    archive: ['archive', '#ca8a04'],
    font: ['font', '#0891b2'],
    office: ['office', '#2563eb'],
    markdown: ['markdown', '#0891b2'],
    json: ['braces', '#64748b'],
    csv: ['table', '#059669'],
  };

  function fileIcon(item) {
    if (item.type === 'dir') {
      return `<span class="file-ico" style="color:var(--folder)">${icon('folder')}</span>`;
    }
    const kind = item.kind || 'file';
    const mapped = KIND_ICONS[kind];
    if (mapped) {
      return `<span class="file-ico" style="color:${mapped[1]}">${icon(mapped[0])}</span>`;
    }
    const ext = extOf(item.name);
    const meta = EXT_META[ext];
    if (meta) {
      return `<span class="file-ico"><span class="ext-badge" style="--badge-bg:${meta[1]}">${esc(meta[0].slice(0, 5))}</span></span>`;
    }
    if (kind === 'text' || kind === 'code') {
      return `<span class="file-ico" style="color:var(--text-faint)">${icon('text')}</span>`;
    }
    return `<span class="file-ico" style="color:var(--text-faint)">${icon('file')}</span>`;
  }

  // ---------------------------------------------------------- shell chrome

  function syncRootTabs() {
    const container = $('#root-tabs');
    container.innerHTML = '';
    state.roots.forEach((root) => {
      const btn = document.createElement('button');
      btn.className = `root-tab${root.name === state.root ? ' active' : ''}`;
      btn.title = root.path || root.name;
      btn.innerHTML = `${icon(root.name === state.root ? 'folder-open' : 'folder')}<span>${esc(root.name)}</span>`;
      btn.addEventListener('click', () => navigate(root.name, ''));
      container.appendChild(btn);
    });
  }

  function syncBadges() {
    const badge = $('#badge-mode');
    const caps = state.capabilities;
    const parts = [];
    if (caps.edit) parts.push('可编辑');
    if (caps.upload) parts.push('可上传');
    if (parts.length) {
      badge.hidden = false;
      badge.textContent = parts.join(' · ');
    } else {
      badge.hidden = true;
    }
    $('#side-version').textContent = `v${caps.version || ''}`;
    $('#roots-count').textContent = `${state.roots.length} 个目录`;
  }

  // ---------------------------------------------------------- rendering
  const MAX_RENDER_LINES = 5000;
  const MAX_RENDER_CHARS = 800000;
  const TEXT_CHUNK_LINES = 2000;
  const TEXT_CHUNK_MAX_LINES = 100000;
  const TEXT_CHUNK_MAX_CHARS = 8000000;

  function errorCard(message, retry) {
    return `<div class="error-card">${icon('alert')}<h3>出错了</h3><p>${esc(message)}</p>` +
      (retry ? '<button class="btn primary" data-retry>重试</button>' : '') + '</div>';
  }

  function bindRetry(container) {
    const btn = container.querySelector('[data-retry]');
    if (btn) btn.addEventListener('click', () => renderCurrent());
  }

  async function renderCurrent() {
    const token = ++state.navToken;
    closePreview();
    setDocumentTitle(state.path);
    renderBreadcrumbs(null);
    renderToolbar(null);
    const viewport = $('#viewport');
    viewport.innerHTML = '<div class="viewer-loading"><div class="spinner"></div><span>加载中…</span></div>';
    try {
      const query = `?root=${encodeURIComponent(state.root)}&path=${encodeURIComponent(state.path)}`;
      const stat = await api(`/api/stat${query}`);
      if (token !== state.navToken) return;
      if (stat.type === 'dir') await renderDirView(stat, token);
      else await renderFileView(stat, token);
    } catch (err) {
      if (token !== state.navToken) return;
      viewport.innerHTML = errorCard(err.message, true);
      bindRetry(viewport);
    }
  }

  function renderBreadcrumbs(type) {
    const nav = $('#breadcrumbs');
    const segments = state.path.split('/').filter(Boolean);
    const items = [{ name: state.root, path: '', icon: 'folder' }];
    let current = '';
    segments.forEach((segment) => {
      current = current ? `${current}/${segment}` : segment;
      items.push({ name: segment, path: current });
    });
    nav.innerHTML = items.map((item, index) => {
      const last = index === items.length - 1;
      let lead = '';
      if (index === 0) lead = icon('folder');
      else if (last && type === 'file') lead = fileIcon({ name: item.name, type: 'file', kind: state.file ? state.file.kind : '' });
      const sep = index ? `<span class="crumb-sep">${icon('chevron')}</span>` : '';
      return `${sep}<button class="crumb${last ? ' current' : ''}" data-path="${esc(item.path)}" data-index="${index}">${lead}<span>${esc(item.name)}</span></button>`;
    }).join('');
    nav.querySelectorAll('.crumb:not(.current)').forEach((btn) => {
      btn.addEventListener('click', () => navigate(state.root, btn.dataset.path));
    });
    scrollBreadcrumbs();
  }

  function scrollBreadcrumbs() {
    const nav = $('#breadcrumbs');
    if (!nav) return;
    nav.scrollLeft = nav.scrollWidth;
    requestAnimationFrame(() => { nav.scrollLeft = nav.scrollWidth; });
  }

  const TEXT_KINDS = ['code', 'text', 'markdown', 'json', 'csv', 'html'];

  function canEdit(stat) {
    if (!state.capabilities.edit || !stat || stat.type !== 'file') return false;
    if (stat.size > Math.min(state.capabilities.max_preview_size || 0, MAX_RENDER_CHARS)) return false;
    return TEXT_KINDS.includes(stat.kind);
  }

  function renderToolbar(stat) {
    const actions = $('#toolbar-actions');
    const parts = [];
    const add = (name, label, action, extra = '') => {
      parts.push(`<button class="tool-btn ${extra}" data-action="${action}" title="${label}">${icon(name)}<span class="label">${label}</span></button>`);
    };
    if (stat && stat.type === 'dir') parts.push(dirViewControls());
    if (stat && stat.type === 'dir' && state.capabilities.upload) add('upload', '上传', 'upload');
    if (stat && stat.type === 'dir' && state.capabilities.edit && !state.editing) add('folderPlus', '新建文件夹', 'new-folder');
    if (stat && stat.type === 'file') {
      add('download', '下载', 'download');
      add('copy', '复制', 'copy-content');
      if (canEdit(stat)) {
        add('edit', '编辑', 'edit', state.editing ? 'on' : '');
      }
      if (canRename(stat)) add('rename', '重命名', 'rename');
      if (canDelete(stat)) add('delete', '删除', 'delete', 'danger');
      add('info', '属性', 'info');
    } else if (stat && stat.type === 'dir') {
      if (canRename(stat)) add('rename', '重命名', 'rename');
      if (canDelete(stat)) add('delete', '删除', 'delete', 'danger');
      add('info', '属性', 'info');
    }
    add('link', '链接', 'copy-link');
    add('refresh', '刷新', 'refresh');
    actions.innerHTML = parts.join('');
    actions.querySelectorAll('[data-action]').forEach((btn) => {
      btn.addEventListener('click', () => handleToolbarAction(btn.dataset.action, stat));
    });
    actions.querySelectorAll('[data-view]').forEach((btn) => {
      btn.addEventListener('click', () => applyDirView(btn.dataset.view));
    });
    const tileSlider = $('#tile-size');
    if (tileSlider) {
      tileSlider.addEventListener('input', () => {
        state.tileColumns = Number(tileSlider.value);
        applyTileColumns(true);
      });
    }
    scrollBreadcrumbs();
  }

  function handleToolbarAction(action, stat) {
    if (action === 'download') {
      window.location.href = rawUrl(stat.path, stat.mtime, 'download=1');
    } else if (action === 'edit') {
      if (!state.editing) {
        startEditing();
      } else if (!state.dirty) {
        exitEditing();
      } else if (window.confirm('内容已修改，是否保存？')) {
        saveEditor();
      } else {
        // "No" means leave the editor without saving.
        exitEditing();
      }
    } else if (action === 'copy-content') {
      copyFileContent(stat);
    } else if (action === 'rename') {
      renameEntry(stat);
    } else if (action === 'delete') {
      deleteEntry(stat);
    } else if (action === 'info') {
      openInfo(state.path);
    } else if (action === 'copy-link') {
      copyText(location.href).then(() => toast('链接已复制', 'success')).catch(() => toast('复制失败', 'error'));
    } else if (action === 'refresh') {
      // Refreshing leaves the editor, so drop the editing state first; the
      // viewport is rebuilt as a preview below.
      if (state.editing && state.dirty && !window.confirm('放弃未保存的修改？')) return;
      state.editing = false;
      state.dirty = false;
      state.editor = null;
      // Drop the tree cache for the visible directory (or the file's parent)
      // so the sidebar is re-fetched together with the main view.
      const dir = state.file ? parentOf(state.path) : state.path;
      invalidateDir(dir);
      renderCurrent();
    } else if (action === 'upload') {
      $('#file-input').click();
    } else if (action === 'new-folder') {
      createFolder();
    }
  }

  async function copyFileContent(stat) {
    if (!stat || stat.type !== 'file') return;
    // While editing, copy what is on screen (including unsaved edits).
    if (state.editing) {
      const textarea = $('.editor-area');
      if (textarea) {
        try {
          await copyText(textarea.value);
          toast('内容已复制', 'success');
        } catch (err) {
          toast(`复制失败：${err.message}`, 'error', 5000);
        }
        return;
      }
    }
    try {
      if (stat.kind === 'image') {
        await copyImage();
        toast('图片已复制', 'success');
        return;
      }
      // Fetch the raw file in the browser so copying needs no API support.
      const res = await fetch(rawUrl(stat.path, stat.mtime));
      if (res.status === 401) {
        handleAuthLost();
        throw new Error('登录状态已失效');
      }
      if (!res.ok) throw new Error(`读取文件失败 (${res.status})`);
      if (!TEXT_KINDS.includes(stat.kind)) throw new Error('浏览器不支持复制该文件类型');
      await copyText(await res.text());
      toast('内容已复制', 'success');
    } catch (err) {
      toast(`复制失败：${err.message || '未知错误'}`, 'error', 5000);
    }
  }

  // Copy the image straight from the <img> already on screen: the bitmap is
  // decoded, and the clipboard only accepts PNG, so a canvas round-trip is all
  // that is needed.
  async function copyImage() {
    const img = $('.media-stage img');
    if (!img) throw new Error('图片尚未加载完成');
    if (!window.ClipboardItem || !navigator.clipboard) {
      throw new Error('当前环境无法访问剪贴板（需 HTTPS 或 localhost）');
    }
    if (!img.complete) await img.decode();
    if (!img.naturalWidth || !img.naturalHeight) throw new Error('图片尚未加载完成');
    const canvas = document.createElement('canvas');
    canvas.width = img.naturalWidth;
    canvas.height = img.naturalHeight;
    canvas.getContext('2d').drawImage(img, 0, 0);
    const png = await new Promise((resolve) => canvas.toBlob(resolve, 'image/png'));
    if (!png) throw new Error('图片转换失败');
    await navigator.clipboard.write([new ClipboardItem({ 'image/png': png })]);
  }

  function statusBar(stat, chips = []) {
    const bar = document.createElement('div');
    bar.className = 'viewer-status';
    const chipHtml = chips.filter(Boolean).map((chip) => {
      if (typeof chip === 'object' && chip.warn) return `<span class="status-chip warn">${esc(chip.text)}</span>`;
      return `<span class="status-chip">${esc(chip)}</span>`;
    }).join('');
    bar.innerHTML = `${chipHtml}<span class="spacer"></span>` +
      `<span>${esc(fmtSize(stat.size))}</span>` +
      `<span title="${esc(fmtDate(stat.mtime))}">修改于 ${esc(fmtRelative(stat.mtime))}</span>`;
    return bar;
  }

  function dirActions(item) {
    return (item.type === 'file'
      ? `<button class="icon-btn" data-act="download" title="下载">${icon('download')}</button>`
      : '') +
      (state.capabilities.edit
        ? `<button class="icon-btn" data-act="rename" title="重命名">${icon('rename')}</button>` +
          `<button class="icon-btn danger" data-act="delete" title="删除">${icon('trash')}</button>`
        : '') +
      `<button class="icon-btn" data-act="info" title="属性">${icon('info')}</button>`;
  }

  function dirEntryMarkup(item) {
    const shared = `data-role="entry" tabindex="0" data-path="${esc(item.path)}" data-type="${item.type}"`;
    if (state.dirView !== 'grid') {
      return `<div class="file-row" ${shared}>` +
        `<div class="fr-name">${fileIcon(item)}<span class="fr-name-text">${esc(item.name)}</span></div>` +
        `<span class="fr-size">${item.type === 'dir' ? '—' : esc(fmtSize(item.size))}</span>` +
        `<span class="fr-time" title="${esc(fmtDate(item.mtime))}">${esc(fmtRelative(item.mtime))}</span>` +
        `<span class="fr-actions">${dirActions(item)}</span>` +
        '</div>';
    }
    // Images and videos get an empty slot that paintListing fills from the
    // thumbnail cache; a video keeps a play glyph over its first frame.
    const preview = item.kind === 'image' || item.kind === 'video';
    const badge = item.kind === 'video' ? '<i class="ft-play" aria-hidden="true"></i>' : '';
    const slot = preview
      ? `<div class="ft-thumb${item.kind === 'video' ? ' is-video' : ''}" data-thumb="${esc(item.path)}">${fileIcon(item)}${badge}</div>`
      : `<div class="ft-thumb no-img">${fileIcon(item)}</div>`;
    return `<div class="file-tile" ${shared}>` +
      slot +
      `<div class="ft-name" title="${esc(item.name)}">${esc(item.name)}</div>` +
      `<span class="ft-cap">${item.type === 'dir' ? '—' : esc(fmtSize(item.size))}</span>` +
      `<span class="ft-actions">${dirActions(item)}</span>` +
      '</div>';
  }

  // Header row of the list view; its grid tracks match .file-row through
  // --list-cols so the titles stay above their columns.
  function dirColumns() {
    return '<div class="dir-cols" aria-hidden="true"><span class="dc-name">名称</span>' +
      '<span class="dc-size">大小</span><span class="dc-time">修改时间</span>' +
      '<span class="dc-actions"></span></div>';
  }

  function bindDirEntries(viewport, data) {
    viewport.querySelectorAll('[data-thumb]').forEach((slot) => {
      const item = data.items.find((entry) => entry.path === slot.dataset.thumb);
      const el = item ? tileThumb(item) : null;
      if (!el) {
        slot.classList.add('no-img');
        return;
      }
      slot.appendChild(el);
      syncThumb(el);
    });
    const itemOf = (row) => data.items.find((entry) => entry.path === row.dataset.path);
    viewport.querySelectorAll('[data-role="entry"]').forEach((row) => {
      const open = () => navigate(state.root, row.dataset.path);
      // A single click only selects the entry and previews it on the right;
      // opening takes a double click. `detail > 1` is the second click of a
      // pair, dropped so the pane never flashes just before navigating.
      row.addEventListener('click', (event) => {
        if (event.detail > 1) return;
        previewEntry(itemOf(row));
      });
      row.addEventListener('dblclick', open);
      row.addEventListener('keydown', (event) => {
        if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault();
          open();
        }
      });
      row.querySelectorAll('[data-act]').forEach((btn) => {
        btn.addEventListener('click', (event) => {
          // The preview pane takes width on the first click, shifting these
          // buttons under the pointer, so the second click of a pair must not
          // fire an action while the row is being opened.
          if (event.detail > 1) return;
          event.stopPropagation();
          if (btn.dataset.act === 'info') openInfo(row.dataset.path);
          else if (btn.dataset.act === 'rename') {
            const item = data.items.find((entry) => entry.path === row.dataset.path);
            if (item) renameEntry(item);
          } else if (btn.dataset.act === 'delete') {
            const item = data.items.find((entry) => entry.path === row.dataset.path);
            if (item) deleteEntry(item);
          } else if (btn.dataset.act === 'download') {
            const item = data.items.find((entry) => entry.path === row.dataset.path);
            window.location.href = rawUrl(row.dataset.path, item ? item.mtime : null, 'download=1');
          }
        });
      });
    });
  }

  function paintListing(data) {
    const dirs = data.items.filter((item) => item.type === 'dir').length;
    const files = data.items.length - dirs;
    const grid = state.dirView === 'grid';
    const viewport = $('#viewport');
    viewport.innerHTML = `<div class="dir-view">` +
      `<div class="dir-head"><span class="dir-title">${icon('folder-open')} ${dirs} 个文件夹 · ${files} 个文件</span>` +
      `<span>${esc(state.path || state.root)}</span></div>` +
      (grid || !data.items.length ? '' : dirColumns()) +
      (data.items.length
        ? `<div class="${grid ? 'dir-grid' : 'dir-list'}">${data.items.map(dirEntryMarkup).join('')}</div>`
        : `<div class="empty-state">${icon('folder')}<strong>这个目录是空的</strong><p>${state.capabilities.upload ? '把文件拖到这里，或点击右上角的「新建文件夹」「上传」按钮。' : '启动时加上 --edit 就可以在这里上传文件或新建文件夹。'}</p></div>`) +
      '</div>';
    // Needs the fresh grid in the document: its width is what gets measured.
    applyTileColumns(false);
    bindDirEntries(viewport, data);
    syncSelection();
  }

  async function renderDirView(stat, token) {
    const query = `?root=${encodeURIComponent(state.root)}&path=${encodeURIComponent(state.path)}`;
    const data = await api(`/api/list${query}`);
    if (token !== state.navToken) return;
    state.dir = data;
    state.dirStat = stat;
    // Keep the sidebar in sync with what the listing just fetched from disk.
    treeState.dirs.set(keyOf(state.path, state.root), { status: 'ready', items: data.items });
    renderTree();
    setDocumentTitle(state.path);
    renderBreadcrumbs('dir');
    renderToolbar(stat);
    paintListing(data);

    await ensureExpanded(state.root, state.path, true);
    if (token === state.navToken) {
      highlightActive();
      revealActiveRow();
    }
  }

  // ---------------------------------------------------------- preview pane
  //
  // The listing owns the full content width until something is picked. A click
  // selects an entry and previews it in the pane on the right, which squeezes
  // the listing to the left; only a double click (or the pane's open button)
  // leaves the directory. The tree keeps navigating on a single click.

  let previewWidth = PREVIEW_DEFAULT;

  function previewMaxWidth() {
    const split = $('#split');
    const total = split ? split.clientWidth : window.innerWidth;
    return Math.max(PREVIEW_MIN, Math.min(Math.round(total * 0.68), total - 320));
  }

  function applyPreviewWidth(width, persist) {
    const next = Math.round(Math.min(Math.max(width, PREVIEW_MIN), previewMaxWidth()));
    previewWidth = next;
    document.documentElement.style.setProperty('--preview-w', `${next}px`);
    const handle = $('#preview-resizer');
    if (handle) {
      handle.setAttribute('aria-valuenow', String(next));
      handle.setAttribute('aria-valuemax', String(previewMaxWidth()));
    }
    if (persist) storeValue('oe-preview-width', next);
    // The listing just gave up (or got back) width, which moves its tile limits.
    applyTileColumns(false);
    return next;
  }

  function initPreview() {
    const saved = Number.parseFloat(readStorage('oe-preview-width') || '');
    applyPreviewWidth(Number.isFinite(saved) ? saved : PREVIEW_DEFAULT, false);

    const handle = $('#preview-resizer');
    if (handle) {
      let startX = 0;
      let startWidth = 0;
      let dragging = false;

      handle.addEventListener('pointerdown', (event) => {
        if (event.button !== 0) return;
        dragging = true;
        startX = event.clientX;
        startWidth = previewWidth;
        document.body.classList.add('resizing-preview');
        try { handle.setPointerCapture(event.pointerId); } catch (err) { /* ignore */ }
        event.preventDefault();
      });
      handle.addEventListener('pointermove', (event) => {
        if (!dragging) return;
        // The pane sits on the right, so dragging left makes it wider.
        applyPreviewWidth(startWidth - (event.clientX - startX), false);
      });
      const finishDrag = () => {
        if (!dragging) return;
        dragging = false;
        document.body.classList.remove('resizing-preview');
        storeValue('oe-preview-width', previewWidth);
      };
      handle.addEventListener('pointerup', finishDrag);
      handle.addEventListener('pointercancel', finishDrag);
      handle.addEventListener('lostpointercapture', finishDrag);
      handle.addEventListener('dblclick', () => applyPreviewWidth(PREVIEW_DEFAULT, true));
      handle.addEventListener('keydown', (event) => {
        const step = event.key === 'ArrowLeft' ? 24 : event.key === 'ArrowRight' ? -24 : 0;
        if (step) {
          event.preventDefault();
          applyPreviewWidth(previewWidth + step, true);
        }
      });
    }

    const onLayoutChange = () => {
      // Below the mobile breakpoint a tap opens directly, so no pane is kept.
      if (isMobileLayout()) closePreview();
      applyPreviewWidth(previewWidth, false);
    };
    if (navQuery.addEventListener) navQuery.addEventListener('change', onLayoutChange);
    else if (navQuery.addListener) navQuery.addListener(onLayoutChange);
    window.addEventListener('resize', debounce(() => applyPreviewWidth(previewWidth, false), 120));
  }

  function closePreview() {
    state.selected = null;
    state.previewToken += 1;
    const pane = $('#preview');
    const handle = $('#preview-resizer');
    if (pane) {
      pane.hidden = true;
      pane.innerHTML = '';
    }
    if (handle) handle.hidden = true;
    syncSelection();
  }

  function syncSelection() {
    const viewport = $('#viewport');
    if (!viewport) return;
    const path = state.selected ? state.selected.path : null;
    $$('[data-role="entry"]', viewport).forEach((row) => {
      row.classList.toggle('selected', path !== null && row.dataset.path === path);
    });
  }

  function previewEntry(item) {
    if (!item) return;
    // Narrow screens navigate on a single tap; the pane would leave no room.
    if (isMobileLayout()) {
      navigate(state.root, item.path);
      return;
    }
    const pane = $('#preview');
    if (!pane) return;
    state.selected = item;
    const token = ++state.previewToken;
    pane.hidden = false;
    const handle = $('#preview-resizer');
    if (handle) handle.hidden = false;
    applyPreviewWidth(previewWidth, false);
    syncSelection();
    pane.innerHTML = '<div class="viewer-loading" style="min-height:180px"><div class="spinner"></div><span>正在读取预览…</span></div>';
    const query = `?root=${encodeURIComponent(state.root)}&path=${encodeURIComponent(item.path)}`;
    api(`/api/stat${query}`).then((stat) => {
      if (token !== state.previewToken) return;
      renderPreview(stat, token);
    }).catch((err) => {
      if (token !== state.previewToken) return;
      pane.innerHTML = previewHead({ name: item.name, type: item.type, kind: item.kind }) +
        `<div class="pv-note">${icon('alert')}<p>${esc(err.message)}</p></div>`;
      bindPreviewControls(pane, item);
    });
  }

  function previewSubtitle(stat) {
    if (stat.type === 'dir') return '文件夹';
    const label = KIND_LABELS[stat.kind] || (stat.kind ? String(stat.kind).toUpperCase() : '文件');
    return `${label} · ${fmtSize(stat.size)}`;
  }

  function previewHead(stat) {
    // A failed preview has no stat to open, so it gets no properties button.
    const info = stat.path
      ? `<button class="icon-btn" data-pv="info" type="button" title="属性" aria-label="属性">${icon('info')}</button>`
      : '';
    return `<div class="preview-head">` +
      `<span class="pv-icon">${fileIcon(stat)}</span>` +
      `<span class="pv-title"><span class="pv-name" title="${esc(stat.name)}">${esc(stat.name)}</span>` +
      `<span class="pv-sub">${esc(previewSubtitle(stat))}</span></span>` +
      info +
      `<button class="icon-btn" data-pv="open" type="button" title="打开（或双击列表项）" aria-label="打开">${icon('external')}</button>` +
      `<button class="icon-btn" data-pv="close" type="button" title="关闭预览 (Esc)" aria-label="关闭预览">${icon('x')}</button>` +
      `</div>`;
  }

  function previewFoot(stat) {
    const size = stat.type === 'dir' ? '' : `<span>${esc(fmtSize(stat.size))}</span>`;
    const download = stat.type === 'file' && stat.path
      ? `<a class="pv-link" href="${rawUrl(stat.path, stat.mtime, 'download=1')}">${icon('download')}下载</a>`
      : '';
    return `<div class="preview-foot"><span title="${esc(fmtDate(stat.mtime))}">修改于 ${esc(fmtRelative(stat.mtime))}</span>` +
      `${size}<span class="spacer"></span>${download}</div>`;
  }

  function bindPreviewControls(pane, stat) {
    const close = pane.querySelector('[data-pv="close"]');
    if (close) close.addEventListener('click', closePreview);
    const info = pane.querySelector('[data-pv="info"]');
    if (info) info.addEventListener('click', () => openInfo(stat.path));
    const open = pane.querySelector('[data-pv="open"]');
    if (open) open.addEventListener('click', () => navigate(state.root, stat.path));
  }

  function renderPreview(stat, token) {
    const pane = $('#preview');
    if (!pane) return;
    pane.innerHTML = previewHead(stat) + '<div class="preview-body"></div>' + previewFoot(stat);
    bindPreviewControls(pane, stat);
    const body = pane.querySelector('.preview-body');
    if (stat.type === 'dir') renderPreviewDir(body, stat, token);
    else renderPreviewFile(body, stat, token);
  }

  function previewMedia(stat, tag) {
    const media = document.createElement('div');
    media.className = 'pv-media';
    const el = document.createElement(tag);
    if (tag === 'img') {
      el.alt = stat.name;
      el.draggable = false;
    } else {
      el.controls = true;
      el.preload = tag === 'video' ? 'metadata' : 'auto';
    }
    el.src = rawUrl(stat.path, stat.mtime);
    media.appendChild(el);
    return media;
  }

  function previewSlice(text) {
    let out = text;
    let truncated = false;
    if (out.length > PREVIEW_CHARS) {
      out = out.slice(0, PREVIEW_CHARS);
      truncated = true;
    }
    const lines = out.split('\n');
    if (lines.length > PREVIEW_LINES) {
      out = lines.slice(0, PREVIEW_LINES).join('\n');
      truncated = true;
    }
    return { text: out, truncated };
  }

  function renderPreviewFile(body, stat, token) {
    if (stat.kind === 'image') { body.appendChild(previewMedia(stat, 'img')); return; }
    if (stat.kind === 'video') { body.appendChild(previewMedia(stat, 'video')); return; }
    if (stat.kind === 'audio') { body.appendChild(previewMedia(stat, 'audio')); return; }
    if (stat.kind === 'pdf' || stat.kind === 'html') {
      const frame = document.createElement('iframe');
      frame.className = 'pv-frame';
      frame.src = rawUrl(stat.path, stat.mtime);
      if (stat.kind === 'html') frame.setAttribute('sandbox', 'allow-scripts allow-forms allow-modals allow-popups');
      body.appendChild(frame);
      return;
    }
    if (TEXT_KINDS.includes(stat.kind)) { renderPreviewText(body, stat, token); return; }
    body.innerHTML = `<div class="pv-note">${fileIcon(stat)}<p>该类型的文件不支持预览</p>` +
      `<button class="btn small primary" data-pv-open type="button">${icon('external')}打开</button>` +
      `<a class="btn small" href="${rawUrl(stat.path, stat.mtime, 'download=1')}">${icon('download')}下载</a></div>`;
    const open = body.querySelector('[data-pv-open]');
    if (open) open.addEventListener('click', () => navigate(state.root, stat.path));
  }

  async function renderPreviewText(body, stat, token) {
    const limit = Math.min(state.capabilities.max_preview_size || MAX_RENDER_CHARS, MAX_RENDER_CHARS);
    if (limit > 0 && stat.size > limit) {
      body.innerHTML = `<div class="pv-note">${icon('alert')}<p>文件 ${esc(fmtSize(stat.size))} 超过预览上限，打开后可查看完整内容</p>` +
        `<button class="btn small primary" data-pv-open type="button">${icon('external')}打开</button></div>`;
      const btn = body.querySelector('[data-pv-open]');
      if (btn) btn.addEventListener('click', () => navigate(state.root, stat.path));
      return;
    }
    try {
      const data = await fetchText(stat);
      if (token !== state.previewToken) return;
      const sliced = previewSlice(data.content);
      body.innerHTML = '';
      const pre = document.createElement('pre');
      pre.className = 'pv-code';
      pre.innerHTML = highlightCode(sliced.text, langOf(stat));
      body.appendChild(pre);
      if (sliced.truncated) {
        const note = document.createElement('div');
        note.className = 'pv-note';
        note.textContent = `仅预览前 ${PREVIEW_LINES} 行，双击或打开查看完整内容`;
        body.appendChild(note);
      }
    } catch (err) {
      if (token !== state.previewToken) return;
      body.innerHTML = `<div class="pv-note">${icon('alert')}<p>${esc(err.message)}</p></div>`;
    }
  }

  async function renderPreviewDir(body, stat, token) {
    body.innerHTML = '<div class="viewer-loading" style="min-height:140px"><div class="spinner"></div><span>读取目录…</span></div>';
    let data;
    try {
      const query = `?root=${encodeURIComponent(state.root)}&path=${encodeURIComponent(stat.path)}`;
      data = await api(`/api/list${query}`);
    } catch (err) {
      if (token !== state.previewToken) return;
      body.innerHTML = `<div class="pv-note">${icon('alert')}<p>${esc(err.message)}</p></div>`;
      return;
    }
    if (token !== state.previewToken) return;
    const dirs = data.items.filter((item) => item.type === 'dir').length;
    const files = data.items.length - dirs;
    const shown = data.items.slice(0, PREVIEW_DIR_SHOWN);
    const rows = shown.map((item) => `<div class="pv-item" data-pv-item="${esc(item.path)}">` +
      fileIcon(item) +
      `<span class="pv-item-name" title="${esc(item.name)}">${esc(item.name)}</span>` +
      `<span class="pv-item-meta">${item.type === 'dir' ? '' : esc(fmtSize(item.size))}</span>` +
      `</div>`).join('');
    body.innerHTML = `<div class="pv-summary">${icon('folder-open')}<span>${dirs} 个文件夹 · ${files} 个文件</span></div>` +
      (shown.length ? `<div class="pv-list">${rows}</div>` : '<div class="pv-note">空目录</div>') +
      (data.items.length > shown.length
        ? `<div class="pv-note">仅列出前 ${shown.length} 项，双击此文件夹查看全部</div>`
        : '');
    body.querySelectorAll('[data-pv-item]').forEach((row) => {
      const item = data.items.find((entry) => entry.path === row.dataset.pvItem);
      if (!item) return;
      row.addEventListener('click', (event) => {
        if (event.detail > 1) return;
        previewEntry(item);
      });
      row.addEventListener('dblclick', () => navigate(state.root, item.path));
    });
  }

  async function renderFileView(stat, token) {
    state.file = stat;
    setDocumentTitle(state.path);
    renderBreadcrumbs('file');
    renderToolbar(stat);
    const viewport = $('#viewport');
    viewport.innerHTML = '';
    const shell = document.createElement('div');
    shell.className = 'viewer';
    viewport.appendChild(shell);

    await ensureExpanded(state.root, state.path, false);
    if (token !== state.navToken) return;
    highlightActive();
    revealActiveRow();

    try {
      if (state.jumpLine && JUMP_SOURCE_KINDS.includes(stat.kind)) {
        // Rendered markdown/HTML/CSV/JSON cannot show a source line, so a jump
        // from a content search opens the file as text and offers the switch back.
        await renderCodeFile(shell, stat, token);
        if (token !== state.navToken) return;
        addRenderedViewButton(shell, stat);
      } else {
        await renderRegularFileView(shell, stat, token);
      }
    } catch (err) {
      if (token !== state.navToken) return;
      shell.innerHTML = errorCard(err.message, true);
      bindRetry(shell);
    }
  }

  const JUMP_SOURCE_KINDS = ['markdown', 'html', 'json', 'csv'];

  async function renderRegularFileView(shell, stat, token) {
    switch (stat.kind) {
      case 'image': renderImage(shell, stat); break;
      case 'video': renderVideo(shell, stat); break;
      case 'audio': renderAudio(shell, stat); break;
      case 'pdf': renderPdf(shell, stat); break;
      case 'html': renderHtmlFile(shell, stat, token); break;
      case 'markdown': await renderMarkdownFile(shell, stat, token); break;
      case 'csv': await renderCsvFile(shell, stat, token); break;
      case 'json': await renderJsonFile(shell, stat, token); break;
      case 'code':
      case 'text': await renderCodeFile(shell, stat, token); break;
      default: renderUnsupported(shell, stat);
    }
  }

  function addRenderedViewButton(shell, stat) {
    const head = shell.querySelector('.code-head');
    if (!head) return;
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'btn small ghost';
    btn.textContent = '渲染视图';
    btn.title = '返回按内容渲染的预览';
    btn.addEventListener('click', () => {
      state.jumpLine = 0;
      renderCurrent();
    });
    head.appendChild(btn);
  }

  // ---------------------------------------------------------- previewers

  function renderImage(shell, stat) {
    const stage = document.createElement('div');
    stage.className = 'media-stage';
    const img = document.createElement('img');
    img.src = rawUrl(stat.path, stat.mtime);
    img.alt = stat.name;
    img.className = 'zoomable';
    img.draggable = false;
    stage.appendChild(img);
    shell.appendChild(stage);
    bindImageZoom(stage, img, stat.image);
    const dims = stat.image ? `${stat.image.width} × ${stat.image.height} px` : null;
    shell.appendChild(statusBar(stat, [dims, stat.image ? stat.image.format : null]));
  }

  // The stage behaves like a viewer: the wheel zooms around the cursor and a
  // held left button pans, so no scrollbars are needed. A click without any
  // dragging toggles between fit-to-window and actual size.
  //
  // Zooming resizes the <img> in CSS pixels instead of applying a transform
  // scale: a scaled layer is rasterised at its fitted size and then magnified
  // by the compositor, which turns large photos blurry, while a real resize
  // makes the browser sample the full-resolution bitmap.
  const IMAGE_ZOOM_MIN = 0.1;
  const IMAGE_ZOOM_MAX = 20;

  function bindImageZoom(stage, img, info) {
    const view = { scale: 1, fit: 1, x: 0, y: 0, pinned: true };
    let drag = null;
    let swallowClick = false;

    const size = () => ({
      w: img.naturalWidth || (info && info.width) || 0,
      h: img.naturalHeight || (info && info.height) || 0,
    });

    const fitScale = () => {
      const { w, h } = size();
      if (!w || !h) return 1;
      const box = getComputedStyle(stage);
      const availW = stage.clientWidth - parseFloat(box.paddingLeft) - parseFloat(box.paddingRight);
      const availH = stage.clientHeight - parseFloat(box.paddingTop) - parseFloat(box.paddingBottom);
      if (availW <= 0 || availH <= 0) return 1;
      return Math.min(1, availW / w, availH / h);
    };

    const apply = () => {
      const { w, h } = size();
      if (!w || !h) return;
      img.style.maxWidth = 'none';
      img.style.maxHeight = 'none';
      img.style.width = `${Math.round(w * view.scale)}px`;
      img.style.height = `${Math.round(h * view.scale)}px`;
      img.style.transform = `translate(${view.x}px, ${view.y}px)`;
    };

    const showFit = () => {
      view.fit = fitScale();
      view.scale = view.fit;
      view.x = 0;
      view.y = 0;
      view.pinned = true;
      apply();
    };

    // The server already probed the pixel size, so the box can be sized before
    // the bitmap decodes and the first paint is never oversized.
    if (info && info.width && info.height) showFit();
    img.addEventListener('load', () => { if (view.pinned) showFit(); });
    if (img.complete && img.naturalWidth) showFit();

    if (window.ResizeObserver) {
      const observer = new ResizeObserver(() => {
        if (!stage.isConnected) { observer.disconnect(); return; }
        if (view.pinned) showFit();
      });
      observer.observe(stage);
    }

    stage.addEventListener('wheel', (event) => {
      // Always claim the wheel so the page never scrolls under the image.
      event.preventDefault();
      if (!size().w) return;
      const unit = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? stage.clientHeight : 1;
      const step = Math.exp(-event.deltaY * unit * 0.0015);
      const min = view.fit * IMAGE_ZOOM_MIN;
      const max = view.fit * IMAGE_ZOOM_MAX;
      const next = Math.min(max, Math.max(min, view.scale * step));
      if (next === view.scale) return;
      const rect = img.getBoundingClientRect();
      const dx = event.clientX - (rect.left + rect.width / 2);
      const dy = event.clientY - (rect.top + rect.height / 2);
      const ratio = next / view.scale;
      // Pin the point under the cursor while the box is resized.
      view.x += dx * (1 - ratio);
      view.y += dy * (1 - ratio);
      view.scale = next;
      view.pinned = false;
      apply();
    }, { passive: false });

    stage.addEventListener('pointerdown', (event) => {
      if (event.button !== 0 || !size().w) return;
      drag = {
        id: event.pointerId,
        startX: event.clientX,
        startY: event.clientY,
        originX: view.x,
        originY: view.y,
        moved: false,
      };
      try { stage.setPointerCapture(event.pointerId); } catch (err) { /* ignore */ }
      stage.classList.add('panning');
    });

    stage.addEventListener('pointermove', (event) => {
      if (!drag || event.pointerId !== drag.id) return;
      const dx = event.clientX - drag.startX;
      const dy = event.clientY - drag.startY;
      if (!drag.moved && Math.abs(dx) + Math.abs(dy) < 4) return; // keep tiny jitters clickable
      drag.moved = true;
      view.x = drag.originX + dx;
      view.y = drag.originY + dy;
      apply();
    });

    const endDrag = (event) => {
      if (!drag || event.pointerId !== drag.id) return;
      if (drag.moved) {
        swallowClick = true;
        // If the browser skips the click after the drag, don't eat the next one.
        setTimeout(() => { swallowClick = false; }, 250);
      }
      drag = null;
      stage.classList.remove('panning');
      try {
        if (stage.hasPointerCapture(event.pointerId)) stage.releasePointerCapture(event.pointerId);
      } catch (err) { /* ignore */ }
    };
    stage.addEventListener('pointerup', endDrag);
    stage.addEventListener('pointercancel', endDrag);

    img.addEventListener('click', () => {
      if (swallowClick) { swallowClick = false; return; }
      if (Math.abs(view.scale - 1) < 1e-3) {
        showFit();
      } else {
        view.scale = 1; // 100% of the source pixels
        view.x = 0;
        view.y = 0;
        view.pinned = false;
        apply();
      }
    });
  }

  function renderVideo(shell, stat) {
    const wrap = document.createElement('div');
    wrap.className = 'video-wrap';
    const video = document.createElement('video');
    video.controls = true;
    video.src = rawUrl(stat.path, stat.mtime);
    wrap.appendChild(video);
    shell.appendChild(wrap);
    shell.appendChild(statusBar(stat, [stat.ext.toUpperCase()]));
  }

  function renderAudio(shell, stat) {
    const wrap = document.createElement('div');
    wrap.className = 'audio-wrap';
    const card = document.createElement('div');
    card.className = 'audio-card';
    card.innerHTML = `<div class="audio-art">${icon('audio')}</div><div class="audio-name">${esc(stat.name)}</div>`;
    const audio = document.createElement('audio');
    audio.controls = true;
    audio.src = rawUrl(stat.path, stat.mtime);
    card.appendChild(audio);
    wrap.appendChild(card);
    shell.appendChild(wrap);
    shell.appendChild(statusBar(stat, [stat.ext.toUpperCase()]));
  }

  function renderPdf(shell, stat) {
    const frame = document.createElement('iframe');
    frame.className = 'pdf-frame';
    frame.style.cssText = 'flex:1;width:100%;border:0;background:var(--bg-soft);min-height:0';
    frame.src = rawUrl(stat.path, stat.mtime);
    shell.appendChild(frame);
    const bar = statusBar(stat, ['PDF']);
    const open = document.createElement('a');
    open.className = 'status-chip';
    open.href = rawUrl(stat.path, stat.mtime);
    open.target = '_blank';
    open.rel = 'noopener';
    open.textContent = '新窗口打开';
    bar.appendChild(open);
    shell.appendChild(bar);
  }

  function buildHead(left, modes) {
    const head = document.createElement('div');
    head.className = 'code-head';
    head.innerHTML = `<span>${left}</span><span class="spacer"></span>` +
      (modes ? `<div class="seg">${modes.map((mode, index) => `<button class="${index === 0 ? 'active' : ''}" data-mode="${mode.id}">${mode.label}</button>`).join('')}</div>` : '');
    return head;
  }

  function renderHtmlFile(shell, stat, token) {
    const src = rawUrl(stat.path, stat.mtime);
    const head = buildHead('HTML 预览', [{ id: 'preview', label: '预览' }, { id: 'code', label: '源码' }]);
    const body = document.createElement('div');
    body.style.cssText = 'flex:1;min-height:0;display:flex;flex-direction:column';
    const frame = document.createElement('iframe');
    frame.src = src;
    frame.setAttribute('sandbox', 'allow-scripts allow-forms allow-modals allow-popups');
    frame.style.cssText = 'flex:1;width:100%;height:100%;border:0;background:var(--bg-soft)';
    body.appendChild(frame);
    shell.appendChild(head);
    shell.appendChild(body);
    shell.appendChild(statusBar(stat, ['HTML']));

    let cachedCode = null;
    let codeLoaded = false;
    head.querySelectorAll('[data-mode]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        head.querySelectorAll('[data-mode]').forEach((b) => b.classList.toggle('active', b === btn));
        if (btn.dataset.mode === 'preview') {
          body.replaceChildren(frame);
          return;
        }
        if (!codeLoaded) {
          body.innerHTML = '<div class="viewer-loading"><div class="spinner"></div><span>加载中…</span></div>';
          try {
            const data = await api(`/api/text?root=${encodeURIComponent(state.root)}&path=${encodeURIComponent(stat.path)}`);
            if (token !== state.navToken) return;
            cachedCode = data.content;
            codeLoaded = true;
          } catch (err) {
            body.innerHTML = errorCard(err.message);
            return;
          }
        }
        body.replaceChildren(buildCodeView(cachedCode || '', 'html', false));
      });
    });
  }

  // ---------------------------------------------------------- code rendering

  const LANG_BY_EXT = {
    py: 'python', pyi: 'python', pyw: 'python',
    js: 'javascript', mjs: 'javascript', cjs: 'javascript', jsx: 'javascript',
    ts: 'typescript', tsx: 'typescript', vue: 'html', svelte: 'html',
    html: 'html', htm: 'html', xhtml: 'html', xml: 'xml', xsl: 'xml', svg: 'xml',
    css: 'css', scss: 'css', sass: 'css', less: 'css',
    json: 'json', jsonc: 'json', geojson: 'json', webmanifest: 'json', ipynb: 'json',
    md: 'markdown', markdown: 'markdown', mdx: 'markdown',
    yml: 'yaml', yaml: 'yaml', toml: 'toml', ini: 'ini', cfg: 'ini', conf: 'ini', env: 'ini',
    sh: 'shell', bash: 'shell', zsh: 'shell', fish: 'shell', ps1: 'powershell', bat: 'bat', cmd: 'bat',
    java: 'java', kt: 'kotlin', kts: 'kotlin', scala: 'scala', groovy: 'java',
    c: 'c', h: 'c', cc: 'cpp', cpp: 'cpp', cxx: 'cpp', hpp: 'cpp', hh: 'cpp',
    cs: 'csharp', go: 'go', rs: 'rust', rb: 'ruby', php: 'php', swift: 'swift', dart: 'dart',
    lua: 'lua', r: 'r', pl: 'perl', sql: 'sql', graphql: 'graphql', gql: 'graphql',
    txt: 'text', log: 'text', diff: 'diff', patch: 'diff', lock: 'text',
  };

  function langOf(stat) {
    return LANG_BY_EXT[stat.ext] || 'text';
  }

  const HASH_COMMENT = new Set(['python', 'ruby', 'shell', 'yaml', 'toml', 'ini', 'r', 'perl', 'makefile', 'dockerfile', 'powershell', 'graphql']);
  const KEYWORDS = 'if|else|elif|elseif|then|fi|for|while|do|done|until|switch|case|esac|default|break|continue|return|function|def|fn|func|lambda|class|struct|interface|trait|impl|enum|union|type|typedef|template|namespace|module|package|using|use|import|export|from|as|in|of|is|not|and|or|with|without|try|catch|except|finally|throw|throws|raise|rescue|new|delete|typeof|instanceof|void|public|private|protected|static|final|abstract|virtual|override|native|synchronized|volatile|transient|sealed|readonly|const|let|var|val|async|await|yield|defer|go|chan|select|match|when|where|begin|end|self|this|super|extends|implements|require|echo|print|println|printf|assert|del|pass|global|nonlocal|nil|none|null|undefined|true|false|True|False|None|int|float|double|char|bool|boolean|byte|short|long|unsigned|signed|string|str|number|object|any|never|unknown|keyof|infer|declare|satisfies|namespace|event|async';

  function escapeCode(text) {
    return esc(text);
  }

  function highlightMarkup(code) {
    const re = /<!--[\s\S]*?-->|<\/?[\w:.-]+|\/?>|[\w:.-]+(?=\s*=)|"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'/g;
    let out = '';
    let last = 0;
    let match;
    while ((match = re.exec(code))) {
      out += escapeCode(code.slice(last, match.index));
      const token = match[0];
      let cls = 'tok-punct';
      if (token.startsWith('<!--')) cls = 'tok-comment';
      else if (token.startsWith('<')) cls = 'tok-tag';
      else if (token === '>' || token === '/>') cls = 'tok-punct';
      else if (token.startsWith('"') || token.startsWith("'")) cls = 'tok-string';
      else cls = 'tok-attr';
      out += `<span class="${cls}">${escapeCode(token)}</span>`;
      last = match.index + token.length;
    }
    out += escapeCode(code.slice(last));
    return out;
  }

  function highlightJson(code) {
    const re = /("(?:\\.|[^"\\])*")(\s*:)?|\b(true|false|null)\b|(-?\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b)/g;
    let out = '';
    let last = 0;
    let match;
    while ((match = re.exec(code))) {
      out += escapeCode(code.slice(last, match.index));
      if (match[1] !== undefined) {
        out += `<span class="${match[2] ? 'json-key' : 'json-string'}">${escapeCode(match[1])}</span>`;
        if (match[2]) out += escapeCode(match[2]);
      } else if (match[3]) {
        out += `<span class="json-bool">${match[3]}</span>`;
      } else {
        out += `<span class="json-number">${match[4]}</span>`;
      }
      last = match.index + match[0].length;
    }
    out += escapeCode(code.slice(last));
    return out;
  }

  function highlightCode(code, lang) {
    if (lang === 'html' || lang === 'xml') return highlightMarkup(code);
    if (lang === 'json') return highlightJson(code);
    if (lang === 'markdown' || lang === 'text') return escapeCode(code);
    const comment = HASH_COMMENT.has(lang)
      ? '#[^\\n]*'
      : '\\/\\*[\\s\\S]*?\\*\\/|\\/\\/[^\\n]*';
    const pattern = new RegExp(
      `(?<comment>${comment})` +
      '|(?<string>"(?:\\\\.|[^"\\\\\\n])*"|\'(?:\\\\.|[^\'\\\\\\n])*\'|`(?:\\\\.|[^`\\\\])*`)' +
      '|(?<number>\\b(?:0[xX][\\da-fA-F]+|\\d+(?:\\.\\d+)?(?:[eE][+-]?\\d+)?)\\b)' +
      `|(?<keyword>\\b(?:${KEYWORDS})\\b)` +
      '|(?<fn>\\b[A-Za-z_$][\\w$]*(?=\\s*\\())',
      'gi'
    );
    let out = '';
    let last = 0;
    let match;
    while ((match = pattern.exec(code))) {
      if (!match[0].length) { pattern.lastIndex += 1; continue; }
      out += escapeCode(code.slice(last, match.index));
      const groups = match.groups || {};
      let cls = 'tok-punct';
      if (groups.comment !== undefined) cls = 'tok-comment';
      else if (groups.string !== undefined) cls = 'tok-string';
      else if (groups.number !== undefined) cls = 'tok-number';
      else if (groups.keyword !== undefined) cls = 'tok-keyword';
      else if (groups.fn !== undefined) cls = 'tok-fn';
      out += `<span class="${cls}">${escapeCode(match[0])}</span>`;
      last = match.index + match[0].length;
    }
    out += escapeCode(code.slice(last));
    return out;
  }

  function buildCodeView(text, lang, withGutter = true) {
    const wrap = document.createElement('div');
    wrap.className = 'code-view';
    const scroll = document.createElement('div');
    scroll.className = 'code-scroll';
    // Only plain code/text previews get a gutter: rendered views (html, json,
    // markdown, csv) do not line up with source lines, so they pass false.
    if (withGutter) {
      const lineCount = Math.max(1, text.split('\n').length);
      const gutter = document.createElement('div');
      gutter.className = 'code-gutter';
      gutter.title = '点击隐藏行号';
      const frag = document.createDocumentFragment();
      for (let i = 1; i <= lineCount; i += 1) {
        const line = document.createElement('div');
        line.textContent = i;
        frag.appendChild(line);
      }
      gutter.appendChild(frag);
      gutter.addEventListener('click', () => wrap.classList.add('no-gutter'));
      scroll.appendChild(gutter);
    }
    const pre = document.createElement('pre');
    pre.className = 'code-body';
    pre.innerHTML = highlightCode(text, lang);
    scroll.appendChild(pre);
    wrap.appendChild(scroll);
    return wrap;
  }

  function sliceForRender(text) {
    let truncated = false;
    let output = text;
    if (output.length > MAX_RENDER_CHARS) {
      output = output.slice(0, MAX_RENDER_CHARS);
      truncated = true;
    }
    const lines = output.split('\n');
    if (lines.length > MAX_RENDER_LINES) {
      output = lines.slice(0, MAX_RENDER_LINES).join('\n');
      truncated = true;
    }
    return { text: output, truncated };
  }

  function buildChunkedCodeView() {
    const wrap = document.createElement('div');
    wrap.className = 'code-view';
    const scroll = document.createElement('div');
    scroll.className = 'code-scroll';
    const gutter = document.createElement('div');
    gutter.className = 'code-gutter';
    gutter.title = '点击隐藏行号';
    gutter.addEventListener('click', () => wrap.classList.add('no-gutter'));
    const pre = document.createElement('pre');
    pre.className = 'code-body';
    scroll.appendChild(gutter);
    scroll.appendChild(pre);
    wrap.appendChild(scroll);
    return { wrap, scroll, gutter, pre };
  }

  async function fetchText(stat) {
    return api(`/api/text?root=${encodeURIComponent(state.root)}&path=${encodeURIComponent(stat.path)}`);
  }

  function textChunkUrl(stat, offset, encoding, size) {
    const params = new URLSearchParams({
      root: state.root,
      path: stat.path,
      offset: String(offset),
      lines: String(TEXT_CHUNK_LINES),
      v: Number(stat.mtime).toFixed(3),
    });
    if (size != null) params.set('size', String(size));
    if (encoding) params.set('encoding', encoding);
    return `/api/text/chunk?${params.toString()}`;
  }

  async function fetchTextChunk(stat, offset, encoding, size = null) {
    return api(textChunkUrl(stat, offset, encoding, size));
  }

  // A content-search click carries a line number; the marker is positioned from
  // the pre's own metrics because .code-body and .code-gutter share a line box.
  function revealCodeLine(container, line, loadedLines) {
    const scroll = container.querySelector('.code-scroll');
    const pre = container.querySelector('.code-body');
    if (!scroll || !pre || line <= 0) return;
    const style = getComputedStyle(pre);
    const lineHeight = parseFloat(style.lineHeight) || 20;
    const padTop = parseFloat(style.paddingTop) || 0;
    const target = Math.min(line, Math.max(1, loadedLines));
    if (target < line) toast(`第 ${line} 行不在已加载范围内，已定位到第 ${target} 行`);
    const previous = pre.querySelector('.code-mark');
    if (previous) previous.remove();
    const mark = document.createElement('div');
    mark.className = 'code-mark';
    mark.style.top = `${padTop + (target - 1) * lineHeight}px`;
    mark.style.height = `${lineHeight}px`;
    pre.appendChild(mark);
    scroll.scrollTop = Math.max(0, padTop + (target - 1) * lineHeight - Math.round(scroll.clientHeight / 3));
  }

  async function revealCodeLineChunked(view, token, line, loadedOf, loadMore) {
    // A chunked file only holds TEXT_CHUNK_LINES per fetch, so walk the loader
    // forward until the hit is actually in the DOM.
    for (let round = 0; round < 15 && loadedOf() < line && token === state.navToken; round += 1) {
      const before = loadedOf();
      await loadMore();
      if (loadedOf() <= before) break;
    }
    if (token !== state.navToken) return;
    revealCodeLine(view.wrap, line, loadedOf());
  }

  async function renderCodeFile(shell, stat, token) {
    const limit = state.capabilities.max_preview_size || 0;
    if (limit > 0 && stat.size > limit) {
      await renderChunkedCodeFile(shell, stat, token);
      return;
    }
    await renderPlainCodeFile(shell, stat, token);
  }

  async function renderPlainCodeFile(shell, stat, token) {
    const data = await fetchText(stat);
    if (token !== state.navToken) return;
    const sliced = sliceForRender(data.content);
    const lang = langOf(stat);
    const chips = [
      data.encoding ? data.encoding.toUpperCase() : null,
      `${data.lines} 行`,
      data.truncated ? { warn: true, text: '文件超过预览上限，已截断' } : null,
      sliced.truncated && !data.truncated ? { warn: true, text: `仅渲染前 ${MAX_RENDER_LINES} 行` } : null,
    ];
    const head = buildHead(`${lang === 'text' ? '纯文本' : lang.toUpperCase()} · ${data.encoding.toUpperCase()} · ${data.lines} 行`, null);
    const view = buildCodeView(sliced.text, lang);
    shell.appendChild(head);
    shell.appendChild(view);
    shell.appendChild(statusBar(stat, chips));
    if (state.jumpLine) {
      revealCodeLine(view, state.jumpLine, sliced.text.split('\n').length);
    }
  }

  async function renderChunkedCodeFile(shell, stat, token) {
    const lang = langOf(stat);
    const title = lang === 'text' ? '纯文本' : lang.toUpperCase();
    shell.innerHTML = '<div class="viewer-loading"><div class="spinner"></div><span>加载中…</span></div>';

    const first = await fetchTextChunk(stat, 0, null, stat.size);
    if (token !== state.navToken) return;
    if (!first.chunked) {
      // UTF-16/32 has no single-byte newlines; use the regular capped reader.
      shell.innerHTML = '';
      await renderPlainCodeFile(shell, stat, token);
      return;
    }

    shell.innerHTML = '';
    const head = buildHead(`${title} · ${first.encoding.toUpperCase()} · 已加载 0 行`, null);
    const view = buildChunkedCodeView();
    const more = document.createElement('button');
    more.type = 'button';
    more.className = 'btn small ghost code-more';
    more.textContent = '加载更多';
    view.wrap.appendChild(more);
    const bar = statusBar(stat, [
      first.encoding.toUpperCase(),
      '已加载 0 行',
      '滚动到底部继续加载',
    ]);
    shell.appendChild(head);
    shell.appendChild(view.wrap);
    shell.appendChild(bar);

    const chips = bar.querySelectorAll('.status-chip');
    const loadedChip = chips[1];
    const noteChip = chips[2];

    let offset = 0;
    let encoding = first.encoding;
    let fileSize = first.size;
    let loaded = 0;
    let eof = false;
    let openLine = false;
    let loading = false;
    let stopped = false;
    let failed = false;
    let partialSeen = false;
    let loadedChars = 0;
    let capped = false;

    function appendChunk(chunk) {
      const content = chunk.content || '';
      let added = chunk.lines || 0;
      if (openLine) added = Math.max(0, added - 1);
      if (added > 0) {
        const frag = document.createDocumentFragment();
        for (let i = 0; i < added; i += 1) {
          const line = document.createElement('div');
          line.textContent = String(loaded + i + 1);
          frag.appendChild(line);
        }
        view.gutter.appendChild(frag);
      }
      loaded += added;
      loadedChars += content.length;
      if (content) view.pre.insertAdjacentHTML('beforeend', highlightCode(content, lang));
      openLine = content.length > 0 && !content.endsWith('\n');
      offset = chunk.next_offset;
      eof = Boolean(chunk.eof);
      if (chunk.partial_line) partialSeen = true;
      if (!eof && (loaded >= TEXT_CHUNK_MAX_LINES || loadedChars >= TEXT_CHUNK_MAX_CHARS)) capped = true;
    }

    function refreshUi() {
      const label = `${loaded.toLocaleString()} 行`;
      loadedChip.textContent = eof ? `共 ${label}` : `已加载 ${label}`;
      if (eof) {
        noteChip.textContent = '已到文件末尾';
        more.hidden = true;
      } else if (capped) {
        noteChip.textContent = '已达到预览上限，请下载查看剩余内容';
        more.hidden = true;
      } else if (partialSeen) {
        noteChip.textContent = '超长行已分段，滚动继续加载';
      } else {
        noteChip.textContent = '滚动到底部继续加载';
      }
      head.firstElementChild.textContent = `${title} · ${encoding.toUpperCase()} · ${eof ? `共 ${label}` : `已加载 ${label}`}`;
    }

    async function loadMore() {
      if (loading || eof || stopped || capped) return;
      loading = true;
      failed = false;
      more.disabled = true;
      more.textContent = '加载中…';
      try {
        const chunk = await fetchTextChunk(stat, offset, encoding, fileSize);
        if (token !== state.navToken) return;
        if (!chunk.eof && chunk.next_offset <= offset) {
          throw new Error('读取没有进展，请刷新后重试');
        }
        appendChunk(chunk);
        refreshUi();
      } catch (err) {
        if (token !== state.navToken) return;
        if (err.status === 409) {
          stopped = true;
          noteChip.textContent = '文件已修改，请刷新';
          more.hidden = false;
          more.disabled = false;
          more.textContent = '刷新';
          more.dataset.action = 'reload';
          return;
        }
        failed = true;
        noteChip.textContent = `加载失败：${err.message}`;
        more.disabled = false;
        more.textContent = '重试';
      } finally {
        loading = false;
      }
    }

    more.addEventListener('click', () => {
      if (more.dataset.action === 'reload') {
        renderCurrent();
        return;
      }
      loadMore();
    });
    view.scroll.addEventListener('scroll', () => {
      if (stopped || failed || eof || loading || capped) return;
      if (view.scroll.scrollTop + view.scroll.clientHeight >= view.scroll.scrollHeight - 240) loadMore();
    });

    appendChunk(first);
    refreshUi();
    if (state.jumpLine) {
      await revealCodeLineChunked(view, token, state.jumpLine, () => loaded, loadMore);
    }
  }

  // ---------------------------------------------------------- markdown

  function resolveAsset(href) {
    const value = String(href).trim();
    if (!value) return value;
    if (/^(?:[a-z]+:)?\/\//i.test(value) || /^data:/i.test(value) || value.startsWith('#')) return value;
    if (value.startsWith('/')) return value;
    const dir = parentOf(state.path);
    const stack = dir ? dir.split('/') : [];
    value.split('/').forEach((segment) => {
      if (!segment || segment === '.') return;
      if (segment === '..') stack.pop();
      else stack.push(segment);
    });
    return fileUrl(state.root, stack.join('/'), true);
  }

  function routeLink(href) {
    const value = String(href).trim();
    if (!value || value.startsWith('#') || /^(?:[a-z]+:)?\/\//i.test(value) || /^mailto:/i.test(value)) return value;
    if (value.startsWith('/r/') || value.startsWith('/raw/')) return value;
    const dir = parentOf(state.path);
    const stack = dir ? dir.split('/') : [];
    value.split('/').forEach((segment) => {
      if (!segment || segment === '.') return;
      if (segment === '..') stack.pop();
      else stack.push(segment);
    });
    return fileUrl(state.root, stack.join('/'));
  }

  function safeHref(href) {
    const value = String(href).trim().toLowerCase();
    if (value.startsWith('javascript:') || value.startsWith('vbscript:') || value.startsWith('data:text/html')) return '#';
    return href;
  }

  function splitRow(line) {
    let text = line.trim();
    if (text.startsWith('|')) text = text.slice(1);
    if (text.endsWith('|')) text = text.slice(0, -1);
    return text.split('|').map((cell) => cell.trim());
  }

  function mdInline(text, codeSpans) {
    let out = esc(text);
    out = out.replace(/!\[([^\]]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)/g,
      (m, alt, src) => `<img src="${esc(safeHref(resolveAsset(src)))}" alt="${esc(alt)}" loading="lazy">`);
    out = out.replace(/\[([^\]]+)\]\(([^)\s]+)(?:\s+"[^"]*")?\)/g,
      (m, label, href) => `<a href="${esc(safeHref(routeLink(href)))}" data-md-link="1" target="_blank" rel="noopener">${label}</a>`);
    out = out.replace(/(^|[\s(])(https?:\/\/[^\s<)]+)/g,
      (m, prefix, url) => `${prefix}<a href="${esc(url)}" target="_blank" rel="noopener">${url}</a>`);
    out = out.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    out = out.replace(/__([^_]+)__/g, '<strong>$1</strong>');
    out = out.replace(/(^|[^*])\*([^*\n]+)\*/g, '$1<em>$2</em>');
    out = out.replace(/~~([^~]+)~~/g, '<del>$1</del>');
    out = out.replace(/\u0001IC(\d+)\u0001/g, (m, index) => `<code>${esc(codeSpans[Number(index)] || '')}</code>`);
    return out;
  }

  function mdToHtml(source) {
    const codeBlocks = [];
    const codeSpans = [];
    const lines = String(source).replace(/\r\n?/g, '\n').split('\n');
    const out = [];
    let paragraph = [];
    let i = 0;

    const inline = (text) => {
      const holder = [];
      let masked = text.replace(/`([^`\n]+)`/g, (m, code) => {
        holder.push(code);
        return `\u0001IC${holder.length - 1}\u0001`;
      });
      const html = mdInline(masked, holder);
      return html;
    };
    const flush = () => {
      if (paragraph.length) {
        out.push(`<p>${inline(paragraph.join('\n'))}</p>`);
        paragraph = [];
      }
    };

    while (i < lines.length) {
      const line = lines[i];

      if (/^\s*```/.test(line)) {
        flush();
        const lang = line.trim().slice(3).trim();
        const buffer = [];
        i += 1;
        while (i < lines.length && !/^\s*```/.test(lines[i])) {
          buffer.push(lines[i]);
          i += 1;
        }
        i += 1;
        codeBlocks.push({ lang, code: buffer.join('\n') });
        out.push(`<pre><code class="lang-${esc(lang)}">${esc(buffer.join('\n'))}</code></pre>`);
        continue;
      }

      if (/^\s*$/.test(line)) { flush(); i += 1; continue; }

      const heading = /^(#{1,6})\s+(.*)$/.exec(line);
      if (heading) {
        flush();
        const level = heading[1].length;
        out.push(`<h${level}>${inline(heading[2])}</h${level}>`);
        i += 1;
        continue;
      }

      if (/^\s*(?:-{3,}|\*{3,}|_{3,})\s*$/.test(line)) {
        flush();
        out.push('<hr>');
        i += 1;
        continue;
      }

      if (line.includes('|') && i + 1 < lines.length && /^\s*\|?[\s:|-]+\|[\s:|-]*$/.test(lines[i + 1])) {
        flush();
        const header = splitRow(line);
        i += 2;
        const rows = [];
        while (i < lines.length && lines[i].includes('|') && lines[i].trim()) {
          rows.push(splitRow(lines[i]));
          i += 1;
        }
        out.push('<table><thead><tr>' + header.map((cell) => `<th>${inline(cell)}</th>`).join('') + '</tr></thead><tbody>' +
          rows.map((row) => '<tr>' + header.map((_, index) => `<td>${inline(row[index] || '')}</td>`).join('') + '</tr>').join('') +
          '</tbody></table>');
        continue;
      }

      if (/^\s*>/.test(line)) {
        flush();
        const buffer = [];
        while (i < lines.length && /^\s*>/.test(lines[i])) {
          buffer.push(lines[i].replace(/^\s*>\s?/, ''));
          i += 1;
        }
        out.push(`<blockquote>${mdToHtml(buffer.join('\n'))}</blockquote>`);
        continue;
      }

      const listMatch = /^\s*(?:([-*+])|(\d+)[.)])\s+(.*)$/.exec(line);
      if (listMatch) {
        flush();
        const ordered = Boolean(listMatch[2]);
        const buffer = [];
        while (i < lines.length) {
          const item = /^\s*(?:([-*+])|(\d+)[.)])\s+(.*)$/.exec(lines[i]);
          if (!item) break;
          let text = item[3];
          let box = '';
          const task = /^\[([ xX])\]\s+(.*)$/.exec(text);
          if (task) {
            box = `<input type="checkbox" disabled${task[1].toLowerCase() === 'x' ? ' checked' : ''}>`;
            text = task[2];
          }
          buffer.push(`<li>${box}${inline(text)}</li>`);
          i += 1;
        }
        out.push(ordered ? `<ol>${buffer.join('')}</ol>` : `<ul>${buffer.join('')}</ul>`);
        continue;
      }

      paragraph.push(line);
      i += 1;
    }
    flush();
    return out.join('\n');
  }

  async function renderMarkdownFile(shell, stat, token) {
    const data = await fetchText(stat);
    if (token !== state.navToken) return;
    const head = buildHead('Markdown', [{ id: 'preview', label: '预览' }, { id: 'source', label: '源码' }]);
    const body = document.createElement('div');
    body.style.cssText = 'flex:1;min-height:0;display:flex;flex-direction:column';

    const preview = document.createElement('div');
    preview.className = 'markdown-view';
    const article = document.createElement('div');
    article.className = 'markdown-body';
    article.innerHTML = mdToHtml(data.content);
    article.addEventListener('click', (event) => {
      const link = event.target.closest('a[data-md-link]');
      if (!link) return;
      const href = link.getAttribute('href') || '';
      if (!href.startsWith('/r/')) return;
      event.preventDefault();
      const loc = parseLocationFrom(href);
      if (loc) navigate(loc.root, loc.path);
    });
    preview.appendChild(article);
    body.appendChild(preview);

    let sourceNode = null;
    head.querySelectorAll('[data-mode]').forEach((btn) => {
      btn.addEventListener('click', () => {
        head.querySelectorAll('[data-mode]').forEach((b) => b.classList.toggle('active', b === btn));
        if (btn.dataset.mode === 'preview') {
          body.replaceChildren(preview);
        } else {
          if (!sourceNode) sourceNode = buildCodeView(data.content, 'markdown', false);
          body.replaceChildren(sourceNode);
        }
      });
    });

    shell.appendChild(head);
    shell.appendChild(body);
    shell.appendChild(statusBar(stat, [data.encoding.toUpperCase(), `${data.lines} 行`]));
  }

  function parseLocationFrom(href) {
    try {
      const url = new URL(href, location.origin);
      if (!url.pathname.startsWith('/r/')) return null;
      const rest = url.pathname.slice(3).split('/');
      const root = decodeURIComponent(rest.shift() || '');
      const path = rest.filter(Boolean).map(decodeURIComponent).join('/');
      return { root, path };
    } catch (err) {
      return null;
    }
  }

  // ---------------------------------------------------------- csv / json

  function parseDelimited(text, delimiter) {
    const rows = [];
    let row = [];
    let field = '';
    let quoted = false;
    for (let i = 0; i < text.length; i += 1) {
      const ch = text[i];
      if (quoted) {
        if (ch === '"') {
          if (text[i + 1] === '"') { field += '"'; i += 1; }
          else quoted = false;
        } else {
          field += ch;
        }
      } else if (ch === '"') {
        quoted = true;
      } else if (ch === delimiter) {
        row.push(field); field = '';
      } else if (ch === '\n') {
        row.push(field); rows.push(row); row = []; field = '';
      } else if (ch !== '\r') {
        field += ch;
      }
    }
    if (field || row.length) { row.push(field); rows.push(row); }
    return rows;
  }

  function buildTableView(rows, maxRows, maxCols) {
    const wrap = document.createElement('div');
    wrap.className = 'data-table-wrap';
    const table = document.createElement('table');
    table.className = 'data-table';
    const headCells = rows[0] || [];
    const columns = Math.min(Math.max(headCells.length, 1), maxCols);
    const thead = document.createElement('thead');
    const headRow = document.createElement('tr');
    headRow.innerHTML = '<th class="row-num">#</th>' + headCells.slice(0, columns).map((cell) => `<th>${esc(cell)}</th>`).join('');
    thead.appendChild(headRow);
    table.appendChild(thead);
    const tbody = document.createElement('tbody');
    rows.slice(1, maxRows + 1).forEach((row, index) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `<td class="row-num">${index + 2}</td>` + Array.from({ length: columns }, (_, col) => `<td>${esc(row[col] == null ? '' : row[col])}</td>`).join('');
      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    wrap.appendChild(table);
    return wrap;
  }

  async function renderCsvFile(shell, stat, token) {
    const data = await fetchText(stat);
    if (token !== state.navToken) return;
    const delimiter = stat.ext === 'tsv' ? '\t' : ',';
    const rows = parseDelimited(data.content, delimiter);
    const maxRows = 500;
    const head = buildHead(`${rows.length} 行 · ${Math.max(0, (rows[0] || []).length)} 列`, [{ id: 'table', label: '表格' }, { id: 'raw', label: '原始文本' }]);
    const body = document.createElement('div');
    body.style.cssText = 'flex:1;min-height:0;display:flex;flex-direction:column';
    body.appendChild(buildTableView(rows, maxRows, 60));
    let rawNode = null;
    head.querySelectorAll('[data-mode]').forEach((btn) => {
      btn.addEventListener('click', () => {
        head.querySelectorAll('[data-mode]').forEach((b) => b.classList.toggle('active', b === btn));
        if (btn.dataset.mode === 'table') {
          body.replaceChildren(buildTableView(rows, maxRows, 60));
        } else {
          if (!rawNode) rawNode = buildCodeView(data.content, 'text', false);
          body.replaceChildren(rawNode);
        }
      });
    });
    shell.appendChild(head);
    shell.appendChild(body);
    const chips = [data.encoding.toUpperCase(), `${rows.length} 行`];
    if (rows.length > maxRows + 1) chips.push({ warn: true, text: `仅显示前 ${maxRows} 行` });
    shell.appendChild(statusBar(stat, chips));
  }

  async function renderJsonFile(shell, stat, token) {
    const data = await fetchText(stat);
    if (token !== state.navToken) return;
    let formatted = data.content;
    let valid = true;
    try {
      formatted = JSON.stringify(JSON.parse(data.content), null, 2);
    } catch (err) {
      valid = false;
    }
    const head = buildHead(valid ? 'JSON · 已格式化' : 'JSON · 解析失败，显示原始内容',
      valid ? [{ id: 'pretty', label: '格式化' }, { id: 'raw', label: '原始' }] : null);
    const body = document.createElement('div');
    body.className = 'json-view';
    const pre = document.createElement('pre');
    pre.innerHTML = highlightJson(formatted);
    body.appendChild(pre);
    let rawMode = false;
    head.querySelectorAll('[data-mode]').forEach((btn) => {
      btn.addEventListener('click', () => {
        head.querySelectorAll('[data-mode]').forEach((b) => b.classList.toggle('active', b === btn));
        rawMode = btn.dataset.mode === 'raw';
        pre.innerHTML = highlightJson(rawMode ? data.content : formatted);
      });
    });
    shell.appendChild(head);
    shell.appendChild(body);
    shell.appendChild(statusBar(stat, [data.encoding.toUpperCase(), `${data.lines} 行`]));
  }

  // ---------------------------------------------------------- unsupported

  function renderUnsupported(shell, stat) {
    const card = document.createElement('div');
    card.className = 'unsupported';
    const kind = stat.kind || 'binary';
    const label = stat.ext ? stat.ext.toUpperCase() : '二进制文件';
    const hints = {
      office: 'Office 文档无法在浏览器中直接预览，下载后用本地程序打开。',
      archive: '压缩包无法直接预览，下载后解压查看。',
      font: '字体文件无法直接预览，下载后安装使用。',
      binary: '这个文件类型暂不支持预览，你仍然可以下载它。',
    };
    card.innerHTML = `<div class="unsupported-card">` +
      `<div class="uc-icon">${icon(KIND_ICONS[kind] ? KIND_ICONS[kind][0] : 'file')}</div>` +
      `<h3>${esc(stat.name)}</h3>` +
      `<p>${esc(hints[kind] || hints.binary)}<br>类型：${esc(stat.mime)} · 大小：${esc(fmtSize(stat.size))}</p>` +
      `<div class="uc-actions">` +
      `<a class="btn primary" href="${rawUrl(stat.path, stat.mtime, 'download=1')}">${icon('download')}下载文件</a>` +
      `<a class="btn" href="${rawUrl(stat.path, stat.mtime)}" target="_blank" rel="noopener">${icon('external')}在浏览器打开</a>` +
      `</div></div>`;
    shell.appendChild(card);
    const bar = statusBar(stat, [label]);
    shell.appendChild(bar);
  }

  // ---------------------------------------------------------- editing

  function renderEditorGutter() {
    const wrap = $('.editor');
    if (!wrap || wrap.classList.contains('no-gutter')) return;
    const gutter = wrap.querySelector('.editor-gutter');
    const textarea = wrap.querySelector('.editor-area');
    if (!gutter || !textarea) return;
    const lines = textarea.value.split('\n').length;
    const key = String(lines);
    if (gutter.dataset.lines !== key) {
      gutter.dataset.lines = key;
      const frag = document.createDocumentFragment();
      for (let i = 1; i <= lines; i += 1) {
        const row = document.createElement('div');
        row.textContent = String(i);
        frag.appendChild(row);
      }
      gutter.replaceChildren(frag);
      gutter.style.width = `calc(${Math.max(2, key.length)}ch + 24px)`;
    }
    gutter.scrollTop = textarea.scrollTop;
  }

  function markDirty() {
    state.dirty = true;
    const bar = $('#editor-bar');
    if (bar) bar.classList.add('dirty');
  }

  async function startEditing() {
    if (state.editing) return;
    if (!state.capabilities.edit) {
      toast('编辑功能未开启，请使用 --edit 启动', 'error');
      return;
    }
    const stat = state.file;
    if (!stat || stat.type !== 'file') return;
    const token = state.navToken;
    try {
      const data = await fetchText(stat);
      if (token !== state.navToken) return;
      const sliced = sliceForRender(data.content);
      if (data.truncated || sliced.truncated) {
        toast('文件过大，无法在线编辑', 'error');
        return;
      }
      enterEditor(stat, data);
    } catch (err) {
      toast(err.message, 'error');
    }
  }

  function enterEditor(stat, data) {
    state.editing = true;
    state.dirty = false;
    state.editor = { encoding: data.encoding, bom: data.bom, mtime: data.mtime, original: data.content };
    const viewport = $('#viewport');
    viewport.innerHTML = '';
    const wrap = document.createElement('div');
    wrap.className = 'editor';
    wrap.innerHTML = `<div class="editor-bar" id="editor-bar">` +
      `<span class="dirty-dot"></span><span>编辑中 · ${esc((data.encoding || 'utf-8').toUpperCase())}</span>` +
      `<span class="spacer"></span>` +
      `<span style="opacity:.75">Ctrl+S 保存 · Esc 取消</span>` +
      `<button class="btn small ghost" data-cancel type="button">取消</button>` +
      `<button class="btn small primary" data-save type="button">保存</button>` +
      `</div>` +
      `<div class="editor-main">` +
      `<div class="editor-gutter" aria-hidden="true"></div>` +
      `<textarea class="editor-area" spellcheck="false" autocomplete="off" wrap="off"></textarea>` +
      `</div>`;

    const gutter = wrap.querySelector('.editor-gutter');
    gutter.title = '点击隐藏行号';
    gutter.addEventListener('click', () => wrap.classList.add('no-gutter'));
    const textarea = wrap.querySelector('textarea');
    const indentUnit = ['py', 'md', 'markdown', 'yml', 'yaml', 'toml', 'makefile'].includes(stat.ext) ? '    ' : '  ';
    textarea.value = data.content;
    textarea.addEventListener('input', () => {
      markDirty();
      renderEditorGutter();
    });
    textarea.addEventListener('scroll', renderEditorGutter);
    textarea.addEventListener('keydown', (event) => {
      if (event.key !== 'Tab') return;
      event.preventDefault();
      const start = textarea.selectionStart;
      const end = textarea.selectionEnd;
      const value = textarea.value;
      if (start === end) {
        textarea.value = value.slice(0, start) + indentUnit + value.slice(end);
        textarea.selectionStart = textarea.selectionEnd = start + indentUnit.length;
      } else {
        const lineStart = value.lastIndexOf('\n', start - 1) + 1;
        const block = value.slice(lineStart, end);
        const updated = event.shiftKey
          ? block.replace(/^ {1,4}/gm, '')
          : block.replace(/^/gm, indentUnit);
        textarea.value = value.slice(0, lineStart) + updated + value.slice(end);
        textarea.selectionStart = lineStart;
        textarea.selectionEnd = lineStart + updated.length;
      }
      markDirty();
      renderEditorGutter();
    });

    wrap.querySelector('[data-save]').addEventListener('click', saveEditor);
    wrap.querySelector('[data-cancel]').addEventListener('click', cancelEditor);
    viewport.appendChild(wrap);
    renderToolbar(stat);
    renderEditorGutter();
    textarea.focus();
    textarea.setSelectionRange(0, 0);
    textarea.scrollTop = 0;
  }

  function exitEditing() {
    state.editing = false;
    state.dirty = false;
    state.editor = null;
    renderCurrent();
  }

  function cancelEditor() {
    if (state.dirty && !window.confirm('放弃未保存的修改？')) return;
    exitEditing();
  }

  async function saveEditor() {
    if (!state.editing || !state.editor) return;
    const textarea = $('.editor-area');
    const stat = state.file;
    if (!textarea || !stat) return;
    const payload = {
      content: textarea.value,
      encoding: state.editor.encoding || 'utf-8',
      bom: Boolean(state.editor.bom),
      if_mtime: state.editor.mtime,
    };
    const saveBtn = $('.editor-bar [data-save]');
    if (saveBtn) saveBtn.disabled = true;
    try {
      await api(`/api/text?root=${encodeURIComponent(state.root)}&path=${encodeURIComponent(stat.path)}`, {
        method: 'PUT',
        body: JSON.stringify(payload),
      });
      state.editing = false;
      state.dirty = false;
      state.editor = null;
      toast('已保存', 'success');
      invalidateDir(parentOf(state.path));
      renderCurrent();
    } catch (err) {
      if (saveBtn) saveBtn.disabled = false;
      if (err.status === 409) {
        toast('文件已在磁盘上被修改，请刷新后再编辑', 'error', 6000);
      } else {
        toast(err.message, 'error', 6000);
      }
    }
  }

  // ---------------------------------------------------------- create / rename / delete

  let dialogCancel = null;

  // Lightweight dialog: in input mode it resolves with the trimmed value, in
  // confirm mode with `true`; both resolve null when the user cancels
  // (button, backdrop click or Esc).
  function promptDialog({ title, hint, value = '', okLabel = '确定', validate, message = '', withInput = true, danger = false }) {
    const mask = $('#dialog-mask');
    const form = $('#dialog-form');
    const input = $('#dialog-input');
    const error = $('#dialog-error');
    const ok = $('#dialog-ok');
    const hintEl = $('#dialog-hint');
    const messageEl = $('#dialog-message');
    $('#dialog-title').textContent = title;
    hintEl.textContent = hint || '';
    hintEl.hidden = !hint;
    messageEl.textContent = message;
    messageEl.hidden = !message;
    input.hidden = !withInput;
    error.hidden = true;
    error.textContent = '';
    input.value = withInput ? value : '';
    ok.textContent = okLabel;
    ok.classList.toggle('primary', !danger);
    ok.classList.toggle('danger', danger);
    mask.hidden = false;
    setTimeout(() => {
      if (!withInput) {
        ok.focus();
        return;
      }
      input.focus();
      // Select the base name so the extension survives a quick retype.
      const dot = value.lastIndexOf('.');
      if (dot > 0) input.setSelectionRange(0, dot);
      else input.select();
    }, 30);
    return new Promise((resolve) => {
      const finish = (result) => {
        dialogCancel = null;
        form.removeEventListener('submit', onSubmit);
        $('#dialog-cancel').removeEventListener('click', onCancel);
        input.removeEventListener('input', onInput);
        mask.removeEventListener('click', onMask);
        mask.hidden = true;
        resolve(result);
      };
      const onSubmit = (event) => {
        event.preventDefault();
        if (!withInput) {
          finish(true);
          return;
        }
        const next = input.value.trim();
        const problem = validate ? validate(next) : '';
        if (problem) {
          error.textContent = problem;
          error.hidden = false;
          input.focus();
          return;
        }
        finish(next);
      };
      const onCancel = () => finish(null);
      const onInput = () => {
        // Clear the validation message as soon as the name changes.
        error.hidden = true;
        error.textContent = '';
      };
      const onMask = (event) => { if (event.target === mask) finish(null); };
      dialogCancel = onCancel;
      form.addEventListener('submit', onSubmit);
      $('#dialog-cancel').addEventListener('click', onCancel);
      input.addEventListener('input', onInput);
      mask.addEventListener('click', onMask);
    });
  }

  function validateEntryName(name) {
    if (!name) return '名称不能为空。';
    if (name === '.' || name === '..') return '名称不能是 . 或 ..。';
    if (/[\\/:]/.test(name)) return '名称不能包含 \\ / : 等字符。';
    if (/[\x00-\x1f]/.test(name)) return '名称不能包含控制字符。';
    return '';
  }

  function confirmDialog({ title, hint, message, okLabel = '确定' }) {
    return promptDialog({ title, hint, message, okLabel, withInput: false, danger: true });
  }

  function canRename(stat) {
    return Boolean(state.capabilities.edit && stat && stat.path && !state.editing);
  }

  function canDelete(stat) {
    return Boolean(state.capabilities.edit && stat && stat.path && !state.editing);
  }

  function createFolder() {
    if (!state.capabilities.edit) {
      toast('新建文件夹功能未开启，请使用 --edit 启动', 'error');
      return;
    }
    if (state.editing) {
      toast('请先退出编辑再新建文件夹', 'info');
      return;
    }
    promptDialog({
      title: '新建文件夹',
      hint: state.path || state.root,
      value: '新建文件夹',
      okLabel: '创建',
      validate: validateEntryName,
    }).then((name) => {
      if (name == null) return;
      applyCreateFolder(name);
    });
  }

  async function applyCreateFolder(name) {
    try {
      await api(`/api/mkdir?root=${encodeURIComponent(state.root)}`, {
        method: 'POST',
        body: JSON.stringify({ path: state.path, name }),
      });
      invalidateDir(state.path);
      toast(`已创建文件夹 ${name}`, 'success');
      await renderCurrent();
    } catch (err) {
      toast(`新建文件夹失败：${err.message}`, 'error', 5000);
    }
  }

  function renameEntry(stat) {
    if (!stat || !stat.path) return;
    if (!state.capabilities.edit) {
      toast('重命名功能未开启，请使用 --edit 启动', 'error');
      return;
    }
    if (state.editing) {
      toast('请先退出编辑再重命名', 'info');
      return;
    }
    promptDialog({
      title: stat.type === 'dir' ? '重命名文件夹' : '重命名文件',
      hint: stat.path,
      value: stat.name,
      okLabel: '重命名',
      validate: validateEntryName,
    }).then((name) => {
      if (name == null || name === stat.name) return;
      applyRename(stat, name);
    });
  }

  async function applyRename(stat, name) {
    const parent = parentOf(stat.path);
    try {
      const data = await api(`/api/rename?root=${encodeURIComponent(state.root)}`, {
        method: 'POST',
        body: JSON.stringify({ path: stat.path, name }),
      });
      // Drop cached listings that still carry the old name.
      invalidateDir(parent);
      if (stat.type === 'dir') treeState.dirs.delete(keyOf(stat.path));
      toast(`已重命名为 ${name}`, 'success');
      if (state.path === stat.path) {
        await navigate(state.root, data.path, { replace: true });
      } else {
        await renderCurrent();
        if (state.path !== parent) await loadDir(state.root, parent, true);
      }
    } catch (err) {
      toast(`重命名失败：${err.message}`, 'error', 5000);
    }
  }

  function deleteEntry(stat) {
    if (!stat || !stat.path) return;
    if (!state.capabilities.edit) {
      toast('删除功能未开启，请使用 --edit 启动', 'error');
      return;
    }
    if (state.editing) {
      toast('请先退出编辑再删除', 'info');
      return;
    }
    const isDir = stat.type === 'dir';
    confirmDialog({
      title: isDir ? '删除文件夹' : '删除文件',
      hint: stat.path,
      message: isDir
        ? '此操作无法撤销，文件夹及其全部内容都会被删除。'
        : '此操作无法撤销，文件将被永久删除。',
      okLabel: '删除',
    }).then((ok) => {
      if (ok) applyDelete(stat);
    });
  }

  async function applyDelete(stat) {
    const parent = parentOf(stat.path);
    try {
      await api(`/api/delete?root=${encodeURIComponent(state.root)}`, {
        method: 'POST',
        body: JSON.stringify({ path: stat.path }),
      });
      invalidateDir(parent);
      if (stat.type === 'dir') {
        // Forget the removed folder and everything cached below it.
        const prefix = keyOf(stat.path);
        Array.from(treeState.dirs.keys()).forEach((key) => {
          if (key === prefix || key.startsWith(`${prefix}/`)) {
            treeState.dirs.delete(key);
            treeState.expanded.delete(key);
          }
        });
      }
      toast(`已删除 ${stat.name}`, 'success');
      const removed = stat.path;
      if (state.path === removed || state.path.startsWith(`${removed}/`)) {
        // The open file/folder is gone: fall back to its parent directory.
        await navigate(state.root, parent, { replace: true });
      } else {
        await renderCurrent();
        if (state.path !== parent) await loadDir(state.root, parent, true);
      }
    } catch (err) {
      toast(`删除失败：${err.message}`, 'error', 5000);
    }
  }

  // ---------------------------------------------------------- info drawer

  function closeDrawer() {
    const drawer = $('#drawer');
    const mask = $('#drawer-mask');
    drawer.classList.remove('open');
    mask.classList.remove('open');
    setTimeout(() => {
      if (!drawer.classList.contains('open')) {
        drawer.hidden = true;
        mask.hidden = true;
      }
    }, 220);
  }

  function openDrawerPanel(inner) {
    const drawer = $('#drawer');
    const mask = $('#drawer-mask');
    drawer.hidden = false;
    mask.hidden = false;
    void drawer.offsetWidth;
    requestAnimationFrame(() => {
      drawer.classList.add('open');
      mask.classList.add('open');
    });
    drawer.innerHTML = `<div class="drawer-head"><span class="dh-title">文件属性</span>` +
      `<button class="icon-btn" data-close type="button">${icon('x')}</button></div>` +
      `<div class="drawer-body">${inner}</div>`;
    drawer.querySelector('[data-close]').addEventListener('click', closeDrawer);
  }

  async function openInfo(path) {
    openDrawerPanel('<div class="viewer-loading" style="min-height:180px"><div class="spinner"></div><span>读取属性…</span></div>');
    try {
      const stat = await api(`/api/stat?root=${encodeURIComponent(state.root)}&path=${encodeURIComponent(path)}`);
      renderDrawer(stat);
    } catch (err) {
      const body = $('#drawer .drawer-body');
      if (body) body.innerHTML = `<div class="search-empty">${esc(err.message)}</div>`;
    }
  }

  const KIND_LABELS = {
    dir: '文件夹', image: '图片', video: '视频', audio: '音频', pdf: 'PDF 文档',
    markdown: 'Markdown', html: '网页', csv: '表格数据', json: 'JSON 数据',
    office: 'Office 文档', archive: '压缩包', font: '字体', code: '代码',
    text: '文本', binary: '二进制文件', file: '文件',
  };

  function propRow(key, value, mono) {
    return `<div class="prop-row"><span class="prop-key">${esc(key)}</span>` +
      `<span class="prop-val${mono ? ' mono' : ''}">${value}</span></div>`;
  }

  function copyable(text) {
    return `${esc(text)}<button class="copy-btn" data-copy="${esc(text)}" type="button" title="复制">${icon('copy')}</button>`;
  }

  function renderDrawer(stat) {
    const rows = [];
    const infoGroup = [];
    infoGroup.push(propRow('名称', esc(stat.name)));
    infoGroup.push(propRow('类型', esc(KIND_LABELS[stat.kind] || (stat.type === 'dir' ? '文件夹' : '文件'))));
    if (stat.type === 'file') {
      infoGroup.push(propRow('大小', `${esc(fmtSize(stat.size))} <span style="color:var(--text-faint)">(${stat.size.toLocaleString()} 字节)</span>`));
      infoGroup.push(propRow('MIME', `<span class="mono">${esc(stat.mime)}</span>`));
    }
    infoGroup.push(propRow('修改时间', esc(fmtDate(stat.mtime))));
    if (stat.birthtime) infoGroup.push(propRow('创建时间', esc(fmtDate(stat.birthtime))));
    else if (stat.ctime) infoGroup.push(propRow('变更时间', esc(fmtDate(stat.ctime))));
    infoGroup.push(propRow('权限', `${esc(stat.mode)}${stat.readonly ? ' <span class="status-chip warn" style="padding:1px 6px">只读</span>' : ''}`));
    rows.push(`<div class="prop-group"><div class="prop-group-title">基本信息</div>${infoGroup.join('')}</div>`);

    const pathGroup = [];
    pathGroup.push(propRow('相对路径', copyable(stat.path || '/'), true));
    // The server only sends absolute paths when started with --absolute.
    if (stat.abs_path) pathGroup.push(propRow('绝对路径', copyable(stat.abs_path), true));
    rows.push(`<div class="prop-group"><div class="prop-group-title">路径</div>${pathGroup.join('')}</div>`);

    if (stat.image) {
      const imageGroup = [];
      imageGroup.push(propRow('尺寸', `${stat.image.width} × ${stat.image.height} px`));
      imageGroup.push(propRow('格式', esc(stat.image.format)));
      const ratio = stat.image.height ? (stat.image.width / stat.image.height) : 0;
      imageGroup.push(propRow('宽高比', ratio ? `${ratio.toFixed(2)} : 1` : '—'));
      imageGroup.push(propRow('像素数', `${(stat.image.width * stat.image.height).toLocaleString()} px²`));
      rows.push(`<div class="prop-group"><div class="prop-group-title">图片</div>${imageGroup.join('')}</div>`);
    }

    if (stat.text) {
      const textGroup = [];
      textGroup.push(propRow('编码', esc(stat.text.encoding.toUpperCase()) + (stat.text.bom ? ' (BOM)' : '')));
      textGroup.push(propRow('行数', stat.text.lines.toLocaleString()));
      textGroup.push(propRow('字符数', stat.text.chars.toLocaleString()));
      rows.push(`<div class="prop-group"><div class="prop-group-title">文本</div>${textGroup.join('')}</div>`);
    }

    const actions = [];
    if (stat.path && state.capabilities.edit) {
      actions.push(`<button class="btn small" data-rename type="button">${icon('rename')}重命名</button>`);
      actions.push(`<button class="btn small danger" data-delete type="button">${icon('trash')}删除</button>`);
    }
    if (stat.type === 'file') {
      actions.push(`<a class="btn small" href="${rawUrl(stat.path, stat.mtime)}" target="_blank" rel="noopener">${icon('external')}新标签页打开</a>`);
      actions.push(`<a class="btn small primary" href="${rawUrl(stat.path, stat.mtime, 'download=1')}">${icon('download')}下载</a>`);
    }
    rows.push(`<div class="prop-group" style="display:flex;gap:8px;flex-wrap:wrap">${actions.join('')}</div>`);

    const thumb = stat.image
      ? `<div class="prop-preview"><img src="${rawUrl(stat.path, stat.mtime)}" alt=""></div>`
      : '';
    const body = $('#drawer .drawer-body');
    if (body) body.innerHTML = thumb + rows.join('');
    const renameBtn = $('#drawer [data-rename]');
    if (renameBtn) {
      renameBtn.addEventListener('click', () => {
        closeDrawer();
        renameEntry(stat);
      });
    }
    const deleteBtn = $('#drawer [data-delete]');
    if (deleteBtn) {
      deleteBtn.addEventListener('click', () => {
        closeDrawer();
        deleteEntry(stat);
      });
    }
    const title = $('#drawer .dh-title');
    if (title) {
      title.innerHTML = `${fileIcon({ name: stat.name, type: stat.type, kind: stat.kind })}<span class="dh-name">${esc(stat.name)}</span>`;
    }
  }

  // ---------------------------------------------------------- upload

  function currentDirPath() {
    return state.file ? parentOf(state.path) : state.path;
  }

  function showUploadProgress(count) {
    const box = document.createElement('div');
    box.className = 'upload-progress';
    box.innerHTML = `<div class="up-title"><span>正在上传 ${count} 个文件</span><span class="up-pct">0%</span></div>` +
      `<div class="up-bar"><span></span></div>`;
    document.body.appendChild(box);
    const bar = box.querySelector('.up-bar span');
    const pct = box.querySelector('.up-pct');
    return {
      update(ratio) {
        const value = Math.round(Math.min(1, Math.max(0, ratio)) * 100);
        bar.style.width = `${value}%`;
        pct.textContent = `${value}%`;
      },
      close() { setTimeout(() => box.remove(), 500); },
    };
  }

  function uploadFileName(file) {
    return file.__relative || file.webkitRelativePath || file.name;
  }

  async function confirmOverwrite(files, dirPath) {
    const query = `?root=${encodeURIComponent(state.root)}&path=${encodeURIComponent(dirPath)}`;
    const data = await api(`/api/upload/check${query}`, {
      method: 'POST',
      body: JSON.stringify({ paths: files.map(uploadFileName) }),
    });
    const conflicts = data.conflicts || [];
    if (!conflicts.length) return true;
    const preview = conflicts.slice(0, 5).join('\n');
    const rest = conflicts.length > 5 ? `\n… 另有 ${conflicts.length - 5} 个同名文件` : '';
    return window.confirm(
      `目标目录中已有 ${conflicts.length} 个同名文件，继续上传会覆盖它们：\n\n${preview}${rest}\n\n确定要覆盖吗？`
    );
  }

  async function uploadFiles(fileList, dirPath) {
    if (!state.capabilities.upload) {
      toast('上传功能未开启，请使用 --edit 启动', 'error');
      return;
    }
    const files = Array.from(fileList || []);
    if (!files.length) return;
    try {
      if (!(await confirmOverwrite(files, dirPath))) return;
    } catch (err) {
      toast(`检查同名文件失败：${err.message}`, 'error');
      return;
    }
    const form = new FormData();
    files.forEach((file) => form.append('files', file, uploadFileName(file)));
    const xhr = new XMLHttpRequest();
    xhr.open('POST', `/api/upload?root=${encodeURIComponent(state.root)}&path=${encodeURIComponent(dirPath)}`);
    const progress = showUploadProgress(files.length);
    xhr.upload.addEventListener('progress', (event) => {
      if (event.lengthComputable) progress.update(event.loaded / event.total);
    });
    xhr.addEventListener('load', () => {
      progress.close();
      if (xhr.status >= 200 && xhr.status < 300) {
        let payload = null;
        try { payload = JSON.parse(xhr.responseText); } catch (err) { /* ignore */ }
        const count = payload && payload.files ? payload.files.length : files.length;
        toast(`已上传 ${count} 个文件`, 'success');
        invalidateDir(dirPath);
        invalidateDir(parentOf(dirPath));
        if (currentDirPath() === dirPath) renderCurrent();
        loadDir(state.root, dirPath, true);
      } else {
        let detail = `上传失败 (${xhr.status})`;
        try {
          const payload = JSON.parse(xhr.responseText);
          if (payload && payload.detail) detail = payload.detail;
        } catch (err) { /* ignore */ }
        toast(detail, 'error', 6000);
      }
    });
    xhr.addEventListener('error', () => {
      progress.close();
      toast('上传失败：网络错误', 'error');
    });
    xhr.send(form);
  }

  function walkEntry(entry, prefix, out) {
    return new Promise((resolve) => {
      if (entry.isFile) {
        entry.file((file) => {
          file.__relative = prefix + entry.name;
          out.push(file);
          resolve();
        }, () => resolve());
      } else if (entry.isDirectory) {
        const reader = entry.createReader();
        const readBatch = () => reader.readEntries((entries) => {
          if (!entries.length) { resolve(); return; }
          Promise.all(entries.map((child) => walkEntry(child, `${prefix}${entry.name}/`, out)))
            .then(readBatch, readBatch);
        }, () => resolve());
        readBatch();
      } else {
        resolve();
      }
    });
  }

  async function collectDroppedFiles(dataTransfer) {
    const items = Array.from(dataTransfer.items || []);
    const entries = items
      .map((item) => (item.webkitGetAsEntry ? item.webkitGetAsEntry() : null))
      .filter(Boolean);
    if (!entries.length) return Array.from(dataTransfer.files || []);
    const out = [];
    await Promise.all(entries.map((entry) => walkEntry(entry, '', out)));
    return out;
  }

  function initUpload() {
    const fileInput = $('#file-input');
    const folderInput = $('#folder-input');
    fileInput.addEventListener('change', () => {
      if (fileInput.files && fileInput.files.length) uploadFiles(fileInput.files, currentDirPath());
      fileInput.value = '';
    });
    folderInput.addEventListener('change', () => {
      if (folderInput.files && folderInput.files.length) uploadFiles(folderInput.files, currentDirPath());
      folderInput.value = '';
    });
  }

  let dragDepth = 0;

  function initDragDrop() {
    const overlay = $('#drop-overlay');
    const target = $('#drop-target');
    document.addEventListener('dragenter', (event) => {
      if (!state.capabilities.upload) return;
      const types = Array.from((event.dataTransfer && event.dataTransfer.types) || []);
      if (!types.includes('Files')) return;
      dragDepth += 1;
      if (target) target.textContent = `目标：${currentDirPath() || '/'}`;
      overlay.hidden = false;
    });
    document.addEventListener('dragover', (event) => {
      if (state.capabilities.upload) event.preventDefault();
    });
    document.addEventListener('dragleave', () => {
      dragDepth = Math.max(0, dragDepth - 1);
      if (dragDepth === 0) overlay.hidden = true;
    });
    document.addEventListener('drop', async (event) => {
      if (!state.capabilities.upload) return;
      event.preventDefault();
      dragDepth = 0;
      overlay.hidden = true;
      if (!event.dataTransfer) return;
      const files = await collectDroppedFiles(event.dataTransfer);
      uploadFiles(files, currentDirPath());
    });
  }

  // ---------------------------------------------------------- paste to upload

  const PASTE_NAMES = ['', 'blob', 'image.png'];

  // A pasted bitmap carries an anonymous placeholder name, so reusing it would
  // collide with the previous paste; the timestamp gives every paste its own
  // file. A real name (an image copied from the file manager) is kept as-is.
  function pastedImageName(file, index) {
    if (!PASTE_NAMES.includes(file.name)) return file.name;
    const d = new Date();
    const ext = (file.type.split('/')[1] || 'png').split('+')[0];
    return `pasted-${d.getFullYear()}${pad(d.getMonth() + 1)}${pad(d.getDate())}` +
      `-${pad(d.getHours())}${pad(d.getMinutes())}${pad(d.getSeconds())}` +
      `${index ? `-${index + 1}` : ''}.${ext}`;
  }

  function initPasteUpload() {
    document.addEventListener('paste', (event) => {
      if (!state.capabilities.upload) return;
      const target = event.target;
      // Fields and the editor keep a plain text paste.
      if (target && (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.isContentEditable)) return;
      const images = Array.from((event.clipboardData && event.clipboardData.items) || [])
        .filter((item) => item.kind === 'file' && item.type.startsWith('image/'))
        .map((item) => item.getAsFile())
        .filter(Boolean);
      if (!images.length) return;
      event.preventDefault();
      uploadFiles(images.map((file, index) => {
        const name = pastedImageName(file, index);
        return name === file.name ? file : new File([file], name, { type: file.type });
      }), currentDirPath());
    });
  }

  // ---------------------------------------------------------- search

  let searchMode = false;

  function exitSearchResults() {
    searchMode = false;
    const results = $('#search-results');
    if (results) results.hidden = true;
    const tree = $('#tree');
    if (tree) tree.hidden = false;
  }

  function highlightMatch(name, query) {
    const escaped = esc(name);
    const safe = esc(query).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    if (!safe) return escaped;
    try {
      return escaped.replace(new RegExp(`(${safe})`, 'ig'), '<mark>$1</mark>');
    } catch (err) {
      return escaped;
    }
  }

  function renderSearchResults(data, query) {
    const box = $('#search-results');
    if (!data.items.length) {
      box.innerHTML = `<div class="search-empty">没有找到与 “${esc(query)}” 匹配的文件。<br>可以尝试更短的关键词，或按 Esc 返回目录树。</div>`;
      return;
    }
    const head = `<div class="search-results-head"><span>找到 ${data.items.length} 个结果${data.truncated ? ' (已截断)' : ''}</span><span>Esc 返回</span></div>`;
    const rows = data.items.map((item) => {
      const dir = item.path.includes('/') ? item.path.slice(0, item.path.lastIndexOf('/')) : '';
      return `<div class="search-result" data-path="${esc(item.path)}" data-type="${item.type}">` +
        `${fileIcon(item)}<div class="sr-text"><div class="sr-name">${highlightMatch(item.name, query)}</div>` +
        `<div class="sr-path">${esc(dir || '/')}</div></div></div>`;
    }).join('');
    box.innerHTML = head + rows;
    box.querySelectorAll('.search-result').forEach((row) => {
      row.addEventListener('click', () => {
        const path = row.dataset.path;
        clearSearch(true);
        navigate(state.root, path);
      });
    });
  }

  async function runGlobalSearch(query) {
    if (!query) return;
    searchMode = true;
    const tree = $('#tree');
    const box = $('#search-results');
    tree.hidden = true;
    box.hidden = false;
    box.innerHTML = '<div class="search-empty">搜索中…</div>';
    try {
      const data = await api(`/api/search?root=${encodeURIComponent(state.root)}&q=${encodeURIComponent(query)}&limit=300`);
      if (searchMode) renderSearchResults(data, query);
    } catch (err) {
      if (searchMode) box.innerHTML = `<div class="search-empty">${esc(err.message)}</div>`;
    }
  }

  // /api/grep searches contents; the box is a keyword box, so the query is
  // matched literally and case-insensitively, which is also what
  // highlightMatch() draws back onto the line.
  async function runContentSearch(query) {
    if (!query) return;
    searchMode = true;
    const tree = $('#tree');
    const box = $('#search-results');
    tree.hidden = true;
    box.hidden = false;
    box.innerHTML = '<div class="search-empty">正在搜索文件内容…</div>';
    try {
      const params = new URLSearchParams({
        root: state.root,
        pattern: query,
        path: '',
        literal: 'true',
        ignore_case: 'true',
        limit: '200',
        mode: state.grepMode,
      });
      const data = await api(`/api/grep?${params.toString()}`);
      if (searchMode) renderGrepResults(data, query);
    } catch (err) {
      if (searchMode) box.innerHTML = `<div class="search-empty">${esc(err.message)}</div>`;
    }
  }

  function grepHeadHtml(data, query) {
    const files = new Set(data.matches.map((hit) => hit.path)).size;
    const label = data.matches.length
      ? `命中 ${data.matches.length} 处 · ${files} 个文件${data.truncated ? '（已截断）' : ''}`
      : `没有找到 “${esc(query)}”`;
    const seg = [
      ['fast', '快速'],
      ['strict', '精确'],
    ].map(([mode, text]) => `<button type="button" data-gmode="${mode}" class="${state.grepMode === mode ? 'active' : ''}">${text}</button>`).join('');
    return `<div class="grep-head"><span>${label}</span><span class="spacer"></span><div class="seg">${seg}</div></div>`;
  }

  function grepHintHtml(data, query) {
    if (state.grepMode === 'strict') {
      return `<div class="grep-hint">精确模式逐文件按编码解码，旧编码文件也不会漏（引擎 ${esc(data.backend)}）。</div>`;
    }
    if (!/[^\x00-\x7F]/.test(query)) return '';
    return '<div class="grep-hint">快速模式按字节匹配，无 BOM 的 gbk / big5 / latin-1 等旧编码文件可能漏掉；切「精确」可保证不漏。</div>';
  }

  function renderGrepResults(data, query) {
    const box = $('#search-results');
    const head = grepHeadHtml(data, query);
    const hint = grepHintHtml(data, query);
    if (!data.matches.length) {
      box.innerHTML = `${head}${hint}<div class="search-empty">没有文件内容包含 “${esc(query)}”。<br>可以换个更短的关键词、改用「文件名」标签搜名字，或切到「精确」标签搜旧编码文件。</div>`;
      bindGrepModeControls(query);
      return;
    }
    const groups = [];
    const byPath = new Map();
    data.matches.forEach((hit) => {
      let group = byPath.get(hit.path);
      if (!group) {
        group = { path: hit.path, kind: hit.kind, hits: [] };
        byPath.set(hit.path, group);
        groups.push(group);
      }
      group.hits.push(hit);
    });
    const body = groups.map((group) => {
      const name = group.path.split('/').pop();
      const dir = group.path.slice(0, group.path.length - name.length);
      const rows = group.hits.map((hit) => `<div class="grep-hit" data-path="${esc(group.path)}" data-line="${hit.line}">` +
        `<span class="gh-line">${hit.line}</span><span class="gh-text">${highlightMatch(hit.text, query)}</span></div>`).join('');
      return `<div class="grep-file">${fileIcon({ name, type: 'file', kind: group.kind })}<b>${esc(name)}</b>` +
        `<span class="gf-dir">${esc(dir || '/')}</span><em>${group.hits.length}</em></div>${rows}`;
    }).join('');
    box.innerHTML = head + hint + body;
    box.querySelectorAll('.grep-hit').forEach((row) => {
      row.addEventListener('click', () => {
        const path = row.dataset.path;
        const line = Number(row.dataset.line) || 0;
        clearSearch(true);
        navigate(state.root, path, { line });
      });
    });
    bindGrepModeControls(query);
  }

  function bindGrepModeControls(query) {
    const box = $('#search-results');
    box.querySelectorAll('[data-gmode]').forEach((btn) => {
      btn.addEventListener('click', () => {
        if (state.grepMode === btn.dataset.gmode) return;
        state.grepMode = btn.dataset.gmode;
        runContentSearch(query);
      });
    });
  }

  function clearSearch(clearInput = true) {
    const input = $('#search');
    if (clearInput && input) input.value = '';
    state.filter = '';
    exitSearchResults();
    const clearBtn = $('#search-clear');
    if (clearBtn) clearBtn.hidden = !(input && input.value);
    renderTree();
  }

  const SEARCH_PLACEHOLDER = {
    name: '筛选文件，Enter 全局搜索',
    content: '搜索文件内容，Enter 开始',
  };

  function setSearchKind(kind) {
    const next = kind === 'content' ? 'content' : 'name';
    const changed = next !== state.searchKind;
    state.searchKind = next;
    const input = $('#search');
    if (input) input.placeholder = SEARCH_PLACEHOLDER[next];
    $$('#search-modes .search-mode').forEach((btn) => {
      const on = btn.dataset.kind === next;
      btn.classList.toggle('active', on);
      btn.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    if (!changed) return;
    const query = input ? (input.value || '').trim() : '';
    // Narrowing the tree by substring is a name-only idea: in content mode the
    // input feeds /api/grep on Enter, so the tree is left as it was.
    state.filter = next === 'name' ? query.toLowerCase() : '';
    if (searchMode) {
      if (next === 'content' && query) runContentSearch(query);
      else exitSearchResults();
    }
    renderTree();
  }

  function initSearch() {
    const input = $('#search');
    const clearBtn = $('#search-clear');
    const applyFilter = debounce(() => {
      state.filter = (input.value || '').trim().toLowerCase();
      if (clearBtn) clearBtn.hidden = !input.value;
      if (!searchMode) renderTree();
    }, 120);

    input.addEventListener('input', () => {
      if (searchMode) exitSearchResults();
      if (state.searchKind === 'content') {
        if (clearBtn) clearBtn.hidden = !input.value;
        return;
      }
      applyFilter();
    });
    input.addEventListener('keydown', (event) => {
      if (event.key === 'Enter') {
        event.preventDefault();
        const query = (input.value || '').trim();
        if (state.searchKind === 'content') runContentSearch(query);
        else runGlobalSearch(query);
      } else if (event.key === 'Escape') {
        clearSearch();
        input.blur();
      }
    });
    if (clearBtn) clearBtn.addEventListener('click', () => clearSearch());
    $$('#search-modes .search-mode').forEach((btn) => {
      btn.addEventListener('click', () => setSearchKind(btn.dataset.kind));
    });
    setSearchKind(state.searchKind);
  }

  // ---------------------------------------------------------- keyboard

  function handleEscape() {
    const dialog = $('#dialog-mask');
    if (dialog && !dialog.hidden) {
      if (dialogCancel) dialogCancel();
      return;
    }
    if (isMobileLayout() && !navHidden()) { setNavHidden(true, false); return; }
    const drawer = $('#drawer');
    if (drawer && drawer.classList.contains('open')) { closeDrawer(); return; }
    if (searchMode) { clearSearch(); return; }
    if (state.editing) { cancelEditor(); return; }
    if (state.selected) { closePreview(); return; }
  }

  function initKeyboard() {
    document.addEventListener('keydown', (event) => {
      const login = $('#login-screen');
      if (login && !login.hidden) return;
      const target = event.target;
      const typing = target && (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.isContentEditable);
      const mod = event.ctrlKey || event.metaKey;
      if (mod && (event.key === 's' || event.key === 'S')) {
        if (state.editing) {
          event.preventDefault();
          saveEditor();
        }
        return;
      }
      if (mod && (event.key === 'b' || event.key === 'B')) {
        event.preventDefault();
        toggleNav();
        return;
      }
      if (event.key === 'Escape') { handleEscape(); return; }
      if (event.key === '/' && !typing) {
        event.preventDefault();
        const input = $('#search');
        if (input) { input.focus(); input.select(); }
      }
    });

    window.addEventListener('beforeunload', (event) => {
      if (state.editing && state.dirty) {
        event.preventDefault();
        event.returnValue = '';
      }
    });

    $('#drawer-mask').addEventListener('click', closeDrawer);
    // The panel first shows a placeholder and renderDrawer swaps in the rows
    // afterwards, so copy buttons are delegated rather than bound per render.
    $('#drawer').addEventListener('click', (event) => {
      const btn = event.target.closest('[data-copy]');
      if (!btn) return;
      copyText(btn.dataset.copy).then(() => toast('已复制', 'success')).catch(() => toast('复制失败', 'error'));
    });
  }

  // ---------------------------------------------------------- init

  async function startApp() {
    let caps;
    let roots;
    try {
      [caps, roots] = await Promise.all([api('/api/capabilities'), api('/api/roots')]);
    } catch (err) {
      if (err.status === 401) return; // the login overlay is already visible
      $('#viewport').innerHTML = `<div class="error-card">${icon('alert')}<h3>无法连接到服务</h3><p>${esc(err.message)}</p></div>`;
      return;
    }
    state.capabilities = caps;
    state.grepMode = caps.grep_mode === 'strict' ? 'strict' : 'fast';
    state.roots = roots.roots || [];

    if (!state.roots.length) {
      $('#viewport').innerHTML = `<div class="error-card">${icon('alert')}<h3>没有可展示的目录</h3><p>服务端没有挂载任何目录。</p></div>`;
      return;
    }

    syncRootTabs();
    syncBadges();
    setDocumentTitle('');

    const initial = parseLocation();
    const validRoot = state.roots.some((root) => root.name === initial.root);
    const root = validRoot ? initial.root : state.roots[0].name;
    const shouldReplace = !validRoot || !initial.root;
    await navigate(root, validRoot ? initial.path : '', { replace: shouldReplace });
    appStarted = true;

    window.__oe = { state, treeState, authState, api, toast, navigate, icon, previewEntry, closePreview }; // debug handle
    document.dispatchEvent(new CustomEvent('oe:ready'));
  }

  async function boot() {
    paintIcons();
    initTheme();
    initSidebar();
    initDirView();
    initPreview();
    initUpload();
    initSearch();
    initDragDrop();
    initPasteUpload();
    initKeyboard();

    $('#btn-theme').addEventListener('click', () => {
      const next = THEME_MODES[(THEME_MODES.indexOf(state.theme) + 1) % THEME_MODES.length];
      applyTheme(next, true);
    });
    $('#btn-logout').addEventListener('click', lockSession);
    $('#login-form').addEventListener('submit', submitLogin);
    $('#login-password').addEventListener('keydown', (event) => {
      if (event.key === 'Enter') {
        event.preventDefault();
        $('#login-form').requestSubmit();
      }
    });
    $('#login-reveal').addEventListener('click', () => {
      const input = $('#login-password');
      const reveal = input.type === 'password';
      input.type = reveal ? 'text' : 'password';
      const btn = $('#login-reveal');
      btn.innerHTML = icon(reveal ? 'eye-off' : 'eye');
      btn.title = reveal ? '隐藏口令' : '显示口令';
      input.focus();
    });

    window.addEventListener('popstate', () => {
      if (!appStarted) return;
      const loc = parseLocation();
      navigate(loc.root, loc.path, { replace: true });
    });

    let session;
    try {
      session = await api('/api/session');
    } catch (err) {
      $('#viewport').innerHTML = `<div class="error-card">${icon('alert')}<h3>无法连接到服务</h3><p>${esc(err.message)}</p></div>`;
      return;
    }
    authState.required = !!session.required;
    authState.authenticated = !!session.authenticated;
    updateLockButton();
    if (authState.required && !authState.authenticated) {
      showLogin();
      return;
    }
    await startApp();
  }

  document.addEventListener('DOMContentLoaded', boot);
})();
