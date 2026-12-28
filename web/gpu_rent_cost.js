import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";
import { cardFromName } from "./card.js";

const TYPE = "GPURentCost";

// How long the last run took, so its time can be used with one press.
// Runs in which only this node worked are left out.
let startedAt = 0;
let didOtherWork = false;
let lastRunSeconds = 0;

api.addEventListener("execution_start", () => {
  startedAt = performance.now();
  didOtherWork = false;
});

api.addEventListener("executing", ({ detail }) => {
  const id = detail && typeof detail === "object" ? detail.node : detail;
  if (id === null || id === undefined) return;
  const node = app.graph?.getNodeById?.(Number(id));
  if (!node || (node.comfyClass ?? node.type) !== TYPE) didOtherWork = true;
});

api.addEventListener("execution_success", () => {
  if (startedAt && didOtherWork) lastRunSeconds = (performance.now() - startedAt) / 1000;
  startedAt = 0;
});

function el(tag, text, style) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (style) node.style.cssText = style;
  return node;
}

// The card ComfyUI itself runs on, read from ComfyUI's own address on this machine. It goes nowhere else.
async function ownCard() {
  try {
    const stats = await (await api.fetchApi("/system_stats")).json();
    return cardFromName(stats?.devices?.[0]?.name);
  } catch {
    return null;
  }
}

function money(value) {
  return value < 0.01 ? "under $0.01" : "$" + value.toFixed(2);
}

function duration(hours) {
  const minutes = Math.max(1, Math.round(hours * 60));
  return minutes < 90 ? minutes + " min" : (minutes / 60).toFixed(1) + " h";
}

function link(text, url) {
  const a = el("a", text, "color:inherit;text-decoration:underline dotted;text-underline-offset:3px");
  // Only an https page is ever opened, whatever the answer holds.
  if (typeof url === "string" && url.startsWith("https://")) {
    a.href = url;
    a.target = "_blank";
    a.rel = "noopener";
  }
  return a;
}

function show(box, result) {
  box.replaceChildren();
  box.append(el("div", result.title, "font-weight:600;margin-bottom:6px"));

  // What changes how the figures should be read stands above them.
  for (const text of [result.basis, result.warning]) {
    if (text) box.append(el("div", text, "opacity:.85;margin-bottom:6px;line-height:1.4"));
  }

  const table = el("table", "", "width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums");
  const head = el("tr");
  const columns = [["GPU", "left"], ["Total", "right"], ["Time", "right"], ["Cloud, per hour", "right"]];
  for (const [name, side] of columns) {
    head.append(el("th", name, "text-align:" + side + ";font-weight:500;opacity:.65;padding:2px 4px"));
  }
  table.append(head);

  for (const row of result.rows) {
    const tr = el("tr", "", "border-top:1px solid rgba(128,128,128,.25)");
    tr.title = Number(row.unit_seconds.toPrecision(4)) + " s per " + result.unit + ", "
      + (row.measured ? "timed on this card" : "estimated from cards we timed");
    const gpu = el("td", "", "padding:3px 4px");
    gpu.append(link(row.gpu, row.url));
    if (!row.measured) gpu.append(el("span", " est.", "opacity:.6"));
    tr.append(gpu);
    const cloud = row.cloud + " $" + Number(row.usd_per_hr || 0).toFixed(2) + (row.interruptible ? " *" : "");
    for (const value of [money(row.total_usd), duration(row.hours), cloud]) {
      tr.append(el("td", value, "padding:3px 4px;text-align:right"));
    }
    table.append(tr);
  }
  box.append(table);

  const notes = el("div", "", "opacity:.75;margin-top:6px;line-height:1.4");
  if (result.quick_start?.url || result.comfy_cloud?.url) {
    const start = el("div", "", "margin-top:6px;padding-top:6px;border-top:1px solid rgba(128,128,128,.25);line-height:1.45");
    if (result.quick_start?.url) {
      const line = el("div", "Ready-made GPU setup: ");
      const qs = result.quick_start;
      const rate = qs.usd_per_hr ? " ($" + Number(qs.usd_per_hr).toFixed(2) + "/h)" : "";
      line.append(link(qs.label + (qs.gpu ? " on " + qs.gpu : "") + rate, qs.url));
      start.append(line);
    }
    if (result.comfy_cloud?.url) {
      const line = el("div", "In your browser: ");
      const cc = result.comfy_cloud;
      const detail = cc.free_runs && cc.plan_usd ? " (" + cc.free_runs + " free runs, plans from $" + cc.plan_usd + "/mo)" : "";
      line.append(link((cc.label || "Comfy Cloud") + detail, cc.url));
      start.append(line);
    }
    box.append(start);
  }
  if (result.rows.some((row) => row.interruptible)) {
    notes.append(el("div", "* The cloud can stop this machine at any moment."));
  }
  const read = String(result.updated_at || "").slice(0, 16).replace("T", " ");
  const source = el("div", read ? "Prices read " + read + " UTC. " : "");
  source.append(link("Timings and all prices", result.more_url));
  notes.append(source);
  notes.append(el("div", "Some of the links are from our partners. We might earn a commission if you click one."));
  box.append(notes);
}

