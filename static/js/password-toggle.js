(function () {
    function setIconState(iconEl, visible) {
        if (!iconEl) return;
        iconEl.classList.remove('fa-eye', 'fa-eye-slash', 'blink-eye');
        if (visible) {
            iconEl.classList.add('fa-eye-slash');
        } else {
            iconEl.classList.add('fa-eye', 'blink-eye');
        }
    }

    function togglePassword(buttonEl) {
        const targetId = buttonEl.getAttribute('data-password-target');
        if (!targetId) return;

        const inputEl = document.getElementById(targetId);
        if (!inputEl) return;

        const isVisible = inputEl.getAttribute('type') === 'text';
        inputEl.setAttribute('type', isVisible ? 'password' : 'text');

        const iconEl = buttonEl.querySelector('i');
        setIconState(iconEl, !isVisible);

        buttonEl.setAttribute('aria-pressed', (!isVisible).toString());
        buttonEl.setAttribute('title', !isVisible ? 'Hide password' : 'Show password');
    }

    document.addEventListener('click', function (e) {
        const buttonEl = e.target.closest('[data-password-toggle]');
        if (!buttonEl) return;
        e.preventDefault();
        togglePassword(buttonEl);
    });

    document.addEventListener('DOMContentLoaded', function () {
        // Initialize icons based on initial input type.
        document.querySelectorAll('[data-password-toggle]').forEach((btn) => {
            const targetId = btn.getAttribute('data-password-target');
            const inputEl = targetId ? document.getElementById(targetId) : null;
            const visible = inputEl ? inputEl.getAttribute('type') === 'text' : false;
            setIconState(btn.querySelector('i'), visible);
            btn.setAttribute('aria-pressed', visible ? 'true' : 'false');
        });
    });
})();
