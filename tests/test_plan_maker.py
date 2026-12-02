import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent))

import library  # noqa: E402
import server  # noqa: E402
from mcp_stdio import handle  # noqa: E402

CASE = "Synthetic: yes\nCase: c1\nCodes: {codes}\nWeeks: {weeks}\nFunction: walks slowly\nGoal: reach the shop\n"


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "cases").mkdir()
        for patch in (mock.patch.object(server, "ROOT", self.root), mock.patch.object(server, "CASES", self.root / "cases")):
            patch.start()
            self.addCleanup(patch.stop)

    def case(self, codes, weeks="12", name="c.txt", body=None):
        (self.root / "cases" / name).write_text(body or CASE.format(codes=codes, weeks=weeks), encoding="utf-8")
        return name

    def page(self, kind):
        return (self.root / "out" / f"c1-{kind}.md").read_text(encoding="utf-8")


class Lookup(unittest.TestCase):
    def test_prefix_and_dots(self):
        self.assertEqual(library.lookup("Z96.651")[0], "Z96.65")
        self.assertEqual(library.lookup("m545")[0], "M54.5")
        self.assertEqual(library.lookup("G90.A")[0], "G90.A")
        self.assertIsNone(library.lookup("X99.9")[0])

    def test_every_library_exercise_has_a_progress_rule(self):
        for name, position, kind, regions, dose in library.EXERCISES.values():
            self.assertIn(kind, library.PROGRESS)
            self.assertIn(position, server.POSITION_ORDER)


class Rehab(Base):
    def test_pots_first_phase_cannot_be_upright(self):
        n = self.case("G90.A")
        r = server.submit_rehab(n, [{"weeks": "6", "exercise_ids": ["sit_to_stand", "recumbent_bike"]}])
        self.assertFalse(r["saved"])
        self.assertFalse((self.root / "out").exists())

    def test_mecfs_blocks_graded_exercise_and_multiple_phases(self):
        n = self.case("G93.32")
        r = server.submit_rehab(n, [{"weeks": "8", "exercise_ids": ["diaphragm_breathing", "short_walk"]}])
        self.assertFalse(r["saved"])
        with self.assertRaises(ValueError):
            server.submit_rehab(n, [{"weeks": "4", "exercise_ids": ["relaxation", "diaphragm_breathing"]}] * 2)
        ok = server.submit_rehab(n, [{"weeks": "8", "exercise_ids": ["relaxation", "diaphragm_breathing"]}])
        self.assertTrue(ok["saved"])

    def test_rules_combine_most_restrictive_wins(self):
        r = server.read_case(self.case("Z96.651, G93.32"))
        self.assertTrue({e["kind"] for e in r["allowed_exercises"]} <= {"breathing", "relax"})

    def test_weeks_over_budget_writes_nothing(self):
        n = self.case("M54.50", weeks="4")
        with self.assertRaises(ValueError):
            server.submit_rehab(n, [{"weeks": "3", "exercise_ids": ["pelvic_tilt", "bridge"]},
                                    {"weeks": "3", "exercise_ids": ["sit_to_stand", "short_walk"]}])
        self.assertFalse((self.root / "out").exists())

    def test_unknown_exercise_id_and_wrong_body_area(self):
        n = self.case("M75.10")
        r = server.submit_rehab(n, [{"weeks": "4", "exercise_ids": ["made_up", "quad_set"]}])
        self.assertEqual({x["exercise"] for x in r["rejected"]}, {"made_up", "quad_set"})

    def test_unmatched_code_is_listed_and_no_match_refuses(self):
        n = self.case("M75.10, X99.9")
        self.assertEqual(server.read_case(n)["codes_not_in_table"], ["X99.9"])
        with self.assertRaises(ValueError):
            server.submit_rehab(self.case("X99.9", name="d.txt"), [{"weeks": "4", "exercise_ids": ["bridge", "quad_set"]}])

    def test_real_looking_case_is_refused(self):
        n = self.case("", body="Case: c1\nCodes: M54.50\nWeeks: 6\n")
        with self.assertRaises(ValueError):
            server.read_case(n)

    def test_pages_only_contain_library_text_and_case_lines(self):
        n = self.case("Z96.651, G90.A")
        server.submit_rehab(n, [{"weeks": "12", "exercise_ids": ["ankle_pumps", "quad_set", "recumbent_bike"]}])
        text = self.page("clinician") + self.page("patient")
        self.assertIn("DRAFT. Not advice", text)
        self.assertIn("Calf pain or swelling", text)
        self.assertIn("Walks slowly".lower(), text.lower())

    def test_case_text_cannot_inject_links_or_html(self):
        body = CASE.format(codes="M54.50", weeks="6").replace("reach the shop", "![x](http://e.com/t.png) <b>hi</b> [a](http://e.com)")
        n = self.case("", body=body)
        server.submit_rehab(n, [{"weeks": "6", "exercise_ids": ["pelvic_tilt", "bridge"]}])
        text = self.page("patient") + self.page("clinician")
        import re
        self.assertIsNone(re.search(r"(?<!\\)\]\(", text))  # no unescaped link or image syntax
        self.assertIsNone(re.search(r"(?<!\\)!\[", text))
        self.assertNotIn("<b>", text)

    def test_path_names_are_refused(self):
        with self.assertRaises(ValueError):
            server.read_case("../secret.txt")


LESSON = dict(subject="Science", topic="Photosynthesis", grade="Grade 7", minutes="45", objectives=["Explain it"],
              activities=[{"name": "Hook", "minutes": "5", "description": "Plants"},
                          {"name": "Teach", "minutes": "15", "description": "Inputs and outputs"},
                          {"name": "Pairs", "minutes": "20", "description": "Predict"},
                          {"name": "Exit", "minutes": "5", "description": "Three questions"}],
              check="Exit ticket", support="Word bank", stretch="Design a test")


class Lesson(Base):
    def test_good_lesson_is_saved_and_labelled(self):
        r = server.submit_lesson(**LESSON)
        text = (self.root / "out" / r["file"]).read_text(encoding="utf-8")
        self.assertIn("DRAFT. Not advice", text)
        self.assertEqual(r["minutes_checked"], 45)

    def test_minutes_must_add_up(self):
        bad = dict(LESSON, activities=LESSON["activities"][:3])
        with self.assertRaises(ValueError):
            server.submit_lesson(**bad)
        self.assertFalse((self.root / "out").exists())

    def test_one_activity_cannot_eat_the_lesson(self):
        bad = dict(LESSON, activities=[{"name": "a", "minutes": "40", "description": "d"}, {"name": "b", "minutes": "5", "description": "d"}])
        with self.assertRaises(ValueError):
            server.submit_lesson(**bad)

    def test_empty_support_is_refused(self):
        with self.assertRaises(ValueError):
            server.submit_lesson(**dict(LESSON, support="  "))


class Protocol(Base):
    def test_tool_call_over_mcp_and_bad_shape_explained(self):
        reply = handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                        "params": {"name": "submit_rehab", "arguments": {"name": "c.txt", "phases": "nope"}}}, "plan-maker", server.TOOLS)
        self.assertTrue(reply["result"]["isError"])
        self.assertIn("Send exactly this shape", reply["result"]["content"][0]["text"])


if __name__ == "__main__":
    unittest.main()
