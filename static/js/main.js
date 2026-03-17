/* ============================================================
   HealthScan AI — Main JavaScript
   Counter roll-up, typewriter, stagger observer, theme toggle
   ============================================================ */

/* ── Counter Roll-Up ── */
function animateCounters() {
    document.querySelectorAll('[data-counter]').forEach(el => {
        const target = parseFloat(el.dataset.counter);
        const isFloat = String(target).includes('.');
        const decimals = isFloat ? (String(target).split('.')[1] || '').length : 0;
        const duration = 1200;
        const start = performance.now();

        function tick(now) {
            const elapsed = now - start;
            const progress = Math.min(elapsed / duration, 1);
            // ease-out cubic
            const ease = 1 - Math.pow(1 - progress, 3);
            const current = ease * target;
            el.textContent = isFloat ? current.toFixed(decimals) : Math.round(current);
            if (progress < 1) requestAnimationFrame(tick);
        }
        requestAnimationFrame(tick);
    });
}

/* ── Typewriter Effect ── */
function typewriter(el, text, speed) {
    speed = speed || 40;
    el.textContent = '';
    el.classList.add('typing-cursor');
    let i = 0;
    function type() {
        if (i < text.length) {
            el.textContent += text.charAt(i);
            i++;
            setTimeout(type, speed);
        } else {
            // Remove cursor after a delay
            setTimeout(() => el.classList.remove('typing-cursor'), 1500);
        }
    }
    type();
}

/* ── Stagger Cascade Observer ── */
function initCascade() {
    document.querySelectorAll('.cascade').forEach(container => {
        Array.from(container.children).forEach((child, i) => {
            child.setAttribute('data-i', Math.min(i, 7));
        });
    });
}

/* ── Intersection Observer for scroll animations ── */
function initScrollAnimations() {
    if (!('IntersectionObserver' in window)) return;
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('fade-in-up');
                observer.unobserve(entry.target);
            }
        });
    }, { threshold: 0.1, rootMargin: '0px 0px -40px 0px' });

    document.querySelectorAll('[data-animate]').forEach(el => {
        el.style.opacity = '0';
        observer.observe(el);
    });
}

/* ── Risk Gauge Class ── */
function initRiskGaugeClass() {
    document.querySelectorAll('.risk-gauge').forEach(gauge => {
        const fill = gauge.querySelector('.gauge-fill');
        if (!fill) return;
        const score = parseInt(fill.dataset.score);
        if (score < 30) gauge.classList.add('low');
        else if (score < 60) gauge.classList.add('med');
        else gauge.classList.add('high');
    });
}

/* ── Init on DOM ready ── */
document.addEventListener('DOMContentLoaded', () => {
    initCascade();
    initScrollAnimations();
    initRiskGaugeClass();

    // Auto-run counters if stat values exist
    if (document.querySelector('[data-counter]')) {
        animateCounters();
    }

    // Auto-run typewriter if element exists
    const twEl = document.querySelector('[data-typewriter]');
    if (twEl) {
        const text = twEl.dataset.typewriter;
        typewriter(twEl, text, 35);
    }
});
