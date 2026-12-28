"""GPU Rent Cost: what a batch of clips, images or LoRA steps costs on each rented GPU, at today's prices.

The node asks one public address, https://fastgpu.co/api/v1/creative-cost, and only when it runs. It sends the job you
picked and how many you want, nothing else: no prompt, no file, no machine details. Nothing to install.
"""
import json
import ssl
import urllib.error
import urllib.parse
import urllib.request

VERSION = "1.1.0"
API = "https://fastgpu.co/api/v1/creative-cost"
NOT_SET = "not set"
SETUPS_URL = "https://fastgpu.co/one-click-gpu-setups"
COMFY_CLOUD_URL = "https://fastgpu.co/providers/comfycloud"

# label -> (mode, model id at the API, seconds of video per clip, what one unit is called, how its page opens on it)
JOBS = {
    "Wan 2.2 video, 720p, 5 s, 4 steps": ("video", "wan-2-2-720p-4step", 5, "clip", "clip=wan22-1280x720-5s-4step&n="),
    "Wan 2.2 video, 480p, 5 s, 4 steps": ("video", "wan-2-2-480p-4step", 5, "clip", "clip=wan22-832x480-5s-4step&n="),
    "Wan 2.2 video, 720p, 5 s, 20 steps": ("video", "wan-2-2-720p-20step", 5, "clip", "clip=wan22-1280x720-5s-20step&n="),
    "LTX 2.5 video with sound, 720p, 5 s": ("video", "ltx-2-5-720p-5s", 5, "clip", "clip=ltx25-1280x704-5s&n="),
    "LTX 2.5 video with sound, 720p, 10 s": ("video", "ltx-2-5-720p-10s", 10, "clip", "clip=ltx25-1280x704-10s&n="),
    "LTX 2.5 video with sound, 1080p, 5 s": ("video", "ltx-2-5-1080p-5s", 5, "clip", "clip=ltx25-1920x1088-5s&n="),
    "Z-Image Turbo, 1024x1024, 8 steps": ("image", "z-image-turbo", None, "image", "n="),
    "Train a LoRA: Z-Image Turbo": ("lora", "z-image-turbo-lora", None, "step", "steps="),
    "Train a LoRA: FLUX.2 klein 4B": ("lora", "flux-2-klein-4b-lora", None, "step", "steps="),
    "Train a LoRA: Wan 2.2 14B": ("lora", "wan-2-2-lora", None, "step", "steps="),
}

# Cards timed for at least one of the jobs above, so a run of your own can be compared with ours on the same card.
CARDS = ["RTX 5090", "RTX 4090", "RTX 3090", "A5000", "A40", "L40S", "RTX PRO 6000", "A100 80GB", "H100 SXM"]


class RentCostError(RuntimeError):
    """Shown on the node as it is written here."""


def query(job, how_many):
    mode, model, clip_seconds = JOBS[job][:3]
    params = {"mode": mode, "model": model, "limit": 20}
    if mode == "video":
        params["minutes"] = round(how_many * clip_seconds / 60, 4)
    elif mode == "image":
        params["units"] = how_many
    else:
        params["steps"] = how_many
    return API + "?" + urllib.parse.urlencode(params)


def certificates():
    """The system's certificates plus the list ComfyUI brings along, for a Python that has none of its own."""
    context = ssl.create_default_context()
    try:
        import certifi

        context.load_verify_locations(certifi.where())
    except (ImportError, OSError):
        pass
    return context


