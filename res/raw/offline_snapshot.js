(function () {
    'use strict';

    var bridge = window.LimitlessOffline;
    if (!bridge) {
        return;
    }
    if (window.__limitlessOfflineRunning) {
        try {
            bridge.fail(7, 0);
        } catch (e) {
        }
        return;
    }
    window.__limitlessOfflineRunning = true;

    var CODE_CANCELLED = 1;
    var CODE_INCOMPLETE = 2;
    var CODE_ERROR = 3;
    var CODE_TOO_LARGE = 4;
    var CODE_RENDER = 6;
    var TRANSPARENT_GIF = 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw==';

    var startX = window.scrollX || window.pageXOffset || 0;
    var startY = window.scrollY || window.pageYOffset || 0;
    var fatalMissing = 0;
    var dataUrlCache = new Map();
    var textCache = new Map();

    function failObj(code, detail) {
        return {__limitlessFailure: true, code: code, detail: detail || 0};
    }

    function incompleteError() {
        fatalMissing++;
        return failObj(CODE_INCOMPLETE, fatalMissing);
    }

    function sleep(ms) {
        return new Promise(function (resolve) {
            setTimeout(resolve, ms);
        });
    }

    function withTimeout(value, ms) {
        return new Promise(function (resolve) {
            var done = false;
            var timer = setTimeout(function () {
                if (!done) {
                    done = true;
                    resolve('__timeout__');
                }
            }, ms);
            Promise.resolve(value).then(function (result) {
                if (!done) {
                    done = true;
                    clearTimeout(timer);
                    resolve(result);
                }
            }, function () {
                if (!done) {
                    done = true;
                    clearTimeout(timer);
                    resolve('__error__');
                }
            });
        });
    }

    function isCancelled() {
        try {
            return !!bridge.isCancelled();
        } catch (e) {
            return true;
        }
    }

    function checkAbort() {
        if (isCancelled()) {
            throw failObj(CODE_CANCELLED, 0);
        }
        var tooLarge = false;
        try {
            tooLarge = !!bridge.isTooLarge();
        } catch (e) {
            tooLarge = false;
        }
        if (tooLarge) {
            throw failObj(CODE_TOO_LARGE, 0);
        }
    }

    function isHttpUrl(url) {
        return typeof url === 'string' && /^https?:\/\//i.test(url);
    }

    function isDataUrl(url) {
        return typeof url === 'string' && /^data:/i.test(url);
    }

    function isBridgeError(value) {
        return value === null || value === undefined
            || (typeof value === 'string' && value.length > 0 && value.charCodeAt(0) === 1);
    }

    function isBlobUrl(url) {
        return typeof url === 'string' && /^blob:/i.test(url);
    }

    function resolveUrl(raw, base) {
        if (raw === null || raw === undefined) {
            return '';
        }
        var value = String(raw).trim();
        if (!value) {
            return '';
        }
        try {
            return new URL(value, base || document.baseURI || location.href).href;
        } catch (e) {
            return value;
        }
    }

    function scrollToPosition(x, y) {
        try {
            window.scrollTo(x, y);
        } catch (e) {
        }
        var actualX = window.scrollX || window.pageXOffset || 0;
        var actualY = window.scrollY || window.pageYOffset || 0;
        if (Math.abs(actualX - x) > 2 || Math.abs(actualY - y) > 2) {
            var root = document.scrollingElement || document.documentElement || document.body;
            if (root) {
                try {
                    root.scrollLeft = x;
                    root.scrollTop = y;
                } catch (e) {
                }
            }
            if (document.documentElement) {
                try {
                    document.documentElement.scrollLeft = x;
                    document.documentElement.scrollTop = y;
                } catch (e) {
                }
            }
            if (document.body) {
                try {
                    document.body.scrollLeft = x;
                    document.body.scrollTop = y;
                } catch (e) {
                }
            }
        }
    }

    function cssUrlRegex() {
        return /url\(\s*(?:"([^"]*)"|'([^']*)'|([^)'"\s]+))\s*\)/gi;
    }

    function cssImportRegex() {
        return /@import\s+(?:url\(\s*(?:"([^"]*)"|'([^']*)'|([^)]*?))\s*\)|"([^"]*)"|'([^']*)')\s*([^;]*);/gi;
    }

    function firstUrlGroup(match, count) {
        for (var i = 1; i <= count; i++) {
            if (match[i] !== undefined && match[i] !== null) {
                return match[i];
            }
        }
        return '';
    }

    function blobToDataUrl(blobUrl) {
        return new Promise(function (resolve) {
            try {
                fetch(blobUrl).then(function (response) {
                    if (!response.ok) {
                        throw new Error('blob');
                    }
                    return response.blob();
                }).then(function (blob) {
                    var reader = new FileReader();
                    reader.onload = function () {
                        resolve(typeof reader.result === 'string' ? reader.result : '');
                    };
                    reader.onerror = function () {
                        resolve('');
                    };
                    reader.readAsDataURL(blob);
                }).catch(function () {
                    resolve('');
                });
            } catch (e) {
                resolve('');
            }
        });
    }

    function prefetchBatch(urls, referer) {
        if (!urls || !urls.length) {
            return;
        }
        var items = [];
        var seen = new Set();
        for (var i = 0; i < urls.length; i++) {
            var url = urls[i];
            if (!isHttpUrl(url) || dataUrlCache.has(url) || textCache.has(url) || seen.has(url)) {
                continue;
            }
            seen.add(url);
            items.push({u: url, r: isHttpUrl(referer) ? referer : ''});
        }
        if (!items.length) {
            return;
        }
        try {
            bridge.prefetch(JSON.stringify(items));
        } catch (e) {
        }
    }

    async function getDataUrlAbs(absUrl, referer) {
        if (!absUrl || absUrl.charAt(0) === '#') {
            return absUrl || '';
        }
        if (isDataUrl(absUrl)) {
            return absUrl;
        }
        if (isBlobUrl(absUrl)) {
            var blobData = await blobToDataUrl(absUrl);
            return blobData || '';
        }
        if (!isHttpUrl(absUrl)) {
            return absUrl;
        }
        if (dataUrlCache.has(absUrl)) {
            return dataUrlCache.get(absUrl);
        }
        checkAbort();
        var result = bridge.fetchDataUrl(absUrl, isHttpUrl(referer) ? referer : '');
        checkAbort();
        if (isBridgeError(result)) {
            throw incompleteError();
        }
        if (result === '') {
            dataUrlCache.set(absUrl, '');
            return '';
        }
        dataUrlCache.set(absUrl, result);
        return result;
    }

    async function getCssText(absUrl, referer) {
        if (textCache.has(absUrl)) {
            return textCache.get(absUrl);
        }
        checkAbort();
        var result = bridge.fetchText(absUrl, isHttpUrl(referer) ? referer : '');
        checkAbort();
        if (isBridgeError(result)) {
            throw incompleteError();
        }
        if (result === '') {
            textCache.set(absUrl, '');
            return '';
        }
        textCache.set(absUrl, result);
        return result;
    }

    async function rewriteCssUrls(css, baseUrl, refererBase) {
        if (!css || !/url\(/i.test(css)) {
            return css;
        }
        var regex = cssUrlRegex();
        var matches = [];
        var match;
        while ((match = regex.exec(css))) {
            var raw = firstUrlGroup(match, 3);
            matches.push({
                start: match.index,
                end: regex.lastIndex,
                raw: raw,
                text: match[0]
            });
        }
        if (!matches.length) {
            return css;
        }
        var toPrefetch = [];
        for (var i = 0; i < matches.length; i++) {
            var rawValue = matches[i].raw.trim();
            if (!rawValue || rawValue.charAt(0) === '#' || isDataUrl(rawValue)
                    || isBlobUrl(rawValue) || /^(about|javascript|mailto|tel):/i.test(rawValue)) {
                continue;
            }
            var abs = resolveUrl(rawValue, baseUrl);
            if (isHttpUrl(abs)) {
                toPrefetch.push(abs);
            }
        }
        prefetchBatch(toPrefetch, refererBase);

        var out = '';
        var last = 0;
        for (var j = 0; j < matches.length; j++) {
            checkAbort();
            var item = matches[j];
            out += css.slice(last, item.start);
            var value = item.raw.trim();
            if (!value || value.charAt(0) === '#' || isDataUrl(value)
                    || /^(about|javascript|mailto|tel):/i.test(value)) {
                out += item.text;
            } else if (isBlobUrl(value)) {
                var blobData = await blobToDataUrl(value);
                out += 'url("' + (blobData || 'about:blank') + '")';
            } else {
                var resolved = resolveUrl(value, baseUrl);
                if (isHttpUrl(resolved)) {
                    var data = await getDataUrlAbs(resolved, refererBase);
                    out += 'url("' + (data || 'about:blank') + '")';
                } else if (isDataUrl(resolved)) {
                    out += item.text;
                } else {
                    out += item.text;
                }
            }
            last = item.end;
        }
        out += css.slice(last);
        return out;
    }

    async function inlineCss(css, baseUrl, depth, refererBase) {
        if (!css) {
            return '';
        }
        if (depth > 5) {
            return '';
        }
        css = css.replace(/^\s*@charset\s+[^;]+;/i, '');
        css = css.replace(/\/\*[\s\S]*?\*\//g, '');

        var importRegex = cssImportRegex();
        var imports = [];
        var importMatch;
        while ((importMatch = importRegex.exec(css))) {
            imports.push({
                start: importMatch.index,
                end: importRegex.lastIndex,
                raw: firstUrlGroup(importMatch, 5),
                media: (importMatch[6] || '').trim()
            });
        }
        if (imports.length) {
            var importUrls = [];
            for (var i = 0; i < imports.length; i++) {
                var absImport = resolveUrl(imports[i].raw.trim(), baseUrl);
                if (isHttpUrl(absImport)) {
                    importUrls.push(absImport);
                }
            }
            prefetchBatch(importUrls, refererBase);
            var importedOut = '';
            var importLast = 0;
            for (var j = 0; j < imports.length; j++) {
                checkAbort();
                var entry = imports[j];
                importedOut += css.slice(importLast, entry.start);
                var importAbs = resolveUrl(entry.raw.trim(), baseUrl);
                if (isHttpUrl(importAbs)) {
                    var importedText = await getCssText(importAbs, refererBase);
                    if (importedText) {
                        var inner = await inlineCss(importedText, importAbs, depth + 1, importAbs);
                        var media = entry.media;
                        if (media && !/^(all)?$/i.test(media)
                                && !/^(layer|supports)\b/i.test(media)) {
                            importedOut += '@media ' + media + ' {\n' + inner + '\n}';
                        } else {
                            importedOut += inner;
                        }
                    }
                }
                importLast = entry.end;
            }
            importedOut += css.slice(importLast);
            css = importedOut;
        }
        return await rewriteCssUrls(css, baseUrl, refererBase);
    }

    function collectCssRefs(css) {
        var refs = [];
        if (!css) {
            return refs;
        }
        var urlRegex = cssUrlRegex();
        var match;
        while ((match = urlRegex.exec(css))) {
            refs.push(firstUrlGroup(match, 3));
        }
        var importRegex = cssImportRegex();
        while ((match = importRegex.exec(css))) {
            refs.push(firstUrlGroup(match, 5));
        }
        return refs;
    }

    function pendingMermaidNodes() {
        var all = Array.prototype.slice.call(document.querySelectorAll('.mermaid'));
        var pending = [];
        for (var i = 0; i < all.length; i++) {
            var node = all[i];
            if (node.querySelector('svg')) {
                continue;
            }
            if (node.getAttribute('data-processed') === 'true') {
                continue;
            }
            pending.push(node);
        }
        return pending;
    }

    async function waitForMermaid() {
        var pending = pendingMermaidNodes();
        if (!pending.length) {
            return 0;
        }
        if (window.mermaid) {
            try {
                if (typeof window.mermaid.run === 'function') {
                    await withTimeout(window.mermaid.run({nodes: pending}), 10000);
                } else if (typeof window.mermaid.init === 'function') {
                    try {
                        window.mermaid.init(undefined, pending);
                    } catch (e) {
                    }
                }
            } catch (e) {
            }
        }
        var deadline = Date.now() + 10000;
        while (Date.now() < deadline) {
            checkAbort();
            pending = pendingMermaidNodes();
            if (!pending.length) {
                return 0;
            }
            await sleep(120);
        }
        return pending.length;
    }

    async function preloadPage() {
        var doc = document;
        var images = Array.prototype.slice.call(doc.images || []);
        for (var i = 0; i < images.length; i++) {
            try {
                if (images[i].loading === 'lazy') {
                    images[i].loading = 'eager';
                }
            } catch (e) {
            }
        }

        var viewport = Math.max(
            window.innerHeight || 0,
            doc.documentElement ? doc.documentElement.clientHeight : 0,
            480);
        var step = Math.max(220, Math.floor(viewport * 0.8));
        var deadline = Date.now() + 45000;
        var guard = 0;
        var htmlEl = doc.documentElement;
        var bodyEl = doc.body;
        var htmlHadStyle = htmlEl ? htmlEl.hasAttribute('style') : false;
        var bodyHadStyle = bodyEl ? bodyEl.hasAttribute('style') : false;
        var previousHtmlScrollBehavior = htmlEl ? htmlEl.style.scrollBehavior : '';
        var previousBodyScrollBehavior = bodyEl ? bodyEl.style.scrollBehavior : '';
        if (htmlEl) {
            htmlEl.style.scrollBehavior = 'auto';
        }
        if (bodyEl) {
            bodyEl.style.scrollBehavior = 'auto';
        }
        scrollToPosition(0, 0);
        await sleep(60);

        var y = 0;
        try {
            while (guard < 600 && Date.now() < deadline) {
                guard++;
                checkAbort();
                var height = Math.max(
                    doc.documentElement ? doc.documentElement.scrollHeight : 0,
                    doc.body ? doc.body.scrollHeight : 0);
                if (y > height) {
                    y = height;
                }
                scrollToPosition(0, y);
                await sleep(80);
                height = Math.max(
                    doc.documentElement ? doc.documentElement.scrollHeight : 0,
                    doc.body ? doc.body.scrollHeight : 0);
                if (y + viewport >= height - 2) {
                    var previousHeight = height;
                    var stable = 0;
                    for (var settle = 0; settle < 14; settle++) {
                        checkAbort();
                        await sleep(150);
                        height = Math.max(
                            doc.documentElement ? doc.documentElement.scrollHeight : 0,
                            doc.body ? doc.body.scrollHeight : 0);
                        if (Math.abs(height - previousHeight) <= 1) {
                            stable++;
                        } else {
                            stable = 0;
                        }
                        previousHeight = height;
                        if (stable >= 3) {
                            break;
                        }
                        scrollToPosition(0, height);
                    }
                    break;
                }
                y = Math.min(y + step, height);
            }
        } finally {
            if (htmlEl) {
                htmlEl.style.scrollBehavior = previousHtmlScrollBehavior;
                if (!htmlHadStyle && htmlEl.getAttribute('style') === '') {
                    htmlEl.removeAttribute('style');
                }
            }
            if (bodyEl) {
                bodyEl.style.scrollBehavior = previousBodyScrollBehavior;
                if (!bodyHadStyle && bodyEl.getAttribute('style') === '') {
                    bodyEl.removeAttribute('style');
                }
            }
        }

        var imgDeadline = Date.now() + 15000;
        while (Date.now() < imgDeadline) {
            checkAbort();
            var pendingImage = false;
            var list = Array.prototype.slice.call(doc.images || []);
            for (var j = 0; j < list.length; j++) {
                if (list[j].src && !list[j].complete) {
                    pendingImage = true;
                    break;
                }
            }
            if (!pendingImage) {
                break;
            }
            await sleep(120);
        }

        checkAbort();
        if (doc.fonts && doc.fonts.ready) {
            await withTimeout(doc.fonts.ready, 8000);
        }
        checkAbort();

        var hasMathJaxScript = !!doc.querySelector('script[id="MathJax-script"], script[src*="mathjax" i]');
        var mathJaxDeadline = Date.now() + 12000;
        while (hasMathJaxScript && !window.MathJax && Date.now() < mathJaxDeadline) {
            checkAbort();
            await sleep(100);
        }
        if (hasMathJaxScript && !window.MathJax) {
            throw failObj(CODE_RENDER, 0);
        }
        if (window.MathJax && window.MathJax.startup && window.MathJax.startup.promise) {
            var mathResult = await withTimeout(window.MathJax.startup.promise, 15000);
            if (mathResult === '__timeout__' || mathResult === '__error__') {
                throw failObj(CODE_RENDER, 0);
            }
            checkAbort();
        }

        var mermaidPending = await waitForMermaid();
        if (mermaidPending > 0) {
            throw failObj(CODE_RENDER, mermaidPending);
        }
        checkAbort();
        await sleep(200);
        checkAbort();
    }

    function readStyleText(styleEl) {
        try {
            var sheet = styleEl.sheet;
            if (sheet && sheet.cssRules && sheet.cssRules.length > 0) {
                var rules = [];
                for (var i = 0; i < sheet.cssRules.length; i++) {
                    rules.push(sheet.cssRules[i].cssText);
                }
                return rules.join('\n');
            }
        } catch (e) {
        }
        return styleEl.textContent || '';
    }

    function chooseImageUrl(img, base) {
        var current = img.currentSrc || '';
        if (!current || isDataUrl(current)) {
            var lazyAttrs = ['data-src', 'data-original', 'data-lazy-src', 'data-url',
                'data-actualsrc', 'data-lazy'];
            for (var i = 0; i < lazyAttrs.length; i++) {
                var value = img.getAttribute(lazyAttrs[i]);
                if (value && !isDataUrl(value)) {
                    var abs = resolveUrl(value, base);
                    if (abs) {
                        current = abs;
                        break;
                    }
                }
            }
        }
        if (!current) {
            var src = img.getAttribute('src');
            if (src) {
                current = resolveUrl(src, base);
            }
        } else if (!isDataUrl(current) && !isBlobUrl(current)) {
            current = resolveUrl(current, base);
        }
        return current || '';
    }

    function isWebGLCanvas(canvas) {
        try {
            return !!(canvas.getContext('webgl2') || canvas.getContext('webgl')
                || canvas.getContext('experimental-webgl'));
        } catch (e) {
            return false;
        }
    }

    function removeNode(node) {
        if (node && node.parentNode) {
            node.parentNode.removeChild(node);
        }
    }

    function freezeDocument() {
        var live = document;
        var base = live.baseURI || location.href;
        var clone = live.documentElement.cloneNode(true);

        var liveImgs = Array.prototype.slice.call(live.querySelectorAll('img'));
        var cloneImgs = Array.prototype.slice.call(clone.querySelectorAll('img'));
        var liveStyles = Array.prototype.slice.call(live.querySelectorAll('style'));
        var cloneStyles = Array.prototype.slice.call(clone.querySelectorAll('style'));
        var liveCanvases = Array.prototype.slice.call(live.querySelectorAll('canvas'));
        var cloneCanvases = Array.prototype.slice.call(clone.querySelectorAll('canvas'));

        var imgUrls = [];
        var imgDisplayed = [];
        for (var i = 0; i < liveImgs.length; i++) {
            imgUrls.push(chooseImageUrl(liveImgs[i], base));
            imgDisplayed.push(liveImgs[i].naturalWidth > 0);
        }
        var styleTexts = [];
        for (var s = 0; s < liveStyles.length; s++) {
            styleTexts.push(readStyleText(liveStyles[s]));
        }
        var canvasUrls = [];
        for (var c = 0; c < liveCanvases.length; c++) {
            var canvasUrl = '';
            if (!isWebGLCanvas(liveCanvases[c])) {
                try {
                    canvasUrl = liveCanvases[c].toDataURL('image/png');
                    if (!canvasUrl || canvasUrl.length < 32) {
                        canvasUrl = '';
                    }
                } catch (e) {
                    canvasUrl = '';
                }
            }
            canvasUrls.push(canvasUrl);
        }

        // 画布快照（WebGL 背景无法可靠读取当前帧，直接移除并露出页面背景色）。
        for (var ci = cloneCanvases.length - 1; ci >= 0; ci--) {
            var canvasClone = cloneCanvases[ci];
            if (!canvasClone) {
                continue;
            }
            if (canvasUrls[ci]) {
                var canvasImg = live.createElement('img');
                for (var ai = 0; ai < canvasClone.attributes.length; ai++) {
                    var canvasAttr = canvasClone.attributes[ai];
                    try {
                        canvasImg.setAttribute(canvasAttr.name, canvasAttr.value);
                    } catch (e) {
                    }
                }
                canvasImg.setAttribute('src', canvasUrls[ci]);
                if (canvasClone.parentNode) {
                    canvasClone.parentNode.replaceChild(canvasImg, canvasClone);
                }
            } else {
                removeNode(canvasClone);
            }
        }

        var scripts = Array.prototype.slice.call(clone.querySelectorAll('script'));
        for (var si = 0; si < scripts.length; si++) {
            removeNode(scripts[si]);
        }

        var stylesheetLinks = [];
        var links = Array.prototype.slice.call(clone.querySelectorAll('link'));
        for (var li = 0; li < links.length; li++) {
            var link = links[li];
            var rel = (link.getAttribute('rel') || '').toLowerCase().split(/\s+/);
            if (rel.indexOf('stylesheet') >= 0 && !link.disabled) {
                var linkHref = resolveUrl(link.getAttribute('href'), base);
                if (linkHref && !isDataUrl(linkHref)) {
                    stylesheetLinks.push({
                        el: link,
                        url: linkHref,
                        media: link.getAttribute('media') || ''
                    });
                    continue;
                }
            }
            removeNode(link);
        }

        var bases = Array.prototype.slice.call(clone.querySelectorAll('base'));
        for (var bi = 0; bi < bases.length; bi++) {
            removeNode(bases[bi]);
        }

        var metas = Array.prototype.slice.call(clone.querySelectorAll('meta[http-equiv]'));
        for (var mi = 0; mi < metas.length; mi++) {
            var equiv = (metas[mi].getAttribute('http-equiv') || '').toLowerCase();
            if (equiv === 'refresh' || equiv === 'content-security-policy'
                    || equiv === 'content-security-policy-report-only') {
                removeNode(metas[mi]);
            }
        }

        var sources = Array.prototype.slice.call(clone.querySelectorAll('source, track'));
        for (var srci = 0; srci < sources.length; srci++) {
            removeNode(sources[srci]);
        }
        var embeds = Array.prototype.slice.call(clone.querySelectorAll('object, embed'));
        for (var ei = 0; ei < embeds.length; ei++) {
            removeNode(embeds[ei]);
        }

        var frames = Array.prototype.slice.call(clone.querySelectorAll('iframe'));
        for (var fi = 0; fi < frames.length; fi++) {
            frames[fi].removeAttribute('src');
            frames[fi].removeAttribute('srcdoc');
        }
        var media = Array.prototype.slice.call(clone.querySelectorAll('video, audio'));
        for (var vi = 0; vi < media.length; vi++) {
            media[vi].removeAttribute('src');
            media[vi].removeAttribute('autoplay');
        }
        var forms = Array.prototype.slice.call(clone.querySelectorAll('form'));
        for (var fmi = 0; fmi < forms.length; fmi++) {
            forms[fmi].removeAttribute('action');
            forms[fmi].removeAttribute('target');
        }

        var all = Array.prototype.slice.call(clone.querySelectorAll('*'));
        for (var elIndex = 0; elIndex < all.length; elIndex++) {
            var el = all[elIndex];
            var attrs = Array.prototype.slice.call(el.attributes);
            for (var atIndex = 0; atIndex < attrs.length; atIndex++) {
                var attr = attrs[atIndex];
                var attrName = attr.name.toLowerCase();
                if (attrName.indexOf('on') === 0 || attrName === 'integrity'
                        || attrName === 'crossorigin' || attrName === 'ping'
                        || attrName === 'nonce' || attrName === 'target'
                        || attrName === 'formaction') {
                    el.removeAttribute(attr.name);
                }
            }
        }

        var anchors = Array.prototype.slice.call(clone.querySelectorAll('a[href], area[href]'));
        for (var an = 0; an < anchors.length; an++) {
            var anchor = anchors[an];
            var rawHref = anchor.getAttribute('href');
            if (!rawHref || /^\s*#/.test(rawHref)) {
                continue;
            }
            if (/^\s*javascript:/i.test(rawHref)) {
                anchor.removeAttribute('href');
                continue;
            }
            anchor.setAttribute('href', resolveUrl(rawHref, base));
        }

        var imgClones = cloneImgs;
        for (var ii = 0; ii < imgClones.length; ii++) {
            imgClones[ii].removeAttribute('srcset');
            imgClones[ii].removeAttribute('sizes');
            imgClones[ii].removeAttribute('loading');
        }

        // 初始并发预取：图片、样式表、内联样式里的资源。
        var initialUrls = [];
        for (var iu = 0; iu < imgUrls.length; iu++) {
            if (isHttpUrl(imgUrls[iu])) {
                initialUrls.push(imgUrls[iu]);
            }
        }
        for (var su = 0; su < stylesheetLinks.length; su++) {
            if (isHttpUrl(stylesheetLinks[su].url)) {
                initialUrls.push(stylesheetLinks[su].url);
            }
        }
        for (var st = 0; st < styleTexts.length; st++) {
            var styleRefs = collectCssRefs(styleTexts[st]);
            for (var sr = 0; sr < styleRefs.length; sr++) {
                var styleAbs = resolveUrl(styleRefs[sr].trim(), base);
                if (isHttpUrl(styleAbs)) {
                    initialUrls.push(styleAbs);
                }
            }
        }
        var styleAttrEls = [];
        var allWithStyle = Array.prototype.slice.call(clone.querySelectorAll('[style]'));
        for (var sa = 0; sa < allWithStyle.length; sa++) {
            var styleValue = allWithStyle[sa].getAttribute('style') || '';
            if (!/url\(/i.test(styleValue)) {
                continue;
            }
            styleAttrEls.push(allWithStyle[sa]);
            var attrRefs = collectCssRefs(styleValue);
            for (var ar = 0; ar < attrRefs.length; ar++) {
                var attrAbs = resolveUrl(attrRefs[ar].trim(), base);
                if (isHttpUrl(attrAbs)) {
                    initialUrls.push(attrAbs);
                }
            }
        }
        var misc = [
            ['input[type="image"][src]', 'src'],
            ['video[poster]', 'poster'],
            ['image', 'href'],
            ['image', 'xlink:href']
        ];
        for (var mc = 0; mc < misc.length; mc++) {
            var miscEls = Array.prototype.slice.call(clone.querySelectorAll(misc[mc][0]));
            for (var me = 0; me < miscEls.length; me++) {
                var miscRaw = miscEls[me].getAttribute(misc[mc][1]);
                if (miscRaw && !isDataUrl(miscRaw) && !miscRaw.trim().startsWith('#')) {
                    var miscAbs = resolveUrl(miscRaw, base);
                    if (isHttpUrl(miscAbs)) {
                        initialUrls.push(miscAbs);
                    }
                }
            }
        }
        prefetchBatch(initialUrls, base);

        return {
            clone: clone,
            base: base,
            cloneImgs: imgClones,
            imgUrls: imgUrls,
            imgDisplayed: imgDisplayed,
            styleEls: cloneStyles,
            styleTexts: styleTexts,
            stylesheetLinks: stylesheetLinks,
            styleAttrEls: styleAttrEls
        };
    }

    async function processInlineStyles(frozen) {
        for (var i = 0; i < frozen.styleEls.length; i++) {
            checkAbort();
            var css = frozen.styleTexts[i];
            if (!css) {
                continue;
            }
            if (/url\(|@import/i.test(css)) {
                css = await inlineCss(css, frozen.base, 0, frozen.base);
            } else {
                css = css.replace(/^\s*@charset\s+[^;]+;/i, '');
            }
            frozen.styleEls[i].textContent = css;
        }
    }

    async function processStyleAttributes(frozen) {
        for (var i = 0; i < frozen.styleAttrEls.length; i++) {
            checkAbort();
            var el = frozen.styleAttrEls[i];
            var value = el.getAttribute('style') || '';
            if (!/url\(/i.test(value)) {
                continue;
            }
            var rewritten = await rewriteCssUrls(value, frozen.base, frozen.base);
            el.setAttribute('style', rewritten);
        }
    }

    async function processStylesheetLinks(frozen) {
        var doc = frozen.clone.ownerDocument || document;
        for (var i = 0; i < frozen.stylesheetLinks.length; i++) {
            checkAbort();
            var descriptor = frozen.stylesheetLinks[i];
            var linkEl = descriptor.el;
            if (!linkEl || !linkEl.parentNode) {
                continue;
            }
            var text = await getCssText(descriptor.url, frozen.base);
            if (!text) {
                removeNode(linkEl);
                continue;
            }
            var css = await inlineCss(text, descriptor.url, 0, descriptor.url);
            var styleEl = doc.createElement('style');
            var media = descriptor.media;
            if (media && !/^all$/i.test(media.trim())) {
                styleEl.setAttribute('media', media);
            }
            styleEl.textContent = css;
            linkEl.parentNode.replaceChild(styleEl, linkEl);
        }
    }

    async function processImages(frozen) {
        for (var i = 0; i < frozen.cloneImgs.length; i++) {
            checkAbort();
            var img = frozen.cloneImgs[i];
            if (!img) {
                continue;
            }
            img.removeAttribute('srcset');
            img.removeAttribute('sizes');
            img.removeAttribute('loading');
            var lazyAttrs = ['data-src', 'data-original', 'data-lazy-src', 'data-url',
                'data-actualsrc', 'data-lazy'];
            for (var la = 0; la < lazyAttrs.length; la++) {
                img.removeAttribute(lazyAttrs[la]);
            }
            var url = frozen.imgUrls[i];
            if (!url) {
                img.removeAttribute('src');
                continue;
            }
            if (isDataUrl(url)) {
                img.setAttribute('src', url);
                continue;
            }
            var data = '';
            if (isBlobUrl(url)) {
                data = await blobToDataUrl(url);
            } else if (isHttpUrl(url)) {
                data = await getDataUrlAbs(url, frozen.base);
            }
            if (!data) {
                if (isHttpUrl(url) && frozen.imgDisplayed[i]) {
                    throw incompleteError();
                }
                if (isBlobUrl(url) && frozen.imgDisplayed[i]) {
                    throw incompleteError();
                }
                img.setAttribute('src', TRANSPARENT_GIF);
            } else {
                img.setAttribute('src', data);
            }
        }
    }

    async function inlineElementAttr(el, attrName, base) {
        var raw = el.getAttribute(attrName);
        if (!raw) {
            return;
        }
        var trimmed = raw.trim();
        if (!trimmed || trimmed.charAt(0) === '#' || isDataUrl(trimmed)) {
            return;
        }
        var abs = isBlobUrl(trimmed) ? trimmed : resolveUrl(trimmed, base);
        var data = '';
        if (isBlobUrl(abs)) {
            data = await blobToDataUrl(abs);
        } else if (isHttpUrl(abs)) {
            data = await getDataUrlAbs(abs, base);
        }
        if (data) {
            if (attrName === 'xlink:href') {
                el.setAttributeNS('http://www.w3.org/1999/xlink', 'xlink:href', data);
            } else {
                el.setAttribute(attrName, data);
            }
        } else if (isHttpUrl(abs)) {
            el.removeAttribute(attrName);
        }
    }

    async function processOtherResources(frozen) {
        var doc = frozen.clone.ownerDocument || document;
        var clone = frozen.clone;
        var inputs = Array.prototype.slice.call(clone.querySelectorAll('input[type="image"][src]'));
        for (var i = 0; i < inputs.length; i++) {
            checkAbort();
            await inlineElementAttr(inputs[i], 'src', frozen.base);
        }
        var videos = Array.prototype.slice.call(clone.querySelectorAll('video[poster]'));
        for (var v = 0; v < videos.length; v++) {
            checkAbort();
            await inlineElementAttr(videos[v], 'poster', frozen.base);
        }
        var svgImages = Array.prototype.slice.call(clone.querySelectorAll('image'));
        for (var im = 0; im < svgImages.length; im++) {
            checkAbort();
            if (svgImages[im].getAttribute('href')) {
                await inlineElementAttr(svgImages[im], 'href', frozen.base);
            }
            if (svgImages[im].getAttribute('xlink:href')) {
                await inlineElementAttr(svgImages[im], 'xlink:href', frozen.base);
            }
        }
        var uses = Array.prototype.slice.call(clone.querySelectorAll('use'));
        for (var u = 0; u < uses.length; u++) {
            checkAbort();
            var useEl = uses[u];
            var useHref = useEl.getAttribute('href') || useEl.getAttribute('xlink:href');
            if (!useHref || useHref.trim().charAt(0) === '#' || isDataUrl(useHref)) {
                continue;
            }
            var useAbs = resolveUrl(useHref.split('#')[0], frozen.base);
            if (!isHttpUrl(useAbs)) {
                continue;
            }
            var useData = await getDataUrlAbs(useAbs, frozen.base);
            if (useData) {
                var hashIndex = useHref.indexOf('#');
                var suffix = hashIndex >= 0 ? useHref.substring(hashIndex) : '';
                useEl.setAttribute('href', useData + suffix);
            } else {
                useEl.removeAttribute('href');
                useEl.removeAttribute('xlink:href');
            }
        }
    }

    async function writeFinalHtml(frozen) {
        checkAbort();
        if (fatalMissing > 0) {
            throw failObj(CODE_INCOMPLETE, fatalMissing);
        }
        var html = '<!DOCTYPE html>\n' + frozen.clone.outerHTML;
        var chunkSize = 512 * 1024;
        var index = 0;
        while (index < html.length) {
            checkAbort();
            var end = Math.min(index + chunkSize, html.length);
            if (end < html.length) {
                var lastCode = html.charCodeAt(end - 1);
                if (lastCode >= 0xD800 && lastCode <= 0xDBFF) {
                    end++;
                }
            }
            var accepted = bridge.writeChunk(html.slice(index, end));
            if (!accepted) {
                checkAbort();
                throw failObj(CODE_ERROR, 0);
            }
            index = end;
            await sleep(0);
        }
        checkAbort();
        bridge.finishHtml();
    }

    function restoreScroll() {
        scrollToPosition(startX, startY);
    }

    (async function () {
        var completed = false;
        try {
            await preloadPage();
            restoreScroll();
            checkAbort();
            var frozen = freezeDocument();
            checkAbort();
            await processInlineStyles(frozen);
            await processStyleAttributes(frozen);
            await processStylesheetLinks(frozen);
            await processImages(frozen);
            await processOtherResources(frozen);
            await writeFinalHtml(frozen);
            completed = true;
        } catch (error) {
            var code = CODE_ERROR;
            var detail = 0;
            if (error && error.__limitlessFailure) {
                code = error.code;
                detail = error.detail || 0;
            } else if (isCancelled()) {
                code = CODE_CANCELLED;
            }
            try {
                bridge.fail(code, detail);
            } catch (e) {
            }
        } finally {
            restoreScroll();
            window.__limitlessOfflineRunning = false;
            if (!completed) {
                try {
                    if (isCancelled()) {
                        bridge.fail(CODE_CANCELLED, 0);
                    }
                } catch (e) {
                }
            }
        }
    })();
})();
