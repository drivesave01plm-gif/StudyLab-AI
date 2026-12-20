import json
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class ExamCatalogTests(unittest.TestCase):
    def test_removed_exam_and_report_are_not_catalogued(self):
        catalog_path = PROJECT_ROOT / "data" / "community-catalog.json"
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        self.assertEqual(catalog["sets"], [])
        self.assertEqual(catalog["reports"], [])

        exam_root = PROJECT_ROOT / "data" / "exams"
        sample_exam_paths = [
            path
            for path in exam_root.rglob("*.json")
            if path.stem.lower().startswith(("test-", "sample-", "demo-"))
        ]
        self.assertEqual(sample_exam_paths, [])


if __name__ == "__main__":
    unittest.main()
