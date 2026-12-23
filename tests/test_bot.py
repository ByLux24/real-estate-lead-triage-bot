import csv
import tempfile
import unittest
from pathlib import Path

import bot


class LeadTriageTests(unittest.TestCase):
    def test_budget_parser(self):
        self.assertEqual(bot.parse_budget("S/ 45,000"), 45000.0)
        self.assertIsNone(bot.parse_budget("por definir"))

    def test_hot_lead(self):
        lead = {
            "name": "María López",
            "channel": "WhatsApp",
            "budget_pen": "45000",
            "zone": "Chancay",
            "message": "Quiero comprar un terreno este mes y coordinar una visita.",
        }
        self.assertEqual(bot.classify(lead, 45000.0)[0], "CALIENTE")

    def test_sensitive_payment_goes_to_human(self):
        lead = {
            "name": "José Pérez",
            "channel": "WhatsApp",
            "budget_pen": "50000",
            "zone": "Chancay",
            "message": "Ya hice el depósito y necesito que me envíen el contrato.",
        }
        self.assertEqual(bot.classify(lead, 50000.0)[0], "REVISION_HUMANA")

    def test_generic_information_request_needs_more_details(self):
        lead = {
            "name": "Ana Torres",
            "channel": "Web",
            "budget_pen": "",
            "zone": "Huacho",
            "message": "Hola, deseo información.",
        }
        self.assertEqual(bot.classify(lead, None)[0], "FALTA_INFO")

    def test_missing_message_does_not_crash(self):
        lead = {
            "name": "Luis",
            "channel": "Web",
            "budget_pen": "",
            "zone": "",
            "message": "",
        }
        result = bot.enrich(lead, 1, True)
        self.assertEqual(result["classification"], "FALTA_INFO")
        self.assertTrue(result["reply_draft"])

    def test_csv_missing_required_column_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "invalid.csv"
            path.write_text("name,channel,message\nAna,Web,Hola\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                bot.load_leads(path)

    def test_outputs_are_written(self):
        with tempfile.TemporaryDirectory() as folder:
            results = [bot.enrich({
                "name": "María", "channel": "Web", "budget_pen": "40000",
                "zone": "Huaral", "message": "Quiero comprar este mes."
            }, 1, True)]
            bot.write_outputs(results, Path(folder))
            self.assertTrue((Path(folder) / "output_leads.json").exists())
            self.assertTrue((Path(folder) / "output_summary.md").exists())


if __name__ == "__main__":
    unittest.main()
