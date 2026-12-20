"""Remotion `Diagram` композициясы (оригиналдуу диаграммалар) катталган жана үч шаблону бар (тармаксыз, рендерсиз)."""

import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "tools" / "remotion" / "src"


class DiagramFiles(unittest.TestCase):
    def test_registered(self):
        root = (SRC / "Root.tsx").read_text(encoding="utf-8")
        self.assertIn('id="Diagram"', root)
        self.assertIn("calculateDiagramMetadata", root)

    def test_templates(self):
        src = (SRC / "Diagram.tsx").read_text(encoding="utf-8")
        for t in ("cellar", "osmosis", "timeline"):
            self.assertIn(f"'{t}'", src)

    def test_no_stock_or_branding(self):
        src = (SRC / "Diagram.tsx").read_text(encoding="utf-8").lower()
        for bad in ("staticfile", "<img", "http://", "https://"):
            self.assertNotIn(bad, src)


if __name__ == "__main__":
    unittest.main()
