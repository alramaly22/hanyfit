/* Site header behaviour: open/close the mobile menu, lock page scroll, add a shadow on scroll.
   Uses the same `show-menu` class the older page scripts use, so both can run together safely. */
(function () {
    var header = document.getElementById('header');
    var menu = document.getElementById('nav-menu');
    var toggle = document.getElementById('nav-toggle');
    var close = document.getElementById('nav-close');
    if (!header || !menu) return;

    function setOpen(open) {
        menu.classList.toggle('show-menu', open);
        document.body.classList.toggle('menu-open', open);
        if (toggle) toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
        if (open && close) close.focus({ preventScroll: true });
        if (!open && toggle && document.activeElement === close) toggle.focus({ preventScroll: true });
    }
    if (toggle) toggle.addEventListener('click', function () { setOpen(true); });
    if (close) close.addEventListener('click', function () { setOpen(false); });
    menu.addEventListener('click', function (e) { if (e.target.closest('a.nav__link')) setOpen(false); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') setOpen(false); });
    window.addEventListener('resize', function () { if (window.innerWidth >= 1180) setOpen(false); });

    var ticking = false;
    function onScroll() {
        if (ticking) return;
        ticking = true;
        requestAnimationFrame(function () {
            header.classList.toggle('is-scrolled', window.scrollY > 8);
            ticking = false;
        });
    }
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
})();
