/* HANY dashboard behaviour. Plain JS, no dependencies, deferred.
 * Every feature degrades to a normal form post if this file fails to load. */
(function () {
    "use strict";

    var $ = function (s, r) { return (r || document).querySelector(s); };
    var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

    function csrf() {
        var m = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]*)/);
        if (m) { return decodeURIComponent(m[1]); }
        var i = $('input[name="csrfmiddlewaretoken"]');
        return i ? i.value : "";
    }
    function post(url, body) {
        return fetch(url, {
            method: "POST", credentials: "same-origin", body: body || new FormData(),
            headers: { "X-CSRFToken": csrf(), "X-Requested-With": "XMLHttpRequest", Accept: "application/json" }
        }).then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); });
    }

    /* ------------------------------ sidebar / theme ------------------------------ */

    var sidebar = $("#dash-sidebar"), scrim = $("#dash-scrim");
    function toggleSidebar(open) {
        sidebar.classList.toggle("is-open", open);
        scrim.classList.toggle("is-open", open);
    }
    var burger = $("#dash-menu-toggle");
    if (burger) { burger.addEventListener("click", function () { toggleSidebar(!sidebar.classList.contains("is-open")); }); }
    if (scrim) { scrim.addEventListener("click", function () { toggleSidebar(false); }); }

    var themeBtn = $("#dash-theme");
    if (themeBtn) {
        themeBtn.addEventListener("click", function () {
            var next = document.documentElement.getAttribute("data-theme") === "light" ? "dark" : "light";
            document.documentElement.setAttribute("data-theme", next);
            try { localStorage.setItem("dashTheme", next); } catch (e) {}
        });
    }

    /* dropdown menus */
    $$("[data-menu]").forEach(function (menu) {
        var btn = $("[data-menu-toggle]", menu);
        btn.addEventListener("click", function (e) { e.stopPropagation(); menu.classList.toggle("is-open"); });
    });
    document.addEventListener("click", function () { $$("[data-menu].is-open").forEach(function (m) { m.classList.remove("is-open"); }); });

    /* flash messages fade out */
    $$(".dash-flash__item--success").forEach(function (el) {
        setTimeout(function () { el.style.transition = "opacity .5s"; el.style.opacity = "0"; setTimeout(function () { el.remove(); }, 520); }, 5000);
    });

    /* ------------------------------ command palette ------------------------------ */

    (function palette() {
        var root = $("#dz-palette"), input = $("#dz-palette-input"), list = $("#dz-palette-list");
        var dataEl = $("#dash-palette-data");
        if (!root || !dataEl) { return; }
        var items = JSON.parse(dataEl.textContent || "[]");
        var shown = [], active = 0;

        function esc(s) { var d = document.createElement("div"); d.textContent = s; return d.innerHTML; }
        function score(item, q) {
            var t = item.label.toLowerCase();
            if (!q) { return 1; }
            if (t.indexOf(q) === 0) { return 3; }
            if (t.indexOf(q) > -1) { return 2; }
            var parts = q.split(/\s+/);
            return parts.every(function (p) { return t.indexOf(p) > -1; }) ? 1.5 : 0;
        }
        function render() {
            var q = input.value.trim().toLowerCase();
            shown = items.map(function (it) { return { it: it, s: score(it, q) }; })
                .filter(function (x) { return x.s > 0; })
                .sort(function (a, b) { return b.s - a.s; }).slice(0, 40).map(function (x) { return x.it; });
            if (!shown.length) { list.innerHTML = '<div class="dz-palette__empty">Nothing matches “' + esc(input.value) + '”.</div>'; return; }
            var html = "", last = "";
            shown.forEach(function (it, i) {
                if (it.group !== last) { html += '<div class="dz-palette__group">' + esc(it.group) + "</div>"; last = it.group; }
                html += '<a class="dz-palette__item' + (i === active ? " is-active" : "") + '" href="' + esc(it.url) + '" data-i="' + i + '"><i class="' + esc(it.icon) + '"></i><span>' + esc(it.label) + "</span></a>";
            });
            list.innerHTML = html;
            var cur = $(".is-active", list);
            if (cur && cur.scrollIntoView) { cur.scrollIntoView({ block: "nearest" }); }
        }
        function open() { root.classList.add("is-open"); input.value = ""; active = 0; render(); setTimeout(function () { input.focus(); }, 10); }
        function close() { root.classList.remove("is-open"); }
        $$("[data-palette-open]").forEach(function (b) { b.addEventListener("click", open); });
        root.addEventListener("click", function (e) { if (e.target === root) { close(); } });
        input.addEventListener("input", function () { active = 0; render(); });
        input.addEventListener("keydown", function (e) {
            if (e.key === "ArrowDown") { e.preventDefault(); active = Math.min(active + 1, shown.length - 1); render(); }
            else if (e.key === "ArrowUp") { e.preventDefault(); active = Math.max(active - 1, 0); render(); }
            else if (e.key === "Enter" && shown[active]) { window.location.href = shown[active].url; }
            else if (e.key === "Escape") { close(); }
        });
        document.addEventListener("keydown", function (e) {
            var tag = (e.target.tagName || "").toLowerCase();
            if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); root.classList.contains("is-open") ? close() : open(); }
            else if (e.key === "/" && tag !== "input" && tag !== "textarea" && tag !== "select") { e.preventDefault(); open(); }
            else if (e.key === "Escape") { close(); }
        });
    })();

    /* ------------------------------ list page: switches, quick edit, bulk ------------------------------ */

    document.addEventListener("click", function (e) {
        var sw = e.target.closest("[data-toggle-url]");
        if (!sw) { return; }
        e.preventDefault();
        sw.classList.add("is-busy");
        post(sw.dataset.toggleUrl).then(function (res) {
            if (res.ok) { sw.setAttribute("aria-checked", res.j.value ? "true" : "false"); }
        }).catch(function () {}).then(function () { sw.classList.remove("is-busy"); });
    });

    document.addEventListener("change", function (e) {
        var inp = e.target.closest("[data-set-url]");
        if (!inp) { return; }
        var fd = new FormData(); fd.append("value", inp.value);
        inp.classList.remove("is-saved", "is-error");
        post(inp.dataset.setUrl, fd).then(function (res) {
            inp.classList.add(res.ok ? "is-saved" : "is-error");
            if (!res.ok) { inp.title = res.j.error || "Could not save"; }
            setTimeout(function () { inp.classList.remove("is-saved"); }, 1400);
        }).catch(function () { inp.classList.add("is-error"); });
    });

    (function bulk() {
        var all = $("[data-bulk-all]"), bar = $("[data-bulkbar]");
        if (!all || !bar) { return; }
        var rows = $$("[data-bulk-row]"), count = $("[data-bulk-count]", bar);
        function sync() {
            var n = rows.filter(function (r) { return r.checked; }).length;
            bar.classList.toggle("is-on", n > 0);
            count.textContent = n;
            all.checked = n === rows.length && n > 0;
        }
        all.addEventListener("change", function () { rows.forEach(function (r) { r.checked = all.checked; }); sync(); });
        rows.forEach(function (r) { r.addEventListener("change", sync); });
    })();

    document.addEventListener("click", function (e) {
        var c = e.target.closest("[data-confirm]");
        if (c && !window.confirm(c.dataset.confirm)) { e.preventDefault(); }
    });

    /* ------------------------------ picture fields ------------------------------ */

    var MAX_SIDE = 1600;

    function shrink(file) {
        /* Resize in the browser: Vercel rejects bodies over ~4.5 MB and phone photos are bigger. */
        return new Promise(function (resolve) {
            if (!window.createImageBitmap || file.type === "image/gif") { return resolve(file); }
            createImageBitmap(file).then(function (bmp) {
                var scale = Math.min(1, MAX_SIDE / Math.max(bmp.width, bmp.height));
                var w = Math.round(bmp.width * scale), h = Math.round(bmp.height * scale);
                var canvas = document.createElement("canvas");
                canvas.width = w; canvas.height = h;
                canvas.getContext("2d").drawImage(bmp, 0, 0, w, h);
                canvas.toBlob(function (blob) {
                    resolve(blob && blob.size < file.size ? new File([blob], (file.name || "photo").replace(/\.\w+$/, "") + ".webp", { type: "image/webp" }) : file);
                }, "image/webp", 0.85);
            }).catch(function () { resolve(file); });
        });
    }

    $$("[data-image-field]").forEach(function (box) {
        var url = $("[data-image-url]", box), file = $("[data-image-file]", box);
        var img = $("[data-image-preview]", box), empty = $("[data-image-empty]", box), status = $("[data-image-status]", box);
        function preview() {
            var v = url.value.trim();
            if (v) { img.src = v; img.hidden = false; empty.hidden = true; }
            else { img.removeAttribute("src"); img.hidden = true; empty.hidden = false; }
        }
        function say(msg, kind) { status.textContent = msg || ""; status.className = "dz-image__status" + (kind ? " is-" + kind : ""); }
        url.addEventListener("change", preview);
        $("[data-image-clear]", box).addEventListener("click", function () { url.value = ""; file.value = ""; preview(); say(""); });
        file.addEventListener("change", function () {
            var f = file.files[0];
            if (!f) { return; }
            say("Preparing…");
            shrink(f).then(function (small) {
                say("Uploading…");
                var fd = new FormData(); fd.append("file", small, small.name || "photo.webp");
                return post(dashboardUploadUrl(), fd);
            }).then(function (res) {
                if (!res.ok) { throw new Error(res.j.error || "Upload failed"); }
                url.value = res.j.url; file.value = ""; preview();
                say("Uploaded (" + Math.round(res.j.size / 1024) + " KB)", "ok");
            }).catch(function (err) {
                /* leave the file selected: the normal form post will upload it as a fallback */
                say(err.message + " — it will be sent when you save.", "error");
            });
        });
    });
    function dashboardUploadUrl() { return "/dashboard/media/upload/"; }

    /* media library: shrink each chosen photo in the browser, upload, then reload */
    (function library() {
        var inp = $("[data-media-multi]");
        if (!inp) { return; }
        var status = $("[data-media-status]");
        inp.addEventListener("change", function () {
            var files = Array.prototype.slice.call(inp.files), done = 0, failed = 0;
            if (!files.length) { return; }
            function next() {
                if (!files.length) {
                    status.textContent = failed ? done + " uploaded, " + failed + " failed" : "Done";
                    if (!failed) { window.location.reload(); }
                    return;
                }
                var f = files.shift();
                status.textContent = "Uploading " + (done + failed + 1) + "…";
                shrink(f).then(function (small) {
                    var fd = new FormData(); fd.append("file", small, small.name || "photo.webp");
                    return post(dashboardUploadUrl(), fd);
                }).then(function (res) { res.ok ? done++ : failed++; }).catch(function () { failed++; }).then(next);
            }
            next();
        });
    })();

    /* ------------------------------ inline rows (sizes / flavours) ------------------------------ */

    $$("[data-formset]").forEach(function (fs) {
        var prefix = fs.dataset.formset, total = $('input[name="' + prefix + '-TOTAL_FORMS"]');
        var tpl = $("template", fs), body = $("tbody", fs);
        var add = $("[data-add-row]", fs);
        if (add && tpl) {
            add.addEventListener("click", function () {
                var n = parseInt(total.value, 10);
                var tmp = document.createElement("tbody");
                tmp.innerHTML = tpl.innerHTML.replace(/__prefix__/g, n);
                while (tmp.firstChild) { body.appendChild(tmp.firstChild); }
                total.value = n + 1;
                var first = $("tr:last-child input:not([type=hidden]), tr:last-child select", body);
                if (first) { first.focus(); }
            });
        }
        fs.addEventListener("change", function (e) {
            if (e.target.matches("input[name$='-DELETE']")) { e.target.closest("tr").classList.toggle("is-deleted", e.target.checked); }
        });
    });

    /* ------------------------------ unsaved changes ------------------------------ */

    var guarded = $("form[data-guard]");
    if (guarded) {
        var dirty = false, submitting = false;
        guarded.addEventListener("input", function () { dirty = true; });
        guarded.addEventListener("submit", function () { submitting = true; });
        window.addEventListener("beforeunload", function (e) { if (dirty && !submitting) { e.preventDefault(); e.returnValue = ""; } });
    }

    /* Arabic/English switching lives in i18n.js */
})();
