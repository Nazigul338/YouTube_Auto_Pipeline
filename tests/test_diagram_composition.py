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


class KeeperGuide(unittest.TestCase):
    def test_guide_files(self):
        g = (SRC / "Guide.tsx").read_text(encoding="utf-8")
        for pose in ("idle", "point", "think", "surprise", "worry", "cheer", "walk"):
            self.assertIn(f"'{pose}'", g)
        self.assertIn('id="GuideSheet"', (SRC / "Root.tsx").read_text(encoding="utf-8"))
        d = (SRC / "Diagram.tsx").read_text(encoding="utf-8")
        self.assertIn("GuideLayer", d)
        self.assertIn("guide?:", d)

    def test_original_character_no_external_assets(self):
        g = (SRC / "Guide.tsx").read_text(encoding="utf-8").lower()
        for bad in ("<img", "staticfile", "http://", "https://", "bucket", "stick"):
            self.assertNotIn(bad, g)
