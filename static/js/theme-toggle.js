(function () {
    const STORAGE_KEY = 'ecoeats-theme';

    function getPreferredTheme() {
        try {
            const stored = localStorage.getItem(STORAGE_KEY);
            if (stored === 'dark' || stored === 'light') return stored;
        } catch (_) {
            // ignore
        }

        const prefersDark =
            typeof window !== 'undefined' &&
            window.matchMedia &&
            window.matchMedia('(prefers-color-scheme: dark)').matches;

        return prefersDark ? 'dark' : 'light';
    }

    function applyTheme(theme) {
        const safeTheme = theme === 'dark' ? 'dark' : 'light';
        document.documentElement.setAttribute('data-theme', safeTheme);
        document.documentElement.setAttribute('data-bs-theme', safeTheme);

        const toggleBtn = document.getElementById('themeToggle');
        const toggleIcon = document.getElementById('themeToggleIcon');
        const toggleText = document.getElementById('themeToggleText');

        if (toggleBtn) {
            toggleBtn.setAttribute('aria-pressed', safeTheme === 'dark' ? 'true' : 'false');
            toggleBtn.setAttribute('title', safeTheme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme');
        }

        if (toggleIcon) {
            toggleIcon.classList.remove('fa-moon', 'fa-sun');
            toggleIcon.classList.add(safeTheme === 'dark' ? 'fa-sun' : 'fa-moon');
        }

        if (toggleText) {
            toggleText.textContent = safeTheme === 'dark' ? 'Light' : 'Dark';
        }
    }

    function persistTheme(theme) {
        try {
            localStorage.setItem(STORAGE_KEY, theme);
        } catch (_) {
            // ignore
        }
    }

    function initToggle() {
        const toggleBtn = document.getElementById('themeToggle');
        if (!toggleBtn) return;

        toggleBtn.addEventListener('click', function () {
            const current = document.documentElement.getAttribute('data-theme') || 'light';
            const next = current === 'dark' ? 'light' : 'dark';
            applyTheme(next);
            persistTheme(next);
        });
    }

    document.addEventListener('DOMContentLoaded', function () {
        applyTheme(getPreferredTheme());
        initToggle();
    });
})();
