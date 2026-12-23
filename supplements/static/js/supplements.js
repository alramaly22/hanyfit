/* HanyFit Supplements storefront.
 *
 * Plain JavaScript, no dependencies, and nothing here is required for the
 * store to work: every card and the product picker are real <form>s that POST
 * to the server, so with scripts off the shop still buys. This file only makes
 * it faster (add without reloading, quick view, type-ahead search, wishlist).
 *
 * There is no login anywhere, so "wishlist" and "recently viewed" live in the
 * visitor's browser (localStorage), keyed by product slug.
 */
(function () {
    "use strict";

    var root = document.querySelector("[data-sp-root]");
    if (!root) { return; }

    /* ------------------------------ helpers ------------------------------ */

    function $(sel, scope) { return (scope || document).querySelector(sel); }
    function $$(sel, scope) { return Array.prototype.slice.call((scope || document).querySelectorAll(sel)); }

    var CURRENCY = root.dataset.currency || "EGP";

    function store(key, fallback) {
        try {
            var raw = window.localStorage.getItem(key);
            return raw ? JSON.parse(raw) : fallback;
        } catch (e) { return fallback; }
    }
    function save(key, value) {
        try { window.localStorage.setItem(key, JSON.stringify(value)); } catch (e) { /* private mode */ }
    }

    function csrf() {
        var input = $('#csrf-holder input[name="csrfmiddlewaretoken"]');
        if (input) { return input.value; }
        var m = document.cookie.match(/(^|;\s*)csrftoken=([^;]*)/);
        return m ? decodeURIComponent(m[2]) : "";
    }

    /* Same output as the `money` template filter: "1,250 EGP" / "1,250.50 EGP". */
    function money(value, currency) {
        var n = parseFloat(value);
        var cur = currency || CURRENCY;
        if (isNaN(n)) { return value + " " + cur; }
        var t = Number.isInteger(n) ? n.toLocaleString("en-US")
            : n.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
        return t + " " + cur;
    }

    /* ----------------------------- translations ---------------------------- */
    /* language.js owns the Arabic/English switch. Its dictionary is a global
       `let lang`, so the store's own strings are merged into it here (this
       script loads after it and before DOMContentLoaded applies the language). */

    var EN = {
        spcontact: "Contact Us", spshipping: "Fast Shipping", spshipping2: "All-Over Egypt",
        spallcats: "All Categories", spdeals: "Promotions", spshop: "Shop", spbrands: "Brands",
        sptrack: "Track order", spnew: "New", spflavors: "flavors", spfrom: "From", spsold: "Sold out",
        spselect: "Select options", spadd: "Add To Cart", spshowing: "Showing", spof: "of",
        spresults: "results", spsearchfor: "Search results for", spfilters: "Filters", spshow: "Show",
        spnone: "No products found", spnone2: "Try a different word, or clear the filters.",
        spclear: "Clear filters", spprice: "Filter By Price", spprice1: "Price", spapply: "Filter",
        spbrand: "Brand", spflavor: "Flavor", spsize: "Size", spinstock: "In stock only",
        sphelp: "Need help choosing?", sphelp2: "Ask Coach Hany's team on WhatsApp — we'll match a product to your goal.",
        sphero0: "COACH-APPROVED · AUTHENTIC", sphero1: "Fuel the work. Own the result.",
        sphero2: "Protein, creatine and the essentials — genuine products, fast delivery across Egypt, no account needed.",
        sphero3: "Shop all", sptrust1: "100% authentic", sptrust2: "Fast delivery", sptrust3: "Secure online payment",
        spstrip: "Free shipping on orders over", spcats: "Shop by category", spbest: "Best sellers",
        spviewall: "View all", spnewarr: "New arrivals", sprecent: "Recently viewed",
        spwhy1: "Genuine products", spwhy1p: "Sourced from trusted distributors — never fakes.",
        spwhy2: "Delivery across Egypt", spwhy2p: "Order today, we ship fast to every governorate.",
        spwhy3: "Secure payment", spwhy3p: "Pay online by card or wallet through Fawaterk.",
        spwhy4: "Real advice", spwhy4p: "Not sure what to pick? Chat with our team.",
        spwishadd: "Add to wishlist", spwishrem: "Saved to wishlist", spdesc: "Description", sphow: "How to use",
        spingr: "Supplement facts", sprelated: "You may also like", spdetails: "View full details",
        spwish: "Wishlist", spwishnote: "Saved on this device — no account needed.", spwishempty: "Nothing saved yet",
        sptrack2: "Enter your order number and the phone number you used at checkout.",
        sptrack3: "Order number", sptrack4: "Phone", sptrack5: "Find my order"
    };
    var AR = {
        spcontact: "تواصل معنا", spshipping: "شحن سريع", spshipping2: "لكل أنحاء مصر",
        spallcats: "كل الأقسام", spdeals: "العروض", spshop: "المتجر", spbrands: "الماركات",
        sptrack: "تتبع طلبك", spnew: "جديد", spflavors: "نكهات", spfrom: "يبدأ من", spsold: "نفدت الكمية",
        spselect: "اختر النكهة والحجم", spadd: "أضف للسلة", spshowing: "عرض", spof: "من",
        spresults: "نتيجة", spsearchfor: "نتائج البحث عن", spfilters: "الفلاتر", spshow: "عرض",
        spnone: "مفيش منتجات مطابقة", spnone2: "جرّب كلمة تانية أو امسح الفلاتر.",
        spclear: "مسح الفلاتر", spprice: "فلترة بالسعر", spprice1: "السعر", spapply: "تطبيق",
        spbrand: "الماركة", spflavor: "النكهة", spsize: "الحجم", spinstock: "المتوفر فقط",
        sphelp: "محتاج مساعدة في الاختيار؟", sphelp2: "كلّم فريق الكابتن هاني على واتساب وهنرشحلك المنتج المناسب لهدفك.",
        sphero0: "معتمد من الكوتش · أصلي 100%", sphero1: "غذّي مجهودك. اصنع نتيجتك.",
        sphero2: "بروتين وكرياتين وكل الأساسيات — منتجات أصلية، توصيل سريع لكل مصر، من غير حساب.",
        sphero3: "تسوّق الآن", sptrust1: "أصلي 100%", sptrust2: "توصيل سريع", sptrust3: "دفع أونلاين آمن",
        spstrip: "شحن مجاني للطلبات فوق", spcats: "تسوّق حسب القسم", spbest: "الأكثر مبيعاً",
        spviewall: "عرض الكل", spnewarr: "وصل حديثاً", sprecent: "شاهدتها مؤخراً",
        spwhy1: "منتجات أصلية", spwhy1p: "من موزعين موثوقين — مفيش تقليد.",
        spwhy2: "توصيل لكل مصر", spwhy2p: "اطلب النهاردة وهنشحنلك بسرعة لأي محافظة.",
        spwhy3: "دفع آمن", spwhy3p: "ادفع أونلاين بالكارت أو المحفظة عن طريق فواتيرك.",
        spwhy4: "نصيحة حقيقية", spwhy4p: "مش عارف تختار؟ كلّم فريقنا.",
        spwishadd: "أضف للمفضلة", spwishrem: "في المفضلة", spdesc: "الوصف", sphow: "طريقة الاستخدام",
        spingr: "القيم الغذائية", sprelated: "ممكن يعجبك كمان", spdetails: "عرض التفاصيل الكاملة",
        spwish: "المفضلة", spwishnote: "محفوظة على جهازك — من غير حساب.", spwishempty: "لسه مفيش حاجة محفوظة",
        sptrack2: "اكتب رقم الطلب ورقم الموبايل اللي استخدمته وقت الشراء.",
        sptrack3: "رقم الطلب", sptrack4: "رقم الموبايل", sptrack5: "دوّر على طلبي"
    };
    var DYN_EN = {
        instock: "In stock", low: "Only {n} left", out: "Sold out", unavailable: "This combination is not available",
        choose: "Choose a flavor and size first.", failed: "Something went wrong. Please try again.",
        added: "Added", searchph: "Search for products", noresults: "No matches for", all: "See all results",
        products: "Products", categories: "Categories", per: "per serving"
    };
    var DYN_AR = {
        instock: "متوفر", low: "باقي {n} فقط", out: "نفدت الكمية", unavailable: "المجموعة دي مش متاحة",
        choose: "اختار النكهة والحجم الأول.", failed: "حصلت مشكلة. حاول تاني.",
        added: "تمت الإضافة", searchph: "ابحث عن منتج", noresults: "مفيش نتائج لـ", all: "عرض كل النتائج",
        products: "المنتجات", categories: "الأقسام", per: "للحصة"
    };

    if (typeof lang !== "undefined" && lang.en && lang.ar) {
        Object.assign(lang.en, EN);
        Object.assign(lang.ar, AR);
    }

    function currentLang() {
        try { return window.localStorage.getItem("siteLang") || "en"; } catch (e) { return "en"; }
    }
    function t(key, vars) {
        var dict = currentLang() === "ar" ? DYN_AR : DYN_EN;
        var s = dict[key] || DYN_EN[key] || key;
        if (vars) { Object.keys(vars).forEach(function (k) { s = s.replace("{" + k + "}", vars[k]); }); }
        return s;
    }

    /* Content inserted after load (quick view, wishlist cards) misses the page's
       one-time translation pass, so translate those nodes here. */
    function translate(scope) {
        var dict = typeof lang !== "undefined" && lang[currentLang()];
        if (!dict) { return; }
        $$("[data-lang]", scope).forEach(function (node) {
            var key = node.getAttribute("data-lang");
            if (dict[key]) { node.textContent = dict[key]; }
        });
    }

    function applyPlaceholders() {
        $$("[data-lang-placeholder]").forEach(function (input) {
            input.placeholder = t(input.getAttribute("data-lang-placeholder"));
        });
    }
    applyPlaceholders();
    var langSelect = document.getElementById("language-selector");
    if (langSelect) { langSelect.addEventListener("change", function () { setTimeout(applyPlaceholders, 0); }); }

    /* -------------------------------- toast ------------------------------- */

    var toastHost = document.getElementById("toast-host");
    function toast(message, kind) {
        if (!toastHost || !message) { return; }
        var el = document.createElement("div");
        el.className = "shop-toast" + (kind === "error" ? " shop-toast--error" : "");
        var icon = document.createElement("i");
        icon.className = kind === "error" ? "ri-error-warning-line" : "ri-check-line";
        icon.setAttribute("aria-hidden", "true");
        var text = document.createElement("span");
        text.textContent = message;
        el.appendChild(icon); el.appendChild(text);
        toastHost.appendChild(el);
        requestAnimationFrame(function () { el.classList.add("is-visible"); });
        setTimeout(function () {
            el.classList.remove("is-visible");
            setTimeout(function () { if (el.parentNode) { el.parentNode.removeChild(el); } }, 320);
        }, 3200);
    }

    /* ----------------------------- header cart ---------------------------- */

    function updateCart(cart) {
        if (!cart) { return; }
        $$("[data-sp-cart-count]").forEach(function (b) {
            b.textContent = cart.count;
            b.classList.toggle("is-zero", !cart.count);
        });
        var total = $("[data-sp-cart-total]");
        if (total) {
            total.textContent = money(cart.subtotal, cart.currency);
            total.classList.add("is-bumped");
            setTimeout(function () { total.classList.remove("is-bumped"); }, 600);
        }
        /* Keep the site header's own bag badge in step too. */
        var bag = document.getElementById("bag-count");
        if (bag) {
            bag.textContent = cart.count;
            bag.dataset.count = cart.count;
            bag.classList.toggle("is-empty", !cart.count);
        }
    }
    (function initCount() {
        var b = $("[data-sp-cart-count]");
        if (b && !parseInt(b.textContent, 10)) { b.classList.add("is-zero"); }
    })();

    /* ---------------------------- drawer + sheets --------------------------- */

    var drawer = $("[data-sp-drawer]");
    var overlay = $("[data-sp-overlay]");

    var drawerTimer;
    function openDrawer() {
        if (!drawer) { return; }
        clearTimeout(drawerTimer);
        overlay.hidden = false;
        requestAnimationFrame(function () { overlay.classList.add("is-open"); drawer.classList.add("is-open"); });
        drawer.setAttribute("aria-hidden", "false");
        document.body.style.overflow = "hidden";
    }
    function closeDrawer() {
        if (!drawer) { return; }
        overlay.classList.remove("is-open"); drawer.classList.remove("is-open");
        drawer.setAttribute("aria-hidden", "true");
        document.body.style.overflow = "";
        drawerTimer = setTimeout(function () { overlay.hidden = true; }, 300);
    }
    $$("[data-sp-open-drawer]").forEach(function (b) { b.addEventListener("click", openDrawer); });
    $$("[data-sp-close-drawer]").forEach(function (b) { b.addEventListener("click", closeDrawer); });
    if (overlay) { overlay.addEventListener("click", closeDrawer); }

    var filters = $("[data-sp-filters]");
    var filterOverlay = $("[data-sp-filter-overlay]");
    var filterTimer;
    function openFilters() {
        if (!filters) { return; }
        clearTimeout(filterTimer);
        filterOverlay.hidden = false;
        requestAnimationFrame(function () { filterOverlay.classList.add("is-open"); filters.classList.add("is-open"); });
        document.body.style.overflow = "hidden";
    }
    function closeFilters() {
        if (!filters) { return; }
        filterOverlay.classList.remove("is-open"); filters.classList.remove("is-open");
        document.body.style.overflow = "";
        filterTimer = setTimeout(function () { filterOverlay.hidden = true; }, 300);
    }
    $$("[data-sp-open-filters]").forEach(function (b) { b.addEventListener("click", openFilters); });
    $$("[data-sp-close-filters]").forEach(function (b) { b.addEventListener("click", closeFilters); });
    if (filterOverlay) { filterOverlay.addEventListener("click", closeFilters); }

    /* ------------------------------ type-ahead ------------------------------ */

    (function search() {
        var form = $("[data-sp-search]");
        if (!form) { return; }
        var input = $("[data-sp-search-input]", form);
        var panel = $("[data-sp-suggest]", form);
        var url = root.dataset.suggestUrl;
        var timer = null, seq = 0, items = [], active = -1;

        function esc(s) {
            var d = document.createElement("div"); d.textContent = s == null ? "" : s; return d.innerHTML;
        }
        function hide() { panel.hidden = true; active = -1; }
        function setActive(i) {
            items.forEach(function (a, idx) { a.classList.toggle("is-active", idx === i); });
            active = i;
        }
        function render(data, q) {
            var html = "";
            if (data.categories.length) {
                html += '<div class="sp-suggest__label">' + esc(t("categories")) + "</div>";
                data.categories.forEach(function (c) {
                    html += '<a class="sp-suggest__cat" href="' + esc(c.url) + '"><i class="' + esc(c.icon) + '"></i><span class="sp-suggest__text"><b>' + esc(c.name) + "</b></span></a>";
                });
            }
            if (data.products.length) {
                html += '<div class="sp-suggest__label">' + esc(t("products")) + "</div>";
                data.products.forEach(function (p) {
                    html += '<a href="' + esc(p.url) + '"><img src="' + esc(p.image) + '" alt="" loading="lazy"><span class="sp-suggest__text"><b>' + esc(p.name) + "</b><small>" + esc(p.brand) + '</small></span><span class="sp-suggest__price">' + esc(p.price) + "</span></a>";
                });
                html += '<a class="sp-suggest__all" href="' + esc(form.action + "?q=" + encodeURIComponent(q)) + '">' + esc(t("all")) + "</a>";
            }
            if (!data.categories.length && !data.products.length) {
                html = '<div class="sp-suggest__empty">' + esc(t("noresults")) + " “" + esc(q) + "”</div>";
            }
            panel.innerHTML = html;
            items = $$("a", panel);
            active = -1;
            panel.hidden = false;
        }
        function fetchSuggest() {
            var q = input.value.trim();
            if (q.length < 2) { hide(); return; }
            var mine = ++seq;
            fetch(url + "?q=" + encodeURIComponent(q), { headers: { Accept: "application/json" }, credentials: "same-origin" })
                .then(function (r) { return r.json(); })
                .then(function (data) { if (mine === seq) { render(data, q); } })
                .catch(function () { /* the plain form still works */ });
        }
        input.addEventListener("input", function () { clearTimeout(timer); timer = setTimeout(fetchSuggest, 180); });
        input.addEventListener("keydown", function (e) {
            if (panel.hidden || !items.length) { return; }
            if (e.key === "ArrowDown") { e.preventDefault(); setActive((active + 1) % items.length); }
            else if (e.key === "ArrowUp") { e.preventDefault(); setActive((active - 1 + items.length) % items.length); }
            else if (e.key === "Enter" && active > -1) { e.preventDefault(); window.location.href = items[active].href; }
            else if (e.key === "Escape") { hide(); }
        });
        document.addEventListener("click", function (e) { if (!form.contains(e.target)) { hide(); } });
    })();

    /* -------------------------------- steppers ------------------------------ */

    document.addEventListener("click", function (e) {
        var btn = e.target.closest("[data-sp-stepper] [data-step]");
        if (!btn) { return; }
        e.preventDefault();
        var wrap = btn.closest("[data-sp-stepper]");
        var input = $("input", wrap);
        var max = parseInt(input.max || wrap.dataset.max || "10", 10) || 10;
        var v = parseInt(input.value, 10) || 1;
        v += btn.dataset.step === "up" ? 1 : -1;
        input.value = Math.max(1, Math.min(v, max));
    });
    document.addEventListener("change", function (e) {
        if (!e.target.matches("[data-sp-stepper] input")) { return; }
        var input = e.target;
        var max = parseInt(input.max || "10", 10) || 10;
        var v = parseInt(input.value, 10) || 1;
        input.value = Math.max(1, Math.min(v, max));
    });

    /* -------------------------------- add to bag ----------------------------- */

    function track(event, props, eventId) {
        if (typeof window.ttq === "undefined") { return; }
        try {
            if (eventId) { window.ttq.track(event, props || {}, { event_id: eventId }); }
            else { window.ttq.track(event, props || {}); }
        } catch (err) { /* analytics must never break the shop */ }
    }

    function addToBag(form) {
        var url = form.action || root.dataset.addUrl;
        var variant = form.querySelector('[name="variant"]');
        var errorBox = $("[data-sp-error]", form);
        if (variant && !variant.value) {
            if (errorBox) { errorBox.textContent = t("choose"); errorBox.hidden = false; }
            toast(t("choose"), "error");
            return;
        }
        if (errorBox) { errorBox.hidden = true; }

        var submit = $('button[type="submit"]', form);
        var label = submit ? submit.textContent : "";
        form.classList.add("is-busy");
        if (submit) { submit.disabled = true; }

        var body = new FormData(form);
        fetch(url, {
            method: "POST", body: body, credentials: "same-origin",
            headers: { "X-Requested-With": "XMLHttpRequest", "X-CSRFToken": csrf(), Accept: "application/json" }
        })
            .then(function (r) { return r.json().then(function (p) { return { ok: r.ok, p: p }; }); })
            .then(function (res) {
                var p = res.p || {};
                if (!p.ok) { throw new Error(p.message || t("failed")); }
                updateCart(p.cart);
                toast(p.message);
                if (submit) {
                    submit.textContent = t("added");
                    setTimeout(function () { submit.textContent = label; }, 1400);
                }
                var line = (p.cart.lines || []).filter(function (l) { return l.kind === "supplement"; }).pop();
                if (line) {
                    track("AddToCart", {
                        currency: p.cart.currency, value: parseFloat(line.unit_price) * (parseInt(body.get("quantity"), 10) || 1),
                        content_type: "product",
                        contents: [{ content_id: line.slug, content_type: "product", content_name: line.name,
                                     quantity: parseInt(body.get("quantity"), 10) || 1, price: parseFloat(line.unit_price) }]
                    }, p.event_id);
                }
            })
            .catch(function (err) {
                toast(err.message, "error");
                if (errorBox) { errorBox.textContent = err.message; errorBox.hidden = false; }
                if (submit) { submit.textContent = label; }
            })
            .finally(function () {
                form.classList.remove("is-busy");
                if (submit) { submit.disabled = false; }
                /* a sold-out result re-enables via the picker, not blindly */
                var pk = form.closest("[data-sp-picker-ready]") || (form.matches("[data-sp-picker]") ? form : null);
                if (pk && pk._spUpdate) { pk._spUpdate(); }
            });
    }

    document.addEventListener("submit", function (e) {
        var form = e.target;
        if (form.matches && (form.matches("[data-sp-buy]") || form.matches("[data-sp-picker]"))) {
            e.preventDefault();
            addToBag(form);
        }
    });

    /* ---------------------------- flavour / size picker ----------------------- */

    function initPicker(form) {
        if (form._spReady) { return; }
        form._spReady = true;

        var variants = [];
        try { variants = JSON.parse(form.dataset.variants || "[]"); } catch (e) { variants = []; }

        var flavorBtns = $$("[data-flavor]", form);
        var sizeBtns = $$("[data-size]", form);
        var hasFlavor = flavorBtns.length > 0;
        var hasSize = sizeBtns.length > 0;
        var field = $("[data-sp-variant-field]", form);
        var priceEl = $("[data-sp-price]", form);
        var cmpEl = $("[data-sp-compare]", form);
        var discEl = $("[data-sp-discount]", form);
        var perEl = $("[data-sp-per]", form);
        var stockEl = $("[data-sp-stock]", form);
        var submit = $("[data-sp-submit]", form);
        var qty = $('input[name="quantity"]', form);
        var flavorLabel = $("[data-sp-flavor-label]", form);
        var sizeLabel = $("[data-sp-size-label]", form);

        var state = { flavor: "", size: "" };

        function find(f, s) {
            return variants.filter(function (v) {
                return (!hasFlavor || v.flavor === f) && (!hasSize || v.size === s);
            })[0];
        }
        function availableFor(dim, value) {
            /* is there a sellable variant with this chip, given the OTHER choice? */
            return variants.some(function (v) {
                if (!v.available) { return false; }
                if (dim === "flavor") { return v.flavor === value && (!hasSize || v.size === state.size); }
                return v.size === value && (!hasFlavor || v.flavor === state.flavor);
            });
        }
        function firstAvailable(match) {
            return variants.filter(function (v) { return v.available && match(v); })[0];
        }

        function paint(v) {
            flavorBtns.forEach(function (b) {
                b.classList.toggle("is-on", b.dataset.flavor === state.flavor);
                b.classList.toggle("is-off", !availableFor("flavor", b.dataset.flavor));
            });
            sizeBtns.forEach(function (b) {
                b.classList.toggle("is-on", b.dataset.size === state.size);
                b.classList.toggle("is-off", !availableFor("size", b.dataset.size));
            });
            if (flavorLabel) { flavorLabel.textContent = state.flavor; }
            if (sizeLabel) { sizeLabel.textContent = state.size; }

            if (!v) {
                field.value = "";
                if (stockEl) { stockEl.textContent = t("unavailable"); stockEl.className = "sp-stock is-out"; }
                if (submit) { submit.disabled = true; }
                return;
            }
            field.value = v.available ? v.id : "";
            if (priceEl) { priceEl.textContent = v.price; }
            if (cmpEl) { cmpEl.hidden = !v.compare; cmpEl.textContent = v.compare; }
            if (discEl) { discEl.hidden = !v.discount; discEl.textContent = "-" + v.discount + "%"; }
            if (perEl) {
                perEl.hidden = !v.per_serving;
                perEl.textContent = v.per_serving ? v.per_serving + " " + t("per") + (v.servings ? " · " + v.servings + " " + (currentLang() === "ar" ? "حصة" : "servings") : "") : "";
            }
            if (stockEl) {
                if (!v.available) { stockEl.textContent = t("out"); stockEl.className = "sp-stock is-out"; }
                else if (v.stock <= 5) { stockEl.textContent = t("low", { n: v.stock }); stockEl.className = "sp-stock is-low"; }
                else { stockEl.textContent = t("instock"); stockEl.className = "sp-stock is-ok"; }
            }
            if (submit) { submit.disabled = !v.available; }
            if (qty) {
                var max = Math.max(1, Math.min(v.stock, 10));
                qty.max = max;
                var wrap = qty.closest("[data-sp-stepper]");
                if (wrap) { wrap.dataset.max = max; }
                if ((parseInt(qty.value, 10) || 1) > max) { qty.value = max; }
            }
            var sticky = $("[data-sp-sticky-price]");
            if (sticky && form.closest("[data-sp-product]")) { sticky.textContent = v.price; }
        }

        function update() { paint(find(state.flavor, state.size)); }
        form._spUpdate = update;

        /* start on the cheapest sellable variant (first in the payload that is available) */
        var start = firstAvailable(function () { return true; }) || variants[0];
        if (start) { state.flavor = start.flavor; state.size = start.size; }
        update();

        flavorBtns.forEach(function (b) {
            b.addEventListener("click", function () {
                var f = b.dataset.flavor;
                state.flavor = f;
                if (hasSize && !find(f, state.size)) {
                    var alt = firstAvailable(function (v) { return v.flavor === f; }) || variants.filter(function (v) { return v.flavor === f; })[0];
                    if (alt) { state.size = alt.size; }
                } else if (hasSize && !(find(f, state.size) || {}).available) {
                    var alt2 = firstAvailable(function (v) { return v.flavor === f; });
                    if (alt2) { state.size = alt2.size; }
                }
                update();
            });
        });
        sizeBtns.forEach(function (b) {
            b.addEventListener("click", function () {
                var s = b.dataset.size;
                state.size = s;
                if (hasFlavor && !(find(state.flavor, s) || {}).available) {
                    var alt = firstAvailable(function (v) { return v.size === s; });
                    if (alt) { state.flavor = alt.flavor; }
                }
                update();
            });
        });
    }
    $$("[data-sp-picker]").forEach(initPicker);

    /* Sticky mobile bar on the product page submits the real form. */
    (function sticky() {
        var bar = $("[data-sp-sticky]");
        var product = $("[data-sp-product]");
        if (!bar || !product) { return; }
        bar.hidden = false;
        var form = $("[data-sp-picker]", product);
        var priceEl = $("[data-sp-price]", form);
        var out = $("[data-sp-sticky-price]", bar);
        if (priceEl && out) { out.textContent = priceEl.textContent; }
        $("[data-sp-sticky-add]", bar).addEventListener("click", function () {
            if (form.requestSubmit) { form.requestSubmit(); } else { addToBag(form); }
        });
    })();

    /* -------------------------------- quick view ----------------------------- */

    var modal = $("[data-sp-modal]");
    var modalBody = $("[data-sp-modal-body]");
    function closeModal() {
        if (!modal) { return; }
        modal.hidden = true; modalBody.innerHTML = ""; document.body.style.overflow = "";
    }
    if (modal) {
        modal.addEventListener("click", function (e) { if (e.target === modal) { closeModal(); } });
        $("[data-sp-modal-close]", modal).addEventListener("click", closeModal);
        document.addEventListener("keydown", function (e) {
            if (e.key === "Escape") { closeModal(); closeDrawer(); closeFilters(); }
        });
    }
    document.addEventListener("click", function (e) {
        var trigger = e.target.closest("[data-sp-quick]");
        if (!trigger || !modal) { return; }
        e.preventDefault();
        var slug = trigger.dataset.spQuick;
        fetch("/supplements/quick/" + encodeURIComponent(slug) + "/", { headers: { Accept: "application/json" }, credentials: "same-origin" })
            .then(function (r) { if (!r.ok) { throw new Error("bad"); } return r.json(); })
            .then(function (data) {
                modalBody.innerHTML = data.html;
                modal.hidden = false;
                document.body.style.overflow = "hidden";
                translate(modalBody);
                $$("[data-sp-picker]", modalBody).forEach(initPicker);
                syncWishButtons();
            })
            .catch(function () { window.location.href = trigger.getAttribute("href") || "/supplements/p/" + slug + "/"; });
    });

    /* --------------------------------- wishlist ------------------------------- */

    var WISH_KEY = "hf_supp_wishlist";
    function wishlist() { return store(WISH_KEY, []); }
    function syncWishButtons() {
        var list = wishlist();
        $$("[data-sp-wish-count]").forEach(function (b) { b.textContent = list.length; b.classList.toggle("is-zero", !list.length); });
        $$("[data-sp-wish]").forEach(function (b) {
            var on = list.indexOf(b.dataset.spWish) > -1;
            b.classList.toggle("is-on", on);
            var icon = $("i", b);
            if (icon) { icon.className = on ? "ri-heart-fill" : "ri-heart-line"; }
            if (b.classList.contains("sp-wishline")) {
                var s = $("span", b);
                if (s) {
                    var dict = (typeof lang !== "undefined" && lang[currentLang()]) || {};
                    s.textContent = on ? (dict.spwishrem || "Saved to wishlist") : (dict.spwishadd || "Add to wishlist");
                }
            }
        });
    }
    document.addEventListener("click", function (e) {
        var btn = e.target.closest("[data-sp-wish]");
        if (!btn) { return; }
        e.preventDefault();
        var slug = btn.dataset.spWish;
        var list = wishlist();
        var i = list.indexOf(slug);
        if (i > -1) { list.splice(i, 1); } else { list.unshift(slug); }
        save(WISH_KEY, list.slice(0, 60));
        syncWishButtons();
        var grid = $("[data-sp-wishlist-grid]");
        if (grid && i > -1) { renderWishlist(); }
    });
    syncWishButtons();

    function fetchCards(slugs) {
        if (!slugs.length) { return Promise.resolve({ html: "", count: 0 }); }
        return fetch(root.dataset.cardsUrl + "?slugs=" + encodeURIComponent(slugs.join(",")), { headers: { Accept: "application/json" }, credentials: "same-origin" })
            .then(function (r) { return r.json(); });
    }
    function renderWishlist() {
        var grid = $("[data-sp-wishlist-grid]");
        var empty = $("[data-sp-wishlist-empty]");
        if (!grid) { return; }
        fetchCards(wishlist()).then(function (d) {
            grid.innerHTML = d.html; translate(grid); syncWishButtons();
            if (empty) { empty.hidden = d.count > 0; }
        });
    }
    renderWishlist();

    /* ------------------------------ recently viewed --------------------------- */

    var RECENT_KEY = "hf_supp_recent";
    (function recent() {
        var product = $("[data-sp-product]");
        var list = store(RECENT_KEY, []);
        if (product) {
            var slug = product.dataset.slug;
            list = [slug].concat(list.filter(function (s) { return s !== slug; })).slice(0, 12);
            save(RECENT_KEY, list);
        }
        var section = $("[data-sp-recent]");
        if (!section) { return; }
        var show = list.filter(function (s) { return !product || s !== product.dataset.slug; }).slice(0, 4);
        if (!show.length) { return; }
        fetchCards(show).then(function (d) {
            if (!d.count) { return; }
            $("[data-sp-recent-grid]", section).innerHTML = d.html;
            section.hidden = false;
            translate(section); syncWishButtons();
        });
    })();

    /* --------------------------------- layout toggle -------------------------- */

    (function views() {
        var grid = $("[data-sp-grid]");
        var buttons = $$("[data-sp-view]");
        if (!grid || !buttons.length) { return; }
        function apply(mode) {
            grid.classList.toggle("is-list", mode === "list");
            if (mode === "4") { grid.setAttribute("data-cols", "4"); } else { grid.removeAttribute("data-cols"); }
            buttons.forEach(function (b) { b.classList.toggle("is-on", b.dataset.spView === mode); });
            save("hf_supp_view", mode);
        }
        buttons.forEach(function (b) { b.addEventListener("click", function () { apply(b.dataset.spView); }); });
        apply(store("hf_supp_view", "3"));
    })();

    /* --------------------------------- price range ---------------------------- */

    (function range() {
        var box = $("[data-sp-range]");
        if (!box) { return; }
        var lo = $("[data-sp-range-min]", box), hi = $("[data-sp-range-max]", box);
        var loOut = $("[data-sp-range-lo]", box), hiOut = $("[data-sp-range-hi]", box);
        var loField = $("[data-sp-range-min-field]", box), hiField = $("[data-sp-range-max-field]", box);
        var fill = $("[data-sp-range-fill]", box);
        var floor = parseFloat(box.dataset.floor), ceil = parseFloat(box.dataset.ceiling);
        var touched = !!(loField.value || hiField.value);

        function sync(from) {
            var a = parseFloat(lo.value), b = parseFloat(hi.value);
            if (a > b) { if (from === "lo") { lo.value = b; a = b; } else { hi.value = a; b = a; } }
            loOut.textContent = Math.round(a); hiOut.textContent = Math.round(b);
            var span = (ceil - floor) || 1;
            fill.style.insetInlineStart = ((a - floor) / span * 100) + "%";
            fill.style.insetInlineEnd = (100 - (b - floor) / span * 100) + "%";
            /* only send a bound once the visitor moved it away from the extreme */
            loField.value = (touched && a > floor) ? Math.round(a) : "";
            hiField.value = (touched && b < ceil) ? Math.round(b) : "";
        }
        lo.addEventListener("input", function () { touched = true; sync("lo"); });
        hi.addEventListener("input", function () { touched = true; sync("hi"); });
        sync();
    })();

    /* --------------------------------- gallery -------------------------------- */

    (function gallery() {
        var g = $("[data-sp-gallery]");
        if (!g) { return; }
        var main = $("[data-sp-gallery-main]", g);
        $$("[data-sp-thumb]", g).forEach(function (b) {
            b.addEventListener("click", function () {
                main.src = b.dataset.spThumb;
                $$("[data-sp-thumb]", g).forEach(function (x) { x.classList.toggle("is-on", x === b); });
            });
        });
    })();
})();
