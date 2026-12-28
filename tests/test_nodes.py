"""python -m unittest discover -s tests   (offline: the service's answer is a saved copy)"""
import importlib.util
import io
import json
import pathlib
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("gpu_rent_nodes", ROOT / "nodes.py")
nodes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nodes)
ANSWER = json.loads((ROOT / "tests" / "answer-wan-100-clips.json").read_text())
JOB = "Wan 2.2 video, 720p, 5 s, 4 steps"


def plan(**kw):
    args = dict(job=JOB, how_many=100, your_gpu=nodes.NOT_SET, your_seconds=0.0, order="cheapest first")
    args.update(kw)
    return nodes.plan(ANSWER, args["job"], args["how_many"], args["your_gpu"], args["your_seconds"], args["order"])


class Plan(unittest.TestCase):
    def test_totals_are_the_services_own_when_nothing_is_scaled(self):
        service = {c["gpu"]: c["best_total_usd"] for c in ANSWER["configurations"]}
        for row in plan()["rows"]:
            self.assertEqual(row["total_usd"], service[row["gpu"]])

    def test_order(self):
        totals = [r["total_usd"] for r in plan()["rows"]]
        hours = [r["hours"] for r in plan(order="fastest first")["rows"]]
        self.assertEqual(totals, sorted(totals))
        self.assertEqual(hours, sorted(hours))

    def test_own_time_scales_every_card(self):
        ours = next(c for c in ANSWER["configurations"] if c["gpu"] == "RTX 3090")["unit_seconds"]
        base = {r["gpu"]: r for r in plan()["rows"]}
        double = plan(your_gpu="RTX 3090", your_seconds=ours * 2)
        for row in double["rows"]:
            self.assertAlmostEqual(row["unit_seconds"], base[row["gpu"]]["unit_seconds"] * 2, places=6)
            self.assertGreater(row["total_usd"], base[row["gpu"]]["total_usd"] * 1.9)
            self.assertLess(row["total_usd"], base[row["gpu"]]["total_usd"] * 2.01)

    def test_a_card_we_did_not_time_changes_no_figure(self):
        answer = json.loads(json.dumps(ANSWER))
        for c in answer["configurations"]:
            if c["gpu"] == "A40":
                c["measured_timing"] = False
        result = nodes.plan(answer, JOB, 100, "A40", 50.0, "cheapest first")
        self.assertEqual([r["total_usd"] for r in result["rows"]], [r["total_usd"] for r in plan()["rows"]])

    def test_errors_are_plain(self):
        with self.assertRaises(nodes.RentCostError):
            nodes.plan({"configurations": []}, JOB, 1, nodes.NOT_SET, 0, "cheapest first")
        with mock.patch("urllib.request.urlopen", side_effect=nodes.urllib.error.URLError("offline")):
            with self.assertRaises(nodes.RentCostError):
                nodes.fetch(nodes.API)

    def test_a_refusal_shows_the_services_own_reason(self):
        for body, shown in ((b'{"error": "Unknown model."}', "Unknown model."), (b"<html>", "HTTP 400")):
            refusal = nodes.urllib.error.HTTPError(nodes.API, 400, "Bad Request", {}, io.BytesIO(body))
            with mock.patch("urllib.request.urlopen", side_effect=refusal):
                with self.assertRaisesRegex(nodes.RentCostError, shown):
                    nodes.fetch(nodes.API)

    def test_only_job_and_count_are_sent(self):
        sent = nodes.urllib.parse.parse_qs(nodes.urllib.parse.urlparse(nodes.query(JOB, 100)).query)
        self.assertEqual(set(sent), {"mode", "model", "minutes", "limit"})

    def test_node_returns_text_and_number(self):
        with mock.patch.object(nodes, "fetch", return_value=ANSWER):
            out = nodes.GPURentCost().run(JOB, 100, "cheapest first")
        text, low = out["result"]
        self.assertIn("RTX 4090", text)
        self.assertIn("Comfy Cloud", text)
        self.assertIn("Some of the links are from our partners.", text)
        self.assertEqual(low, min(c["best_total_usd"] for c in ANSWER["configurations"]))

    def test_quick_start_and_comfy_cloud_links(self):
        result = plan()
        self.assertIsNotNone(result["comfy_cloud"])
        self.assertTrue(result["comfy_cloud"]["url"].startswith("https://fastgpu.co/providers/comfycloud?"))
        self.assertIn("utm_source=comfyui", result["comfy_cloud"]["url"])
        if result["quick_start"]:
            self.assertIn("?utm_source=comfyui&utm_medium=node#", result["quick_start"]["url"])
        lora = plan(job="Train a LoRA: Wan 2.2 14B")
        self.assertIsNone(lora["comfy_cloud"])


if __name__ == "__main__":
    unittest.main()