def fetch(url, timeout=20):
    request = urllib.request.Request(
        url, headers={"User-Agent": "comfyui-gpu-rent-cost/" + VERSION, "Accept": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout, context=certificates()) as answer:
            return json.load(answer)
    except urllib.error.HTTPError as error:
        try:
            reason = json.load(error)["error"]
        except (ValueError, KeyError, TypeError, OSError):
            reason = "The price service answered HTTP %s. Try again in a minute." % error.code
        raise RentCostError(str(reason)) from error
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        raise RentCostError("Could not read today's prices from fastgpu.co (%s)." % error) from error


def money(value):
    return "under $0.01" if value < 0.01 else "$%.2f" % value


def duration(hours):
    minutes = max(1, round(hours * 60))
    return "%d min" % minutes if minutes < 90 else "%.1f h" % (minutes / 60)


def tagged(url):
    if not url:
        return ""
    base, sep, frag = url.partition("#")
    joined = base + ("&" if "?" in base else "?") + "utm_source=comfyui&utm_medium=node"
    return joined + (sep + frag if sep else "")


def plan(data, job, how_many, your_gpu, your_seconds, order):
    """Rows for the node, worked out from the service's answer. Raises RentCostError when nothing can be shown."""
    if data.get("error"):
        raise RentCostError(data["error"])
    mode = JOBS[job][0]
    unit = JOBS[job][3]
    found = [c for c in data.get("configurations") or [] if c.get("best_total_usd") is not None]
    if not found:
        raise RentCostError("No cloud has a fitting GPU for this job in stock right now.")
    service_units = (data.get("workload") or {}).get("units") or how_many

    scale, basis = 1.0, ""
    if your_seconds > 0 and your_gpu != NOT_SET:
        same = next((c for c in found if c["gpu"] == your_gpu and c.get("measured_timing")), None)
        if same:
            scale = your_seconds / same["unit_seconds"]
            basis = "Your %s took %.4g s per %s, our test took %.4g s. Every time below is multiplied by %.3g." % (
                your_gpu, your_seconds, unit, same["unit_seconds"], scale)
        else:
            basis = "We have no timing of this job on your %s, so your own time was not used." % your_gpu

    rows = []
    for c in found:
        setup = c.get("setup_seconds") or 0
        seconds = c["unit_seconds"] * scale
        hours = (setup + how_many * seconds) / 3600
        before = (setup + service_units * c["unit_seconds"]) / 3600
        # The service's own total holds the cloud's billing steps and the extra time of interruptible machines.
        total = c["best_total_usd"] * hours / before if (scale != 1.0 or service_units != how_many) and before else c["best_total_usd"]
        rent = c.get("spot") if c.get("best_mode") == "spot" else c.get("on_demand")
        rows.append({
            "gpu": c["gpu"],
            "vram_gb": c.get("vram_gb"),
            "unit_seconds": seconds,
            "hours": hours,
            "total_usd": total,
            "cloud": (rent or {}).get("provider_label") or "",
            "usd_per_hr": (rent or {}).get("usd_per_hr"),
            "interruptible": c.get("best_mode") == "spot",
            "measured": bool(c.get("measured_timing")),
            "url": tagged(c.get("page_url")),
        })
    rows.sort(key=(lambda r: (r["hours"], r["total_usd"])) if order == "fastest first" else (lambda r: (r["total_usd"], r["hours"])))
    workload = data.get("workload") or {}
    page = workload.get("detail_page_url") or ""
    rp = data.get("runpod_one_click") or {}
    quick_start = None
    if rp.get("template_name") and rp.get("template_slug"):
        quick_start = {
            "label": rp["template_name"],
            "gpu": rp.get("gpu") or "",
            "usd_per_hr": rp.get("usd_per_hr"),
            "url": tagged(SETUPS_URL + "#" + str(rp["template_slug"])),
        }
    comfy_cloud = None
    if mode != "lora":
        cc = data.get("comfy_cloud") or {}
        comfy_cloud = {
            "label": cc.get("label") or "Comfy Cloud",
            "free_runs": cc.get("free_runs"),
            "plan_usd": cc.get("plan_usd"),
            "url": tagged(cc.get("page_url") or COMFY_CLOUD_URL),
        }
    return {
        "title": "%s x %s" % ("{:,}".format(how_many), job),
        "unit": unit,
        "basis": basis,
        "warning": workload.get("host_ram_warning") or "",
        "updated_at": data.get("updated_at") or "",
        "more_url": tagged(page + ("&" if "?" in page else "?") + JOBS[job][4] + str(how_many)) if page else "",
        "quick_start": quick_start,
        "comfy_cloud": comfy_cloud,
        "rows": rows,
    }


def as_text(result):
    lines = [result["title"], ""]
    for r in result["rows"]:
        lines.append("%-13s %-11s %8s   %.4g s per %s%s   %s at $%.2f/h%s" % (
            r["gpu"], money(r["total_usd"]), duration(r["hours"]), r["unit_seconds"], result["unit"],
            "" if r["measured"] else " (estimate)", r["cloud"], r["usd_per_hr"] or 0,
            ", can be interrupted" if r["interruptible"] else ""))
    lines.append("")
    for extra in (result["basis"], result["warning"]):
        if extra:
            lines.append(extra)
    qs = result.get("quick_start")
    if qs and qs.get("url"):
        rate = " ($%.2f/h)" % qs["usd_per_hr"] if qs.get("usd_per_hr") else ""
        gpu = " on %s" % qs["gpu"] if qs.get("gpu") else ""
        lines.append("Ready-made GPU setup: %s%s%s -> %s" % (qs["label"], gpu, rate, qs["url"]))
    cc = result.get("comfy_cloud")
    if cc and cc.get("url"):
        lines.append("Run in browser (no GPU to manage): %s -> %s" % (cc.get("label") or "Comfy Cloud", cc["url"]))
    lines.append("Prices read %s. Source: %s" % (result["updated_at"][:16].replace("T", " ") + " UTC", result["more_url"]))
    lines.append("Some of the links are from our partners. We might earn a commission if you click one.")
    return "\n".join(lines)


class GPURentCost:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "job": (list(JOBS), {"tooltip": "What you want to make. Each job was timed on rented cards."}),
                "how_many": ("INT", {"default": 100, "min": 1, "max": 100000,
                                     "tooltip": "Clips, images, or training steps for a LoRA."}),
                "order": (["cheapest first", "fastest first"],),
            },
            "optional": {
                "your_gpu": ([NOT_SET] + CARDS, {"tooltip": "The card you ran it on, to use your own time."}),
                "your_seconds": ("FLOAT", {"default": 0.0, "min": 0.0, "max": 100000.0, "step": 0.1,
                                           "tooltip": "Seconds one clip, image or training step took on your card. 0 uses our timings."}),
            },
        }

    RETURN_TYPES = ("STRING", "FLOAT")
    RETURN_NAMES = ("report", "lowest_usd")
    FUNCTION = "run"
    OUTPUT_NODE = True
    CATEGORY = "utils/cost"
    DESCRIPTION = ("Shows what a batch of video clips, images or LoRA training steps costs on each rented cloud GPU "
                   "at today's prices, and how long it takes. Enter the time of your own run to fit it to your workflow.")
    SEARCH_ALIASES = ["gpu cost", "gpu price", "cloud gpu", "cloud cost", "rent gpu", "render cost", "lora training cost"]

    @classmethod
    def IS_CHANGED(cls, **_):
        return float("nan")  # prices move, so a queued run always reads them again

    def run(self, job, how_many, order, your_gpu=NOT_SET, your_seconds=0.0):
        result = plan(fetch(query(job, how_many)), job, how_many, your_gpu, your_seconds, order)
        return {"ui": {"gpu_rent_cost": [result]},
                "result": (as_text(result), float(min(r["total_usd"] for r in result["rows"])))}


NODE_CLASS_MAPPINGS = {"GPURentCost": GPURentCost}
NODE_DISPLAY_NAME_MAPPINGS = {"GPURentCost": "GPU Rent Cost"}
