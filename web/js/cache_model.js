import { app } from "../../scripts/app.js";

const POLICY_WIDGETS = {
    interval: new Set(["compute_interval"]),
    teacache: new Set(["change_threshold", "max_skip_steps"]),
};

const DYNAMIC_WIDGET_NAMES = new Set(
    Object.values(POLICY_WIDGETS).flatMap((names) => [...names])
);

function setWidgetVisible(widget, visible) {
    widget.hidden = !visible;
    widget.computeSize = visible ? undefined : () => [0, -4];
}

function setupPolicyWidgets(node) {
    const policyWidget = node.widgets?.find((w) => w.name === "policy");
    if (!policyWidget) return;

    const rebuild = () => {
        const visibleNames = POLICY_WIDGETS[policyWidget.value] || new Set();
        for (const widget of node.widgets || []) {
            if (DYNAMIC_WIDGET_NAMES.has(widget.name)) {
                setWidgetVisible(widget, visibleNames.has(widget.name));
            }
        }
        node.setSize?.(node.computeSize?.());
    };

    const previousCallback = policyWidget.callback;
    policyWidget.callback = function (...args) {
        previousCallback?.apply(this, args);
        rebuild();
    };
    rebuild();
}

app.registerExtension({
    name: "CacheForge.policy_widgets",
    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name !== "CacheForgeCacheModel") return;

        const onNodeCreated = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function (...args) {
            onNodeCreated?.apply(this, args);
            setupPolicyWidgets(this);
        };
    },
});
