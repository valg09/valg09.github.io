(() => {
    'use strict';

    const reduce = matchMedia('(prefers-reduced-motion: reduce)');
    const compact = matchMedia('(max-width: 60rem)');
    const nav = document.querySelector('.gv-nav');
    const toggle = nav.querySelector('.gv-slide');
    const panel = nav.querySelector('.gv-panel');
    const close = nav.querySelector('.gv-close-nav');
    const privacy = document.querySelector('.gv-notice');

    function closeMenu(restoreFocus = false) {
        if (!nav.classList.contains('is-open')) return;
        nav.classList.remove('is-open');
        toggle.setAttribute('aria-expanded', 'false');
        if (restoreFocus) toggle.focus({preventScroll: true});
    }

    function layout() {
        closeMenu();
        nav.classList.toggle('gv-phone', compact.matches);
    }

    nav.classList.add('nav-drawer');
    layout();
    compact.addEventListener('change', layout);
    toggle.addEventListener('click', () => {
        if (nav.classList.contains('is-open')) return closeMenu(true);
        nav.classList.add('is-open');
        toggle.setAttribute('aria-expanded', 'true');
        panel.scrollTop = 0;
        close.focus({preventScroll: true});
    });
    close.addEventListener('click', () => closeMenu(true));
    nav.querySelector('.gv-scrim').addEventListener('click', () => closeMenu(true));
    document.addEventListener('focusin', event => {
        if (!nav.contains(event.target)) closeMenu();
    });
    nav.addEventListener('keydown', event => {
        if (!nav.classList.contains('is-open') || event.key !== 'Tab') return;
        const lastLink = Array.from(panel.querySelectorAll('a')).pop();
        if (event.shiftKey && event.target === close) {
            event.preventDefault();
            lastLink.focus();
        } else if (!event.shiftKey && event.target === lastLink) {
            event.preventDefault();
            close.focus();
        }
    });

    document.querySelector('.gv-privacy').addEventListener('click', () => privacy.showModal());
    privacy.querySelectorAll('button').forEach(button => {
        button.addEventListener('click', () => privacy.close());
    });
    document.querySelector('.gv-up').addEventListener('click', () => {
        nav.querySelector('.gv-word').focus({preventScroll: true});
        window.scrollTo({top: 0, behavior: reduce.matches ? 'instant' : 'smooth'});
    });

    // Read the image and its alternative text from the same figure at both sizes.
    const lab = document.querySelector('.lab-window');
    if (lab) {
        const switcher = lab.querySelector('.lab-switch');
        const screens = lab.querySelectorAll('.lab-screens figure');
        const expand = lab.querySelector('.lab-expand');
        const viewer = document.getElementById('lab-zoom');
        const preview = viewer.querySelector('img');

        for (const button of switcher.querySelectorAll('button')) {
            button.addEventListener('click', () => {
                for (const screen of screens) {
                    screen.hidden = screen.id !== button.getAttribute('aria-controls');
                }
                for (const choice of switcher.querySelectorAll('button')) {
                    choice.setAttribute('aria-pressed', String(choice === button));
                }
            });
        }
        switcher.hidden = false;
        if (typeof viewer.showModal === 'function') {
            expand.hidden = false;
            expand.addEventListener('click', () => {
                const image = lab.querySelector('figure:not([hidden]) img');
                preview.src = image.src;
                preview.alt = image.alt;
                viewer.showModal();
            });
            viewer.querySelector('button').addEventListener('click', () => viewer.close());
            viewer.addEventListener('click', event => {
                if (event.target === viewer) viewer.close();
            });
        }
    }

    // Keep only local paths and a card ID. Deep links always have an HTML return path.
    const key = 'portfolio-project-entry';
    let visit = null;

    function path(url) {
        return new URL(url, location.href).pathname.replace(/\/index\.html$/, '/');
    }

    function readArrival() {
        visit = history.state?.portfolioVisit || null;
        try {
            const pending = sessionStorage.getItem(key);
            sessionStorage.removeItem(key);
            const item = JSON.parse(pending);
            if (item && item.to === location.pathname + location.hash &&
                document.referrer && new URL(document.referrer).origin === location.origin &&
                item.from === path(document.referrer)) {
                history.replaceState({...history.state, portfolioVisit: item}, '');
                visit = item;
            }
        } catch { /* Navigation works without storage. */ }
    }

    document.addEventListener('click', event => {
        if (event.defaultPrevented || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        const link = event.target.closest('a[href]');
        if (!link || link.target === '_blank') return;
        closeMenu();
        if (link.hasAttribute('data-project-entry')) {
            const id = link.closest('details')?.querySelector('summary')?.id || link.id;
            try {
                history.replaceState({...history.state, portfolioSource: id}, '');
                sessionStorage.setItem(key, JSON.stringify({
                    from: path(location.href), to: link.pathname + link.hash, id
                }));
            } catch { /* The return link also identifies the origin. */ }
        } else if (link.hasAttribute('data-project-return') && visit &&
                   visit.to === location.pathname + location.hash && path(link.href) === visit.from &&
                   link.hash === '#' + visit.id && history.length > 1) {
            event.preventDefault();
            history.back();
        }
    });

    // A link from the AWS card should land on the training example, already open.
    function openLinkedTraining() {
        if (location.hash === '#aws-labs') {
            const training = document.querySelector('details#aws-labs');
            if (training) training.open = true;
        }
    }

    function restoreCard(id) {
        const control = document.getElementById(id);
        if (!control?.matches('summary.tile-toggle, a[data-project-entry]')) return;
        if (control.matches('summary')) control.parentElement.open = true;
        requestAnimationFrame(() => {
            control.focus({preventScroll: true});
            const rect = control.getBoundingClientRect();
            if (rect.top < nav.getBoundingClientRect().bottom || rect.bottom > window.innerHeight) {
                control.scrollIntoView({block: 'center', behavior: 'instant'});
            }
        });
    }
    window.addEventListener('pageshow', () => {
        layout();
        openLinkedTraining();
        const id = history.state?.portfolioSource;
        restoreCard(id || location.hash.slice(1));
        if (id) {
            try { history.replaceState({...history.state, portfolioSource: null}, ''); }
            catch { /* The focused card is still available. */ }
        }
        readArrival();
    });
    window.addEventListener('hashchange', () => {
        closeMenu();
        if (privacy.open) privacy.close();
        openLinkedTraining();
        restoreCard(location.hash.slice(1));
    });
    document.addEventListener('keydown', event => {
        if (event.key !== 'Escape') return;
        closeMenu(true);
        document.querySelectorAll('.with-tip:hover, .with-tip:focus').forEach(control => {
            control.classList.add('tip-dismissed');
        });
        const disclosure = event.target.closest('.tile-disclosure[open]');
        if (disclosure) {
            event.preventDefault();
            disclosure.open = false;
            disclosure.querySelector('summary').focus({preventScroll: true});
        }
    });
    for (const control of document.querySelectorAll('.with-tip')) {
        const reset = () => control.classList.remove('tip-dismissed');
        control.addEventListener('pointerenter', reset);
        control.addEventListener('focus', reset);
    }

    const bar = document.querySelector('.scroll-progress');
    if (bar) {
        let frame = 0;
        const update = () => {
            frame = 0;
            const range = document.documentElement.scrollHeight - innerHeight;
            bar.style.width = (range > 0 ? Math.min(1, Math.max(0, scrollY / range)) * 100 : 0) + '%';
        };
        window.addEventListener('scroll', () => {
            if (!frame) frame = requestAnimationFrame(update);
        }, {passive:true});
        window.addEventListener('resize', update);
        update();
    }
    if ('IntersectionObserver' in window && !reduce.matches) {
        const observer = new IntersectionObserver(entries => {
            for (const entry of entries) {
                if (entry.isIntersecting) {
                    entry.target.classList.add('visible');
                    observer.unobserve(entry.target);
                }
            }
        });
        document.querySelectorAll('.fade-in').forEach(section => observer.observe(section));
    }
})();