app.registerExtension({
  name: "fastgpu.GPURentCost",
  async beforeRegisterNodeDef(nodeType, nodeData) {
    if (nodeData.name !== TYPE) return;

    const created = nodeType.prototype.onNodeCreated;
    nodeType.prototype.onNodeCreated = function () {
      const out = created ? created.apply(this, arguments) : undefined;

      const button = this.addWidget("button", "Use the time of my last run", null, async () => {
        const widget = (name) => this.widgets?.find((w) => w.name === name);
        const say = (text) => this.gpuRentCostBox?.replaceChildren(el("div", text));
        if (String(widget("job")?.value).startsWith("Train a LoRA")) {
          return say("A LoRA is counted per training step: type the seconds one step takes in your trainer under your_seconds.");
        }
        if (!lastRunSeconds) {
          return say("No run to take a time from yet. Run your workflow, then press this again.");
        }
        const seconds = widget("your_seconds");
        const gpu = widget("your_gpu");
        if (!seconds || !gpu) return;
        const card = await ownCard();
        if (card) gpu.value = card;
        seconds.value = Math.round(lastRunSeconds * 10) / 10;
        const took = "Your last run took " + seconds.value + " s" + (card ? " on your " + card : "") + ". ";
        const counts = "It counts as one clip or image, so divide it if the run made several. Use a second run: the first also loads the model. ";
        say(took + counts + (gpu.value === "not set"
          ? "We have not timed your card. If yours is as fast as one under your_gpu, pick that one, then run again."
          : "Run again to use it."));
        this.setDirtyCanvas?.(true, true);
      });
      button.serialize = false;

      // The frame takes the room the node gives it and the text scrolls inside, so a long table never outgrows the node.
      const frame = el("div", "", "position:relative;width:100%;height:100%;min-height:260px");
      const box = el(
        "div",
        "Run the workflow to see today's prices.",
        "position:absolute;inset:0;box-sizing:border-box;overflow:auto;padding:8px;"
          + "font:12px/1.35 system-ui,sans-serif;color:var(--fg-color,#ddd);"
          + "background:var(--comfy-input-bg,#222);border-radius:6px"
      );
      frame.append(box);
      this.gpuRentCostBox = box;
      const widget = this.addDOMWidget("gpu_rent_cost", "div", frame, { serialize: false, getMinHeight: () => 260 });
      widget.serialize = false;
      this.setSize?.([Math.max(this.size[0], 430), Math.max(this.size[1], 560)]);
      return out;
    };

    const executed = nodeType.prototype.onExecuted;
    nodeType.prototype.onExecuted = function (message) {
      executed?.apply(this, arguments);
      const result = message?.gpu_rent_cost?.[0];
      if (result && this.gpuRentCostBox) show(this.gpuRentCostBox, result);
    };
  },
});
