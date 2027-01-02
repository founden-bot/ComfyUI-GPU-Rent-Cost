# GPU Rent Cost for ComfyUI

A node that shows what a batch of video clips, images or LoRA training steps would cost on each rented cloud GPU at today's prices, and how long it would take. Useful when your own card is too slow or too small for the batch and you want to know what renting one for the job costs.

<img src="screenshot.png" width="480" alt="The GPU Rent Cost node: 100 Wan 2.2 clips, with the total price, the time and the cheapest cloud for each GPU">

## Use it

1. Add **GPU Rent Cost** (under `utils/cost`, or double-click the canvas and search for "gpu cost").
2. Pick the job and how many you want, then press Run.
3. Each GPU's name opens its page with every cloud that rents it.

**Fit it to your own workflow.** Our times come from ComfyUI's built-in templates. Yours may take longer or shorter, so:

1. Put the node in your workflow and run it twice (the first run also loads the model).
2. Press **Use the time of my last run**. It fills in the seconds and, if we timed your card, the card. The time counts as one clip or image, so divide it if the run made several.
3. Run again. Every time and total is scaled by how your run compares with ours on that same card.

The node has two outputs: `report` (the table as text) and `lowest_usd` (a number), if you want to save them with your images.

## Rent a card with the model already on it

ComfyUI on a rented GPU usually opens with its workflows and without the models. These two download the model for you and open ComfyUI a few minutes after you rent:

- [Wan 2.2 14B, text to video and image to video](https://fastgpu.co/one-click-gpu-setups?utm_source=comfyui&utm_medium=readme#wan-2-2-comfyui)
- [Z-Image Turbo, text to image](https://fastgpu.co/one-click-gpu-setups?utm_source=comfyui&utm_medium=readme#z-image-turbo-comfyui)

They use RunPod's own ComfyUI image, and [the start script is open](https://github.com/founden-bot/runpod-templates). For any other model, [this is how to get it onto the machine](https://fastgpu.co/blog/run-comfyui-on-a-cloud-gpu?utm_source=comfyui&utm_medium=readme).

Prefer ComfyUI in your browser with no GPU machine to start or stop? Compare [Comfy Cloud plans against renting a GPU by the hour](https://fastgpu.co/providers/comfycloud?utm_source=comfyui&utm_medium=readme).

## Moving a ComfyUI video pipeline off AWS, GCP, or Azure?

Compare live 90-day Q1 2027 compute plus outbound media egress across RTX PRO 6000 (96 GB), L40S, and RTX 5090 clouds in the [Q1 2027 Video-Gen GPU Migration TCO Planner](https://fastgpu.co/q1-gpu-migration?workload=video&utm_source=comfyui&utm_medium=readme&utm_campaign=q1-2027-migration).

## The jobs

| Job | Timed with |
|---|---|
| Wan 2.2 14B text to video, 720p and 480p, 5 s, 4 or 20 steps | ComfyUI's built-in Wan 2.2 template |
| LTX 2.5 with sound, 720p and 1080p, 5 or 10 s | ComfyUI's built-in LTX 2.5 template |
| Z-Image Turbo, 1024x1024, 8 steps | ComfyUI's built-in Z-Image Turbo template |
| LoRA training for Z-Image Turbo, FLUX.2 klein 4B and Wan 2.2 14B | AI Toolkit |

We rented nine cards one at a time on 24 December 2026 (RTX 5090, RTX 4090, RTX 3090, A5000, A40, L40S, RTX PRO 6000, A100 80GB, H100 SXM) and timed the jobs on them. A card marked **est.** was not timed for that job: its figure is worked out from the cards that were. The raw runs are open: [timings on Hugging Face](https://huggingface.co/datasets/fastgpu/comfyui-video-lora-gpu-benchmarks) (CC BY 4.0).

The total includes the time to download the model and load it once. It does not include storage or the time you spend writing prompts. A star after a price means the cloud can stop that machine at any moment.

## How long one clip or image took

Seconds, once the model was loaded (middle of our runs, ComfyUI 0.48.0, 5-second clips, Wan 2.2 with 4 steps):

| GPU | Wan 2.2 14B, 480p | Wan 2.2 14B, 720p | LTX 2.5, 720p | LTX 2.5, 1080p | Z-Image Turbo, 1024x1024 |
|---|---|---|---|---|---|
| H100 SXM | 20 | 74 | 29 | 55 | 1.6 |
| RTX PRO 6000 | 21 | 79 | 20 | 42 | 1.8 |
| RTX 5090 | 29 | 116 | 18 | 46 | 2.5 |
| L40S | 39 | 143 | 28 | 67 | 3.1 |
| RTX 4090 | 43 | 159 | 36 | 73 | 3.6 |
| A100 80GB | 46 | 161 | 44 | 89 | 3.4 |
| A40 | 80 | 273 | 59 | 135 | 5.6 |
| A5000 | 109 | 373 | 85 | 168 | 6.8 |
| RTX 3090 | 111 | 409 | 74 | 148 | 7.7 |

What that means in money changes with the prices, which is why the node reads them when it runs. On 26 December 2026, 100 Wan 2.2 clips at 720p came to $0.76 on an RTX 4090 rented at $0.17 an hour, in about four and a half hours.

## What it sends

One request, only when the node runs, to `https://fastgpu.co/api/v1/creative-cost`: the job you picked and how many. No prompt, no file, nothing about your machine. Your own card and time stay on your computer: the scaling happens in the node. It needs no key and no account, and it installs nothing: it runs on Python itself and the certificate list ComfyUI already ships.

## Install

**ComfyUI-Manager (recommended):** open **Manager** -> **Custom Nodes Manager**, search for **GPU Rent Cost**, click **Install**, and restart ComfyUI.

**Manual install:**

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/founden-bot/ComfyUI-GPU-Rent-Cost
```

Then restart ComfyUI. An example workflow is under Templates, in this node's own section.

## Who makes it

[FastGPU](https://fastgpu.co/ai-video-cost?utm_source=comfyui&utm_medium=readme) compares live cloud and [dedicated bare-metal GPU server](https://fastgpu.co/bare-metal-gpu?utm_source=comfyui&utm_medium=readme) prices (also available as an interactive [ComfyUI & LoRA GPU Cost Calculator Space](https://huggingface.co/spaces/fastgpu/comfyui-video-lora-gpu-calculator) and [Q1 2027 GPU vs. API Break-Even Space](https://huggingface.co/spaces/fastgpu/llm-inference-cost-calculator)). Some of the links are from our partners. We might earn a commission if you click one.

A job, model or card missing, or a time that looks wrong on your machine? Open an issue with the card, the job and the seconds you got.

MIT License.

<!-- vram-benchmark-2027 -->
## Jan 2027 Live Cloud GPU $/GB-VRAM/hr Reference (RTX 4090 / 5090 / RTX PRO 6000 / A100 / H100)

Compare live on-demand rental floors for ComfyUI video, image, and LoRA runs ([live table](https://fastgpu.co/gpu-pricing?utm_source=github&utm_medium=comfyui-node&utm_campaign=vram-price-2027) | [Open in Colab](https://colab.research.google.com/github/founden-bot/fastgpu-cloud-gpu-prices/blob/main/notebooks/2027_vram_price_and_h100_a100_4090_picker.ipynb)):

- **RTX 4090 (24 GB):** [$0.17/hr Packet.ai](https://fastgpu.co/providers/packet/rtx-4090?utm_source=github&utm_medium=comfyui-node&utm_campaign=vram-price-2027) ($0.0071/GB-hr) | [$0.31/hr Vast.ai](https://fastgpu.co/providers/vast/rtx-4090?utm_source=github&utm_medium=comfyui-node&utm_campaign=vram-price-2027) | [$0.34/hr RunPod](https://fastgpu.co/providers/runpod/rtx-4090?utm_source=github&utm_medium=comfyui-node&utm_campaign=vram-price-2027)
- **RTX 5090 (32 GB):** [$0.27/hr Packet.ai](https://fastgpu.co/providers/packet/rtx-5090?utm_source=github&utm_medium=comfyui-node&utm_campaign=vram-price-2027) ($0.0084/GB-hr) | [$0.69/hr RunPod](https://fastgpu.co/providers/runpod/rtx-5090?utm_source=github&utm_medium=comfyui-node&utm_campaign=vram-price-2027)
- **RTX PRO 6000 (96 GB):** [$0.76/hr Packet.ai](https://fastgpu.co/providers/packet/rtx-pro-6000?utm_source=github&utm_medium=comfyui-node&utm_campaign=vram-price-2027) ($0.0079/GB-hr)
- **A100 80GB & H100 PCIe:** [A100 on Packet.ai ($0.79/hr)](https://fastgpu.co/providers/packet/a100-80gb?utm_source=github&utm_medium=comfyui-node&utm_campaign=vram-price-2027) | [H100 PCIe on RunPod ($1.99/hr + $10 Google bonus)](https://fastgpu.co/providers/runpod/h100-pcie?utm_source=github&utm_medium=comfyui-node&utm_campaign=vram-price-2027) | [Vultr $300 free credit](https://fastgpu.co/free-gpu-credits/vultr?utm_source=github&utm_medium=comfyui-node&utm_campaign=vram-price-2027)

Some of the links are from our partners. We might earn a commission if you click one.
<!-- /vram-benchmark-2027 -->
