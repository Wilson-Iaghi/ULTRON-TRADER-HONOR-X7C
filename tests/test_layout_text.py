import unittest

from ultron.layout_text import normalize_display_text, responsive_metrics


class LayoutTextTest(unittest.TestCase):
    def test_literal_newlines_become_real_breaks(self):
        text = normalize_display_text(
            "Gemini: OK\\nOpenRouter: OK\\r\\nConsenso: AGUARDAR"
        )
        self.assertEqual(
            text, "Gemini: OK\nOpenRouter: OK\nConsenso: AGUARDAR"
        )
        self.assertNotIn("\\n", text)

    def test_blank_runs_are_compacted(self):
        self.assertEqual(normalize_display_text("a\n\n\n\nb"), "a\n\nb")

    def test_xiaomi_width_uses_compact_metrics(self):
        # Redmi Note 14: cerca de 393 dp de largura logica.
        metrics = responsive_metrics(393, 873)
        self.assertEqual(metrics["page_padding"], 10)
        self.assertEqual(metrics["page_spacing"], 8)
        self.assertEqual(metrics["card_height"], 74)
        self.assertGreaterEqual(metrics["scanner_height"], 150)
        self.assertLessEqual(metrics["scanner_height"], 230)

    def test_wide_screen_keeps_roomier_metrics(self):
        metrics = responsive_metrics(600, 900)
        self.assertEqual(metrics["page_padding"], 14)
        self.assertEqual(metrics["card_height"], 82)


if __name__ == "__main__":
    unittest.main()
