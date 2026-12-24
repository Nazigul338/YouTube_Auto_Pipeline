import unittest

from pipeline import hfinserts as hi


class InsertTests(unittest.TestCase):
    def test_all_samples_build(self):
        for kind, data in hi.SAMPLES.items():
            page = hi.build_html(kind, data, 5.0)
            for mark in ("__W__", "__FIT__", "__CSS__", "__JS__", "__DUR__", "__DATA__", "__ACCENT__"):
                self.assertNotIn(mark, page, kind)

    def test_text_cannot_break_script(self):
        page = hi.build_html("subscribe", {"cta": "</script><b>"}, 4.0)
        self.assertNotIn("</script><b>", page)

    def test_bad_data_rejected(self):
        for kind, data in [("checklist", {"title": "a", "items": ["b"]}),
                           ("linechart", {"title": "a", "points": [["1", 1], ["2", 2], ["3", 3]]}),
                           ("calendar", {"label": "x", "to": 0}), ("nope", {})]:
            with self.assertRaises(ValueError, msg=kind):
                hi.build_html(kind, data, 5.0)

    def test_bad_accent_falls_back(self):
        self.assertIn('ACCENT = "#f2c14e"', hi.build_html("subscribe", {}, 4.0, 'red";x'))


if __name__ == "__main__":
    unittest.main()
