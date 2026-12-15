(() => {
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const bundled = document.body.classList.contains('preview-bundle');
    const pendingKey = 'portfolio-project-entry';
    let frame = 0;
    let pendingVisit = null;
    let activeVisit = null;

    function rememberVisit(visit) {
        activeVisit = visit;
        try { history.replaceState({...history.state, portfolioVisit: visit}, ''); }
        catch { /* Native fragment links also work in restricted previews. */ }
    }

    function pageAt(address) {
        const url = new URL(address, location.href);
        const file = url.pathname.replace(/\/index\.html$/, '/');
        const section = bundled ? document.getElementById(url.hash.slice(1) || 'home')?.closest('.preview-page')?.id : '';
        return [url.origin, file, url.search, section].join('|');
    }

    function handleLink(event) {
        if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        const link = event.target.closest('a[href]');
        if (!link || link.target === '_blank') return;
        if (link.classList.contains('skip-link')) {
            const main = (link.closest('.preview-page') || document).querySelector('main');
            if (main) {
                event.preventDefault();
                main.focus({preventScroll: true});
                main.scrollIntoView({block: 'start', behavior: 'instant'});
            }
        } else if (link.hasAttribute('data-project-entry')) {
            const focusId = link.closest('details')?.querySelector('summary')?.id || link.id;
            const visit = {from: location.href, to: link.href, focusId};
            if (bundled) pendingVisit = visit;
            else {
                // Save the exact source in this history entry, even when the
                // browser rebuilds the page instead of restoring it from cache.
                try { history.replaceState({...history.state, portfolioSource: focusId}, ''); }
                catch { /* The fragment in the return link is still usable. */ }
                try { sessionStorage.setItem(pendingKey, JSON.stringify(visit)); }
                catch { /* Storage is optional. */ }
            }
        } else if (link.hasAttribute('data-project-return') && activeVisit?.to === location.href &&
                   pageAt(link.href) === pageAt(activeVisit.from) && history.length > 1) {
            event.preventDefault();
            history.back();
        }
    }

    function readArrival() {
        activeVisit = history.state?.portfolioVisit || null;
        if (bundled) {
            if (pendingVisit?.to === location.href) rememberVisit(pendingVisit);
            pendingVisit = null;
        } else {
            try {
                const visit = JSON.parse(sessionStorage.getItem(pendingKey));
                sessionStorage.removeItem(pendingKey);
                if (visit?.to === location.href && document.referrer && pageAt(visit.from) === pageAt(document.referrer)) {
                    rememberVisit(visit);
                }
            } catch { /* The links carry their own return destinations. */ }
        }
    }

    function updateScroll() {
        frame = 0;
        const range = document.documentElement.scrollHeight - window.innerHeight;
        const fraction = range > 0 ? Math.min(1, Math.max(0, window.scrollY / range)) : 0;
        document.querySelectorAll('.scroll-progress').forEach(bar => {
            bar.style.width = (fraction * 100) + '%';
        });
        document.querySelectorAll('.scroll-top').forEach(button => {
            button.hidden = window.scrollY <= 400;
            button.classList.toggle('visible', !button.hidden);
        });
    }

    function updateRoute(moveFocus, restoreId) {
        const target = document.getElementById(location.hash.slice(1));
        if (bundled) {
            const page = target?.closest('.preview-page') || document.getElementById('home');
            document.title = page.dataset.title;
            if (moveFocus) {
                const restore = restoreId && document.getElementById(restoreId);
                if (restore && page.contains(restore)) {
                    restore.focus({preventScroll: true});
                    restore.scrollIntoView({block: 'center', behavior: 'instant'});
                } else if (!target || target === page || target.classList.contains('entry-marker')) {
                    page.querySelector('main')?.focus({preventScroll: true});
                    window.scrollTo({top: 0, behavior: 'instant'});
                } else if (target.matches('[tabindex], summary, a[href]')) {
                    target.focus({preventScroll: true});
                }
            }
        }
        updateScroll();
    }

    window.addEventListener('scroll', () => {
        if (!frame) frame = requestAnimationFrame(updateScroll);
    }, {passive: true});
    window.addEventListener('resize', updateScroll);
    document.addEventListener('click', handleLink);
    window.addEventListener('hashchange', event => {
        const prior = activeVisit;
        readArrival();
        const restore = prior?.to === event.oldURL && prior.from === event.newURL ? prior.focusId : null;
        updateRoute(true, restore);
    });
    window.addEventListener('pageshow', () => {
        const source = history.state?.portfolioSource;
        if (!bundled && source) {
            const control = document.getElementById(source);
            if (control?.matches('summary.tile-toggle, a[data-project-entry]')) {
                if (control.matches('summary')) control.parentElement.open = true;
                // Wait until native history scroll restoration has finished.
                requestAnimationFrame(() => {
                    control.focus({preventScroll: true});
                    const rect = control.getBoundingClientRect();
                    const header = document.querySelector('nav')?.getBoundingClientRect().bottom || 0;
                    if (rect.top < header || rect.bottom > window.innerHeight) {
                        control.scrollIntoView({block: 'center', behavior: 'instant'});
                    }
                });
            }
            try { history.replaceState({...history.state, portfolioSource: null}, ''); }
            catch { /* Focus can still be restored on this visit. */ }
        }
        readArrival();
        updateRoute(false);
    });
    document.addEventListener('keydown', event => {
        if (event.key !== 'Escape') return;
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
    document.querySelectorAll('.scroll-top').forEach(button => {
        button.addEventListener('click', () => {
            const main = (button.closest('.preview-page') || document).querySelector('main');
            main?.focus({preventScroll: true});
            window.scrollTo({top: 0, behavior: reducedMotion.matches ? 'instant' : 'smooth'});
        });
    });
    if ('IntersectionObserver' in window && !reducedMotion.matches) {
        const observer = new IntersectionObserver(entries => {
            for (const entry of entries) {
                if (entry.isIntersecting) {
                    entry.target.classList.add('visible');
                    observer.unobserve(entry.target);
                }
            }
        }, {threshold: 0.08});
        document.querySelectorAll('.fade-in').forEach(section => observer.observe(section));
    }
    readArrival();
    updateRoute(false);
})();
