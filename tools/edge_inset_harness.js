// 供 tools/verify_edge_to_edge.py 使用的最小 DOM + WebView window 模拟。
// 从 stdin 读取一个 JSON 场景，按顺序执行生成的 page-inset 脚本，
// 并报告其应用到 document body 以及顶部白色遮罩元素上的 CSS。
'use strict';

const vm = require('vm');

const INLINE_PROPS = [
    'padding-left', 'padding-top', 'padding-right', 'padding-bottom',
    'border-top', 'border-bottom',
];
const SHIELD_PROPS = [
    'position', 'top', 'left', 'right', 'height', 'background', 'z-index',
    'margin', 'padding', 'border', 'box-sizing', 'display',
];

function makeBody(left, top, right, bottom) {
    const body = { __left: left, __top: top, __right: right, __bottom: bottom, __set: {} };
    body.style = {
        setProperty(name, value, priority) {
            body.__set[name] = { value: value, priority: priority };
        },
    };
    return body;
}

let input = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', function (chunk) {
    input += chunk;
});
process.stdin.on('end', function () {
    const scenario = JSON.parse(input);
    const results = [];
    let body = makeBody(scenario.initialLeft, scenario.initialTop,
        scenario.initialRight, scenario.initialBottom);
    const headChildren = [];
    const rootChildren = [];
    let styleElement = null;

    function makeElement(tag) {
        const element = {
            tagName: String(tag).toUpperCase(),
            id: '',
            textContent: '',
            parentNode: null,
            attrs: {},
            __style: {},
        };
        element.style = {
            setProperty(name, value, priority) {
                element.__style[name] = { value: value, priority: priority };
            },
        };
        element.setAttribute = function (name, value) {
            element.attrs[name] = value;
        };
        return element;
    }

    function findById(id) {
        for (const element of headChildren) {
            if (element.id === id) {
                return element;
            }
        }
        for (const element of rootChildren) {
            if (element.id === id) {
                return element;
            }
        }
        return null;
    }

    const documentElement = {
        clientWidth: scenario.innerWidth,
        appendChild: function (element) {
            element.parentNode = documentElement;
            rootChildren.push(element);
            return element;
        },
        removeChild: function (element) {
            const index = rootChildren.indexOf(element);
            if (index >= 0) {
                rootChildren.splice(index, 1);
            }
            element.parentNode = null;
            return element;
        },
    };

    function appliedStylePadding() {
        if (!styleElement || !styleElement.textContent) {
            return null;
        }
        const bodyRule = /body\{([^}]*)\}/.exec(styleElement.textContent);
        if (!bodyRule) {
            return null;
        }
        const values = {};
        for (const side of ['left', 'top', 'right', 'bottom']) {
            const match = new RegExp('(?:^|;)\\s*padding-' + side + ':([0-9.]+)px').exec(bodyRule[1]);
            values[side] = match ? parseFloat(match[1]) : null;
        }
        return values;
    }

    const head = {
        appendChild: function (element) {
            element.parentNode = head;
            headChildren.push(element);
            styleElement = element;
            return element;
        },
        removeChild: function (element) {
            const index = headChildren.indexOf(element);
            if (index >= 0) {
                headChildren.splice(index, 1);
            }
            element.parentNode = null;
            if (styleElement === element) {
                styleElement = null;
            }
            return element;
        },
    };
    const document = {
        body: scenario.noBody ? null : body,
        documentElement: documentElement,
        head: head,
        createElement: makeElement,
        getElementById: findById,
    };
    const sandbox = {
        innerWidth: scenario.innerWidth,
        document: document,
        getComputedStyle: function (element) {
            if (element === document.body) {
                // 在浏览器中，我们注入的生效 <style> 在移除之前会覆盖
                // 页面自身的 body padding。
                const active = appliedStylePadding();
                if (active !== null) {
                    return {
                        paddingLeft: (active.left !== null ? active.left : element.__left) + 'px',
                        paddingTop: (active.top !== null ? active.top : element.__top) + 'px',
                        paddingRight: (active.right !== null ? active.right : element.__right) + 'px',
                        paddingBottom: (active.bottom !== null ? active.bottom : element.__bottom) + 'px',
                    };
                }
            }
            return {
                paddingLeft: element.__left + 'px',
                paddingTop: element.__top + 'px',
                paddingRight: element.__right + 'px',
                paddingBottom: element.__bottom + 'px',
            };
        },
    };
    sandbox.window = sandbox;
    sandbox.globalThis = sandbox;
    const context = vm.createContext(sandbox);
    let lastError = null;
    for (const step of scenario.steps) {
        if (step.replaceBody) {
            body = makeBody(step.newLeft, step.newTop, step.newRight, step.newBottom);
            document.body = body;
        }
        if (step.noBody) {
            document.body = null;
        }
        let runError = null;
        try {
            vm.runInContext(step.script, context);
        } catch (error) {
            runError = String(error);
        }
        lastError = runError;
        const inline = {};
        const priority = {};
        if (body) {
            for (const prop of INLINE_PROPS) {
                const entry = body.__set[prop];
                inline[prop] = entry ? entry.value : null;
                priority[prop] = entry ? entry.priority : null;
            }
        }
        const state = sandbox.__limitlessAppEdgeInsets
            ? { left: sandbox.__limitlessAppEdgeInsets.left, top: sandbox.__limitlessAppEdgeInsets.top,
                right: sandbox.__limitlessAppEdgeInsets.right, bottom: sandbox.__limitlessAppEdgeInsets.bottom }
            : null;
        const shield = findById('__limitless_app_top_edge');
        const shieldStyle = {};
        if (shield) {
            for (const prop of SHIELD_PROPS) {
                const entry = shield.__style[prop];
                shieldStyle[prop] = entry ? entry.value : null;
            }
        }
        results.push({
            error: runError,
            styleId: styleElement ? styleElement.id : null,
            styleText: styleElement ? styleElement.textContent : null,
            styleCount: headChildren.length,
            inline: inline,
            priority: priority,
            state: state,
            shield: shield ? shieldStyle : null,
            shieldId: shield ? shield.id : null,
            shieldHidden: shield ? shield.attrs['aria-hidden'] || null : null,
            shieldCount: rootChildren.filter(function (element) {
                return element.id === '__limitless_app_top_edge';
            }).length,
        });
    }
    process.stdout.write(JSON.stringify({ results: results, lastError: lastError }));
});
