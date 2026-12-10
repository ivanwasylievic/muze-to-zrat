"""Run with python3 tests/test_data_methodology.py; synthetic data only."""
import re
import sqlite3
import unittest
from pathlib import Path

DOC = Path(__file__).resolve().parents[1] / "docs" / "DATA_METHODOLOGY.md"
SQL = re.search(r"```sql\n(.*?)\n```", DOC.read_text(encoding="utf-8"), re.S).group(1)


class ExportGate(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript(SQL)
        self.today, self.yesterday, self.tomorrow = self.db.execute(
            "SELECT date('now'), date('now','-1 day'), date('now','+1 day')"
        ).fetchone()
        self.db.executescript("""
            INSERT INTO species VALUES ('s1','Synthetic one','s1','s1'),
                                       ('s2','Synthetic two','s2','s2');
            INSERT INTO item (item_id,item_type,name_cs,name_en)
              VALUES ('i','food','syntetické','synthetic');
            INSERT INTO item_form VALUES ('f1','i','p1','raw','oral'),
              ('f2','i','p1','cooked','oral'), ('f3','i','p1','raw','other');
        """)

    def publishable(self):
        return [r[0] for r in self.db.execute(
            "SELECT assessment_id FROM v_publishable ORDER BY assessment_id"
        )]

    def review(self, review_id="r", decision="approve", when=None, role="veterinary"):
        self.db.execute(
            "INSERT INTO review VALUES (?,'a',?,'Synthetic reviewer','Test only',?,?,NULL)",
            (review_id, role, decision, when or self.today),
        )

    def assessment(self, verdict="unsafe", both=True, due=None, decision="approve",
                   when=None, state="vet_approved"):
        self.db.execute("""
            INSERT INTO assessment
              (assessment_id,species_id,form_id,verdict,unknown_reason,workflow_state,review_due)
            VALUES ('a','s1','f1',?,?,?,?)
        """, (verdict, "insufficient" if verdict == "unknown" else None,
              state, self.tomorrow if due is None else due))
        self.db.execute("INSERT INTO assessment_text VALUES ('a','cs','Test','Podmínka')")
        if both:
            self.db.execute("INSERT INTO assessment_text VALUES ('a','en','Test','Condition')")
        if decision:
            self.review(decision=decision, when=when)

    def support(self, cid="c1", source="src1", group="g1", species="s1", form="f1",
                access="full_text", verified="Fixture", relation="supports"):
        self.db.execute("""
            INSERT OR IGNORE INTO source (source_id,source_type,title,url)
            VALUES (?,'other','Synthetic fixture','https://example.invalid')
        """, (source,))
        self.db.execute("""
            INSERT INTO claim
              (claim_id,source_id,species_tested,item_tested,matched_species_id,
               matched_form_id,evidence_group,summary,locator,evidence_kind,access_level,
               date_accessed,verified_by)
            VALUES (?,?,'Recorded species','Recorded form',?,?,?,'Summary','Section',
                    'experimental',?,?,?)
        """, (cid, source, species, form, group, access, self.today, verified))
        self.db.execute("INSERT INTO assessment_claim VALUES ('a',?,?)", (cid, relation))

    def test_defaults_create_unknown_draft(self):
        self.db.execute(
            "INSERT INTO assessment (assessment_id,species_id,form_id) VALUES ('a','s1','f1')"
        )
        self.assertEqual(self.db.execute(
            "SELECT verdict,unknown_reason,workflow_state FROM assessment"
        ).fetchone(), ("unknown", "not_researched", "draft"))
        self.assertEqual(self.publishable(), [])

    def test_invalid_id_and_foreign_key(self):
        for sid, fid in ((None, "f1"), ("a", "missing")):
            with self.subTest(sid=sid, fid=fid), self.assertRaises(sqlite3.IntegrityError):
                self.db.execute(
                    "INSERT INTO assessment (assessment_id,species_id,form_id) VALUES (?,'s1',?)",
                    (sid, fid),
                )

    def test_invalid_version_and_date(self):
        for version, due in ((0, self.today), (1.5, self.today), (1, "2026-02-31")):
            with self.subTest(version=version, due=due), self.assertRaises(sqlite3.IntegrityError):
                self.db.execute("""INSERT INTO assessment
                    (assessment_id,species_id,form_id,version,review_due)
                    VALUES ('a','s1','f1',?,?)""", (version, due))

    def test_warning_only_with_unknown(self):
        self.assessment()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE assessment SET cross_species_warning=1")

    def test_unknown_does_not_require_support(self):
        self.assessment(verdict="unknown")
        self.db.execute("UPDATE assessment SET cross_species_warning=1")
        self.assertEqual(self.publishable(), ["a"])

    def test_exact_verified_source_required(self):
        self.assessment()
        for idx, kwargs in enumerate((
            {"species": "s2"}, {"form": "f2"}, {"form": "f3"}, {"form": None},
            {"access": "abstract"}, {"verified": None}, {"relation": "context"},
        )):
            with self.subTest(kwargs=kwargs):
                self.support(cid="m" + str(idx), **kwargs)
                self.assertEqual(self.publishable(), [])
        self.support()
        self.assertEqual(self.publishable(), ["a"])

    def test_green_requires_two_independent_groups_and_sources(self):
        self.assessment(verdict="safe_conditional")
        self.support()
        self.assertEqual(self.publishable(), [])
        self.support(cid="c2", source="src2", group="g1")
        self.assertEqual(self.publishable(), [])
        self.support(cid="c3", source="src3", group="g2", species="s2")
        self.assertEqual(self.publishable(), [])
        self.support(cid="c4", source="src4", group="g3")
        self.assertEqual(self.publishable(), ["a"])

    def test_green_one_source_cannot_fill_two_groups(self):
        self.assessment(verdict="safe_conditional")
        self.support()
        self.support(cid="c2", group="g2")
        self.assertEqual(self.publishable(), [])

    def setup_green(self):
        self.assessment(verdict="safe_conditional")
        self.support()
        self.support(cid="c2", source="src2", group="g2")
        self.assertEqual(self.publishable(), ["a"])

    def test_green_blocked_by_conflicting_claim(self):
        self.setup_green()
        self.support(cid="c3", relation="contradicts")
        self.assertEqual(self.publishable(), [])

    def test_green_blocked_by_open_evidence_gap(self):
        self.setup_green()
        self.db.execute("INSERT INTO evidence_gap VALUES ('g','a','Synthetic gap',0)")
        self.assertEqual(self.publishable(), [])
        self.db.execute("UPDATE evidence_gap SET resolved=1")
        self.assertEqual(self.publishable(), ["a"])

    def test_green_requires_bilingual_conditions(self):
        self.setup_green()
        self.db.execute("UPDATE assessment_text SET restrictions=' ' WHERE lang='en'")
        self.assertEqual(self.publishable(), [])

    def test_requires_both_languages(self):
        self.assessment(both=False)
        self.support()
        self.assertEqual(self.publishable(), [])

    def test_requires_actual_veterinary_decision(self):
        self.assessment(decision=None)
        self.support()
        self.review(role="source_check")
        self.assertEqual(self.publishable(), [])

    def test_blank_veterinary_qualification_is_rejected(self):
        self.assessment(decision=None)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "INSERT INTO review VALUES ('r','a','veterinary','Fixture',' ',"
                "'approve',?,NULL)", (self.today,)
            )

    def test_newest_rejection_or_return_wins(self):
        for decision in ("reject", "return"):
            with self.subTest(decision=decision):
                self.db.execute("SAVEPOINT scenario")
                self.assessment(when=self.yesterday)
                self.support()
                self.assertEqual(self.publishable(), ["a"])
                self.review(review_id="r2", decision=decision)
                self.assertEqual(self.publishable(), [])
                self.db.execute("ROLLBACK TO scenario")
                self.db.execute("RELEASE scenario")

    def test_same_day_disagreement_blocks(self):
        self.assessment()
        self.support()
        self.review(review_id="r2", decision="return")
        self.assertEqual(self.publishable(), [])

    def test_future_review_blocks(self):
        self.assessment(when=self.tomorrow)
        self.support()
        self.assertEqual(self.publishable(), [])

    def test_review_due_required_and_inclusive(self):
        self.assessment(due=self.today)
        self.support()
        self.assertEqual(self.publishable(), ["a"])
        self.db.execute("UPDATE assessment SET review_due=?", (self.yesterday,))
        self.assertEqual(self.publishable(), [])
        self.db.execute("UPDATE assessment SET review_due=NULL")
        self.assertEqual(self.publishable(), [])

    def test_newer_draft_or_withdrawal_does_not_fall_back(self):
        self.assessment()
        self.support()
        self.assertEqual(self.publishable(), ["a"])
        self.db.execute("""INSERT INTO assessment
            (assessment_id,species_id,form_id,version) VALUES ('b','s1','f1',2)""")
        self.assertEqual(self.publishable(), [])
        self.db.execute("UPDATE assessment SET workflow_state='withdrawn' WHERE assessment_id='b'")
        self.assertEqual(self.publishable(), [])

    def test_draft_never_exported_even_if_review_rows_exist(self):
        self.assessment(state="draft")
        self.support()
        self.assertEqual(self.publishable(), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
