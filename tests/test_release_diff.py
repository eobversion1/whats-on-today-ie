"""Inject known release faults without contacting providers or publishing fixtures."""
from unittest import TestCase
from scripts.release_diff import changes, performance, review_errors


class ReleaseComparison(TestCase):
    def test_equal_counts_can_hide_a_lost_special(self):
        before = {"overview": ["Callan", "Late Late", "Big Heat"]}
        after = {"overview": ["Late Late", "Late Late", "Big Heat"]}
        self.assertEqual(changes(before, before), [])
        delta = changes(before, after)
        self.assertEqual([r["action"] for r in delta], ["lost", "multiplicity"])
        self.assertEqual(delta[1]["after"], [1, 2])

    def test_reorder_and_omission(self):
        before = {"timeline": ["One Show", "Fair City"], "magazine": ["One Show"]}
        after = {"timeline": ["Fair City", "One Show"], "magazine": []}
        self.assertEqual([r["action"] for r in changes(before, after)], ["lost","moved","moved"])
        with self.assertRaises(ValueError):
            changes(before, {})

    def test_scope_and_nonwaivable_failures(self):
        report = dict(readers=["old", "new"], editorial=[dict(surface="today/lead")], visual=[390], failures=[])
        self.assertEqual(len(review_errors(report, {})), 2)
        approved = {kind: dict(key=value, reason="intentional") for kind,value in report["reviewKeys"].items()}
        self.assertEqual(review_errors(report, approved), [])
        report["failures"].append("overflow")
        self.assertEqual(review_errors(report, approved), ["overflow"])
        report["visual"].append(320)
        self.assertEqual(len(review_errors(report, approved)), 2)
        report["readers"][1] = "another"
        self.assertEqual(len(review_errors(report, approved)), 3)

    def test_disappearing_original_cannot_be_waived(self):
        diff = changes({"today/all": ["original"]}, {"today/all": []})
        report = dict(readers=["old", "new"], editorial=diff, visual=[], failures=[])
        review_errors(report, {})
        reviewed = {"editorial": dict(key=report["reviewKeys"]["editorial"], reason="change")}
        self.assertIn("Original listing lost", review_errors(report, reviewed)[0])

    def test_speed_noise_and_sustained_regression(self):
        self.assertFalse(performance([100]*3, [150, 100, 2000])["regression"])
        self.assertTrue(performance([500]*3, [900, 1100, 500])["regression"])
        with self.assertRaises(ValueError):
            performance([], [100]*3)

    def test_reverse_patch_restores_code_without_replacing_current_data(self):
        from pathlib import Path
        import subprocess
        import tempfile
        from scripts.prepare_rollback import prepare
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            def git(*args):
                return subprocess.check_output(["git", "-c", "user.name=Fixture",
                        "-c", "user.email=fixture@example.invalid", *args], cwd=root)
            git("init", "--quiet")
            (root / "site/data").mkdir(parents=True)
            for version in ("prior","new"):
                (root / "site/app.js").write_text(version)
                (root / "site/data/schedule.json").write_text(version)
                git("add", "site")
                git("commit", "-qm", version)
            base = git("rev-parse", "HEAD^").decode().strip()
            prepare(base, root / "proof", root)
            patch = (root / "proof/rollback.patch").read_text()
            self.assertIn("site/app.js", patch)
            self.assertNotIn("schedule.json", patch)
            self.assertEqual(git("diff", "--cached"), b"")
            self.assertEqual((root / "site/app.js").read_text(), "new")
