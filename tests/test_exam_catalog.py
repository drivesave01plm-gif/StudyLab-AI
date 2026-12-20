import json
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class ExamCatalogTests(unittest.TestCase):
    def test_test_exam_sets_are_catalogued_and_have_valid_answers(self):
        catalog_path = PROJECT_ROOT / "data" / "community-catalog.json"
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        self.assertEqual(len(catalog["sets"]), 3)

        exam_root = (PROJECT_ROOT / "data" / "exams").resolve()
        seen_ids = set()
        subjects = set()
        for catalog_set in catalog["sets"]:
            self.assertTrue(catalog_set["id"].startswith("TEST-"))
            self.assertNotIn(catalog_set["id"], seen_ids)
            seen_ids.add(catalog_set["id"])
            subjects.add(catalog_set["subject"])

            exam_path = (PROJECT_ROOT / catalog_set["file"]).resolve()
            self.assertIn(exam_root, exam_path.parents)
            exam = json.loads(exam_path.read_text(encoding="utf-8"))
            self.assertEqual(exam["id"], catalog_set["id"])
            self.assertEqual(exam["subject"], catalog_set["subject"])
            self.assertEqual(len(exam["questions"]), 5)

            question_ids = set()
            for question in exam["questions"]:
                self.assertNotIn(question["id"], question_ids)
                question_ids.add(question["id"])
                self.assertEqual(question["type"], "abcd")
                self.assertEqual(len(question["options"]), 4)
                self.assertIsInstance(question["answerIndex"], int)
                self.assertGreaterEqual(question["answerIndex"], 0)
                self.assertLess(question["answerIndex"], len(question["options"]))
                self.assertEqual(question["verifiedAnswer"], question["answerIndex"])
        self.assertEqual(subjects, {"toan", "vat-ly", "tieng-anh"})


if __name__ == "__main__":
    unittest.main()
