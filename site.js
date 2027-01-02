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

    // Named disclosures are exclusive. Older browsers need the same rule for
    // clicks, keyboard input and cards opened when returning from a project.
    if (!('name' in document.createElement('details'))) {
        const projectTiles = document.querySelectorAll('details.tile-disclosure');
        for (const tile of projectTiles) {
            tile.addEventListener('toggle', () => {
                if (!tile.open) return;
                for (const other of projectTiles) {
                    if (other !== tile && other.open) other.open = false;
                }
            });
        }
    }

    // Native details/summary handles keyboard and no-script use. Animate height only.
    for (const row of document.querySelectorAll('details.skill-row')) {
        const summary = row.querySelector('summary');
        const panel = row.querySelector('.skill-content');
        let running;
        let expanding = false;
        function toggleSkill(opening) {
            if (reduce.matches || !panel.animate) {
                running?.cancel();
                running = null;
                row.open = opening;
                return;
            }
            const start = row.open ? panel.getBoundingClientRect().height : 0;
            running?.cancel();
            expanding = opening;
            if (opening) row.open = true;
            const end = opening ? panel.scrollHeight : 0;
            running = panel.animate([{height: start + 'px'}, {height: end + 'px'}],
                {duration: opening ? 185 : 155, easing: 'ease-out'});
            running.onfinish = () => {
                row.open = opening;
                running = null;
            };
        }
        summary.addEventListener('click', event => {
            event.preventDefault();
            toggleSkill(running ? !expanding : !row.open);
        });
        row.addEventListener('keydown', event => {
            if (event.key === 'Escape' && row.open) {
                event.preventDefault();
                toggleSkill(false);
                summary.focus({preventScroll:true});
            }
        });
    }

    // Use the same address for the draft, clipboard and manual fallback.
    const copy = document.querySelector('.copy-contact');
    const contact = document.querySelector('#contact .email-fallback');
    if (contact && copy && navigator.clipboard?.writeText) {
        const address = decodeURIComponent(new URL(contact.href).pathname);
        const text = copy.querySelector('span');
        const original = text.textContent;
        let restore;
        copy.hidden = false;
        copy.addEventListener('click', async () => {
            clearTimeout(restore);
            try {
                await navigator.clipboard.writeText(address);
                copy.classList.remove('tip-dismissed');
                copy.dataset.copied = '';
                text.textContent = 'Copied';
                restore = setTimeout(() => {
                    delete copy.dataset.copied;
                    text.textContent = original;
                }, 2400);
            } catch {
                copy.hidden = true;
                // Provide a selectable fallback instead of a false success state.
                contact.focus({preventScroll:true});
                const range = document.createRange();
                range.selectNodeContents(contact);
                const selection = window.getSelection();
                if (selection) {
                    selection.removeAllRanges();
                    selection.addRange(range);
                }
            }
        });
    }

    // Native choices + links to the original images still work without JavaScript.
    const gallery = document.querySelector('.lab-shots');
    const zoom = document.querySelector('#lab-zoom');
    if (gallery && zoom?.showModal) {
        const original = Array.from(gallery.querySelectorAll('input.view-switch'));
        const images = Array.from(gallery.querySelectorAll('.screen img'));
        const active = zoom.querySelector('img');
        const title = zoom.querySelector('strong');
        const description = zoom.querySelector('#zoom-note');
        const switches = zoom.querySelector('.zoom-controls');
        const names = original.map(choice => choice.labels[0].textContent);
        // The labels and radio buttons also work on their own, without thumbnails.
        const isGapLab = gallery.classList.contains('gap-shots');
        if (isGapLab) {
            original.forEach((choice, i) => {
                const thumbnail = images[i].cloneNode(false);
                thumbnail.alt = '';
                thumbnail.className = 'gallery-thumb';
                thumbnail.setAttribute('aria-hidden', 'true');
                choice.labels[0].prepend(thumbnail);
            });
        }
        const controls = names.map((name, i) => {
            const button = document.createElement('button');
            button.type = 'button';
            button.textContent = name;
            button.addEventListener('click', () => select(i));
            switches.append(button);
            return button;
        });
        let position = 0;
        const openers = Array.from(gallery.querySelectorAll('.enlarge'));
        function select(i) {
            position = i;
            original[i].checked = true;
            active.src = images[i].src;
            active.alt = images[i].alt;
            title.textContent = (isGapLab ? 'GAP Lab' : 'Shortlist Studio') + ' · ' + names[i];
            description.textContent = document.getElementById(original[i].getAttribute('aria-describedby')).textContent;
            controls.forEach((control, n) => control.setAttribute('aria-pressed', String(n === i)));
        }
        openers.forEach((opener, i) => {
            opener.setAttribute('aria-haspopup','dialog');
            opener.setAttribute('aria-controls',zoom.id);
            opener.addEventListener('click', event => {
                if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
                event.preventDefault();
                select(i);
                zoom.showModal();
            });
        });
        zoom.querySelector('.zoom-close').addEventListener('click', () => zoom.close());
        zoom.addEventListener('keydown', event => {
            if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
            if (event.key !== 'ArrowRight' && event.key !== 'ArrowLeft') return;
            event.preventDefault();
            select((position + (event.key === 'ArrowRight' ? 1 : -1) + original.length) % original.length);
            controls[position].focus({preventScroll:true});
        });
        zoom.addEventListener('click', event => {
            if (event.target === zoom) zoom.close();
        });
        zoom.addEventListener('close', () => openers[position].focus({preventScroll:true}));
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
        if (link.matches('[data-project-entry],[data-bio-project]')) {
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

    // A direct skill link reveals the supporting details. Normal page visits stay compact.
    function openEvidence() {
        if (['#ai-review', '#reporting'].includes(location.hash)) {
            const example = document.getElementById(location.hash.slice(1))?.querySelector('details.report-method');
            if (example) example.open = true;
        }
    }

    function syncCategory() {
        for (const item of document.querySelectorAll('.catalog-jumps a')) {
            if (item.hash === location.hash) item.setAttribute('aria-current', 'location');
            else item.removeAttribute('aria-current');
        }
    }

    function restoreCard(id) {
        const control = document.getElementById(id);
        if (!control?.matches('summary.tile-toggle, a[data-project-entry], a[data-bio-project]')) return;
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
        openEvidence();
        syncCategory();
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
        openEvidence();
        syncCategory();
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
        if (window.ResizeObserver) new ResizeObserver(update).observe(document.body);
        update();
    }
})();
