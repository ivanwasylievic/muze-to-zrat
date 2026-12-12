"""Run with python3 tests/test_data_methodology.py; synthetic data only."""
import itertools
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
            INSERT INTO item_form VALUES ('other-item-form','i','p2','raw','oral');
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
                access="full_text", verified="Fixture", relation="supports",
                finding=None, source_type="peer_reviewed"):
        if finding is None:
            verdict = self.db.execute(
                "SELECT verdict FROM assessment WHERE assessment_id='a'").fetchone()[0]
            finding = {"unsafe": "serious_harm", "caution": "conditional_risk"}.get(verdict, "suitable")
        if not self.db.execute("SELECT 1 FROM source WHERE source_id=?", (source,)).fetchone():
            self.source(source, source_type=source_type)
        if group is not None:
            self.family(group)
        self.db.execute("""
            INSERT INTO claim
              (claim_id,source_id,species_tested,item_tested,matched_species_id,
               matched_form_id,evidence_group,finding,summary,locator,evidence_kind,access_level,
               date_accessed,verified_by)
            VALUES (?,?,'Recorded species','Recorded form',?,?,?,?,'Summary','Section',
                    'experimental',?,?,?)
        """, (cid, source, species, form, group, finding, access, self.today, verified))
        if relation:
            self.db.execute("INSERT INTO assessment_claim VALUES ('a',?,?)", (cid, relation))

    def source(self, source_id, source_type="peer_reviewed", url="auto", doi=None):
        if url == "auto":
            url = f"https://example.invalid/{source_id}"
        self.db.execute(
            "INSERT INTO source (source_id,source_type,title,url,doi) "
            "VALUES (?,?,'Synthetic fixture',?,?)", (source_id, source_type, url, doi))

    def family(self, family_id):
        """Založí rodinu s vlastním primárním pramenem, pokud ještě není."""
        if not self.db.execute(
                "SELECT 1 FROM evidence_family WHERE family_id=?", (family_id,)).fetchone():
            primary = f"primary-{family_id}"
            self.source(primary)
            self.db.execute("INSERT INTO evidence_family VALUES (?,?,'Synthetic data set')",
                            (family_id, primary))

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
        self.setup_green()
        self.db.execute("""INSERT INTO assessment
            (assessment_id,species_id,form_id,version) VALUES ('b','s1','f1',2)""")
        self.assertEqual(self.publishable(), [])
        self.db.execute("UPDATE assessment SET workflow_state='withdrawn' WHERE assessment_id='b'")
        self.assertEqual(self.publishable(), [])

    def test_draft_never_exported_even_if_review_rows_exist(self):
        self.assessment(state="draft")
        self.support()
        self.assertEqual(self.publishable(), [])

    # ---- 0.3: E3
    def test_unlinked_verified_serious_harm_blocks_green(self):
        for access in ("full_text", "abstract"):
            with self.subTest(access=access):
                self.db.execute("SAVEPOINT scenario")
                self.setup_green()
                self.support(cid="h", source="harm", group=None, relation=None,
                             finding="serious_harm", access=access)
                self.assertEqual(self.publishable(), [])
                self.db.execute("ROLLBACK TO scenario")
                self.db.execute("RELEASE scenario")

    def test_harm_is_not_transferred_or_guessed(self):
        self.setup_green()
        for idx, kwargs in enumerate((
            {"species": "s2"}, {"form": "f2"}, {"form": "f3"}, {"form": "other-item-form"},
            {"verified": None}, {"finding": "inconclusive"},
            {"finding": "conditional_risk", "species": "s2"}, {"finding": "conditional_risk", "form": "f2"},
            {"finding": "conditional_risk", "form": "f3"}, {"finding": "conditional_risk", "verified": None},
        )):
            with self.subTest(kwargs=kwargs):
                args = {"finding": "serious_harm", **kwargs}
                self.support(cid=f"h{idx}", source=f"harm{idx}", group=None, relation=None, **args)
                self.assertEqual(self.publishable(), ["a"])

    def test_finding_is_mandatory(self):
        self.source("src")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("""INSERT INTO claim (claim_id,source_id,species_tested,item_tested,
                summary,locator,evidence_kind,access_level,date_accessed)
                VALUES ('c','src','x','x','x','x','review','full_text',?)""", (self.today,))

    # ---- 0.3: I1-I3
    def assert_refused(self, fn, *args, **kwargs):
        with self.assertRaises(sqlite3.IntegrityError):
            fn(*args, **kwargs)

    def test_duplicate_or_non_canonical_url_and_doi(self):
        self.source("one", url="https://example.invalid/paper", doi="10.0000/synthetic")
        for idx, url in enumerate((
            "https://example.invalid/paper", "http://example.invalid/paper/",
            "https://www.EXAMPLE.invalid/Paper", "https://example.invalid/paper#abstract",
            " https://example.invalid/other", "https://doi.org/10.0000/synthetic",
        )):
            with self.subTest(url=url):
                self.assert_refused(self.source, f"u{idx}", url=url)
        for idx, doi in enumerate((
            "10.0000/synthetic", "10.0000/SYNTHETIC", " 10.0000/synthetic",
            "doi:10.0000/synthetic", "https://doi.org/10.0000/synthetic",
        )):
            with self.subTest(doi=doi):
                self.assert_refused(self.source, f"d{idx}", url=None, doi=doi)

    def test_ordinary_urls_and_dois_are_accepted(self):
        """Kontrola proti příliš přísnému pravidlu (písmena t, r, n; tabulátor)."""
        self.source("ok1", url="https://example.invalid/transport/nutrition", doi="10.0000/trn.1")
        self.source("ok2", url="https://example.invalid/transport/other", doi="10.0000/trn.2")
        self.assert_refused(self.source, "bad", url="https://example.invalid/a\tb")

    def test_family_identity(self):
        self.family("g1")
        self.source("another")
        for family_id in ("G1", "g1 ", " g1", "g 1", ""):
            with self.subTest(family_id=family_id):
                self.assert_refused(self.db.execute,
                    "INSERT INTO evidence_family VALUES (?,'another','x')", (family_id,))
        # stejný primární pramen nesmí založit druhou rodinu
        self.assert_refused(self.db.execute,
            "INSERT INTO evidence_family VALUES ('g2','primary-g1','x')")

    def test_claim_cannot_use_unregistered_family_spelling(self):
        self.assessment(verdict="safe_conditional")
        self.support()
        self.source("src2")
        for spelling in ("G1", "g1 ", "unknown"):
            with self.subTest(spelling=spelling):
                self.assert_refused(self.db.execute, """INSERT INTO claim
                    (claim_id,source_id,species_tested,item_tested,evidence_group,finding,summary,
                     locator,evidence_kind,access_level,date_accessed)
                    VALUES ('x','src2','x','x',?,'suitable','x','x','review','full_text',?)""",
                    (spelling, self.today))

    def test_type_other_never_supports(self):
        for verdict in ("safe_conditional", "unsafe"):
            with self.subTest(verdict=verdict):
                self.db.execute("SAVEPOINT scenario")
                self.assessment(verdict=verdict)
                self.support(source_type="other")
                self.support(cid="c2", source="src2", group="g2", source_type="other")
                self.assertEqual(self.publishable(), [])
                self.db.execute("ROLLBACK TO scenario")
                self.db.execute("RELEASE scenario")

    def test_positive_control_two_distinct_sources_and_families(self):
        self.assessment(verdict="safe_conditional")
        self.support(source="study-a", group="family-a")
        self.support(cid="c2", source="study-b", group="family-b")
        self.assertEqual(self.publishable(), ["a"])

    # ---- 0.3: V1-V2
    def test_backdated_rejection_or_return_blocks_and_cannot_be_reapproved(self):
        for decision in ("reject", "return"):
            with self.subTest(decision=decision):
                self.db.execute("SAVEPOINT scenario")
                self.assessment()
                self.support()
                self.assertEqual(self.publishable(), ["a"])
                self.review(review_id="r2", decision=decision, when=self.yesterday)
                self.assertEqual(self.publishable(), [])
                self.review(review_id="r3")
                self.assertEqual(self.publishable(), [])
                self.db.execute("ROLLBACK TO scenario")
                self.db.execute("RELEASE scenario")

    # ---- 0.3: R1
    def version(self, aid, number, verdict="unsafe", state="draft", approve=False, when=None):
        """Další verze téhož druhu a formy; volitelně úplná a veterinárně schválená."""
        self.db.execute("""INSERT INTO assessment
            (assessment_id,species_id,form_id,version,verdict,unknown_reason,workflow_state,review_due)
            VALUES (?,'s1','f1',?,?,?,?,?)""",
            (aid, number, verdict, "insufficient" if verdict == "unknown" else None,
             state, self.tomorrow))
        for lang in ("cs", "en"):
            self.db.execute("INSERT INTO assessment_text VALUES (?,?,'Test','Podmínka')", (aid, lang))
        if verdict in ("unsafe", "caution"):
            self.db.execute("INSERT INTO assessment_claim VALUES (?,'c1','supports')", (aid,))
        if approve:
            self.db.execute(
                "INSERT INTO review VALUES (?,?,'veterinary','Synthetic reviewer','Test only',"
                "'approve',?,NULL)", (f"r-{aid}", aid, when or self.today))

    def red(self):
        self.assessment()
        self.support()
        self.assertEqual(self.publishable(), ["a"])

    def test_draft_does_not_hide_valid_red_warning(self):
        self.red()
        self.version("b", 2, verdict="unknown")
        for state in ("draft", "source_checked", "withdrawn", "rejected"):
            with self.subTest(state=state):
                self.db.execute(
                    "UPDATE assessment SET workflow_state=? WHERE assessment_id='b'", (state,))
                self.assertEqual(self.publishable(), ["a"])

    def test_draft_with_review_row_or_future_approval_does_not_replace(self):
        self.red()
        self.version("b", 2, approve=True)  # stav stále draft
        self.version("c", 3, state="vet_approved", approve=True, when=self.tomorrow)
        self.assertEqual(self.publishable(), ["a"])

    def test_properly_approved_replacement(self):
        self.red()
        self.version("b", 2, state="vet_approved", approve=True)
        self.assertEqual(self.publishable(), ["b"])

    def test_withdrawn_rejected_or_expired_red_is_not_a_verdict(self):
        for sql in ("UPDATE assessment SET workflow_state='withdrawn' WHERE assessment_id='a'",
                    "UPDATE assessment SET workflow_state='rejected' WHERE assessment_id='a'",
                    "UPDATE assessment SET review_due=date('now','-1 day') WHERE assessment_id='a'",
                    "INSERT INTO review VALUES ('x','a','veterinary','F','Test','reject',"
                    "date('now'),NULL)"):
            with self.subTest(sql=sql):
                self.db.execute("SAVEPOINT scenario")
                self.red()
                self.version("b", 2, verdict="unknown")
                self.db.execute(sql)
                self.assertEqual(self.publishable(), [])
                self.db.execute("ROLLBACK TO scenario")
                self.db.execute("RELEASE scenario")

    def test_old_green_never_returns(self):
        self.setup_green()
        self.version("b", 2, state="vet_approved", approve=True)  # červená náhrada
        self.db.execute("UPDATE assessment SET workflow_state='withdrawn' WHERE assessment_id='b'")
        self.assertNotIn("a", self.publishable())

    # ---- 0.4: zachování varování
    def warning(self, verdict="unsafe", finding=None):
        self.assessment(verdict=verdict)
        self.support(finding=finding)
        self.assertEqual(self.publishable(), ["a"])

    def scenario(self):
        """Vrátí databázi do čistého stavu i po selhání dílčího testu."""
        class Scenario:
            def __enter__(_):
                self.db.execute("SAVEPOINT scenario")
            def __exit__(_, *exc):
                self.db.execute("ROLLBACK TO scenario")
                self.db.execute("RELEASE scenario")
        return Scenario()

    def release(self, assessment_id, release_id="rel1"):
        self.db.execute("INSERT OR IGNORE INTO content_release VALUES (?,?,'Synthetic owner')",
                        (release_id, self.today))
        self.db.execute("INSERT INTO content_release_item VALUES (?,?)", (release_id, assessment_id))

    def attention(self):
        return [r[0] for r in self.db.execute("SELECT reason FROM v_needs_attention")]

    def decide(self, aid, decision):
        self.db.execute("INSERT INTO review VALUES (?,?,'veterinary','Synthetic reviewer',"
                        "'Test only',?,?,NULL)", (f"{decision}-{aid}", aid, decision, self.today))

    def test_newer_draft_keeps_red_and_amber(self):
        for verdict in ("unsafe", "caution"):
            with self.subTest(verdict=verdict), self.scenario():
                self.warning(verdict)
                self.version("b", 2, verdict="unknown")
                self.assertEqual(self.publishable(), ["a"])

    def test_apparently_approved_but_incomplete_version_keeps_warning(self):
        for verdict in ("unsafe", "caution"):
            for breakage in (
                "DELETE FROM assessment_text WHERE assessment_id='b' AND lang='en'",
                "DELETE FROM assessment_claim WHERE assessment_id='b'",
                "UPDATE assessment SET review_due=NULL WHERE assessment_id='b'",
                "UPDATE assessment SET review_due=date('now','-1 day') WHERE assessment_id='b'",
            ):
                with self.subTest(verdict=verdict, breakage=breakage), self.scenario():
                    self.warning(verdict)
                    self.version("b", 2, verdict=verdict, state="vet_approved", approve=True)
                    self.assertEqual(self.publishable(), ["b"])
                    self.db.execute(breakage)
                    self.assertEqual(self.publishable(), ["a"])
                    self.assertEqual(self.attention(), ["warning_kept_over_approved_newer"])

    def test_later_return_or_reject_of_unreleased_version_keeps_warning(self):
        for verdict in ("unsafe", "caution"):
            for decision in ("return", "reject"):
                with self.subTest(verdict=verdict, decision=decision), self.scenario():
                    self.warning(verdict)
                    self.version("b", 2, verdict=verdict, state="vet_approved", approve=True)
                    self.decide("b", decision)
                    self.assertEqual(self.publishable(), ["a"])

    def test_publishable_replacement_gives_exactly_one_record(self):
        for old, new in (("unsafe", "unsafe"), ("unsafe", "caution"), ("caution", "unsafe")):
            with self.subTest(old=old, new=new), self.scenario():
                self.warning(old)
                self.version("b", 2, verdict=new, state="vet_approved", approve=True)
                self.assertEqual(self.publishable(), ["b"])

    def test_released_replacement_never_revives_older_warning(self):
        for verdict in ("unsafe", "caution"):
            for invalidate in (
                "UPDATE assessment SET workflow_state='withdrawn' WHERE assessment_id='b'",
                "UPDATE assessment SET review_due=date('now','-1 day') WHERE assessment_id='b'",
                None,  # pozdější reject
            ):
                with self.subTest(verdict=verdict, invalidate=invalidate), self.scenario():
                    self.warning(verdict)
                    self.release("a")
                    self.version("b", 2, verdict=verdict, state="vet_approved", approve=True)
                    self.release("b", "rel2")
                    if invalidate:
                        self.db.execute(invalidate)
                    else:
                        self.decide("b", "reject")
                    self.assertEqual(self.publishable(), [])
                    self.assertEqual(self.attention(), ["released_before_but_nothing_publishable"])

    def test_release_history_accepts_only_publishable_and_is_immutable(self):
        self.warning()
        self.version("b", 2)
        with self.assertRaises(sqlite3.IntegrityError):
            self.release("b")
        self.release("a")
        for sql in ("DELETE FROM content_release_item",
                    "UPDATE content_release_item SET assessment_id='b'"):
            with self.subTest(sql=sql), self.assertRaises(sqlite3.IntegrityError):
                self.db.execute(sql)

    def test_invalidated_original_warning_is_not_returned(self):
        for verdict in ("unsafe", "caution"):
            for action in ("return", "reject", "withdrawn", "expired"):
                with self.subTest(verdict=verdict, action=action), self.scenario():
                    self.warning(verdict)
                    self.version("b", 2, verdict="unknown")
                    if action == "withdrawn":
                        self.db.execute("UPDATE assessment SET workflow_state='withdrawn' "
                                        "WHERE assessment_id='a'")
                    elif action == "expired":
                        self.db.execute("UPDATE assessment SET review_due=date('now','-1 day') "
                                        "WHERE assessment_id='a'")
                    else:
                        self.decide("a", action)
                    self.assertEqual(self.publishable(), [])

    def test_old_green_stays_hidden_behind_newer_warning(self):
        self.setup_green()
        self.version("b", 2, state="vet_approved", approve=True)
        self.decide("b", "reject")
        self.assertEqual(self.publishable(), [])

    def test_unlinked_conditional_risk_blocks_green_only(self):
        self.setup_green()
        self.support(cid="h", source="risk", group=None, relation=None, finding="conditional_risk")
        self.assertEqual(self.publishable(), [])  # žádný automatický oranžový záznam

    def test_all_combinations_of_three_versions(self):
        """Nejvýše jeden záznam; zelená jen z nejnovější verze; varování nezmizí kvůli konceptu."""
        self.setup_green()
        self.support(cid="red", source="harm-src", group=None, relation=None,
                     finding="serious_harm", verified=None)
        verdicts = ("safe_conditional", "unsafe", "caution", "unknown")
        states = ("draft", "approved", "returned", "withdrawn")
        choices = [(v, s) for v in verdicts for s in states]
        self.db.execute("DELETE FROM review")
        self.db.execute("DELETE FROM assessment_claim")
        self.db.execute("DELETE FROM assessment_text")
        self.db.execute("DELETE FROM assessment")
        self.db.execute("UPDATE claim SET verified_by=NULL WHERE claim_id='red'")
        for combo in itertools.product(choices, repeat=3):
            with self.scenario():
                for number, (verdict, state) in enumerate(combo, 1):
                    aid = f"v{number}"
                    self.version(aid, number, verdict=verdict,
                                 state="draft" if state == "draft" else
                                       "withdrawn" if state == "withdrawn" else "vet_approved",
                                 approve=state != "draft")
                    if verdict == "safe_conditional":
                        for cid in ("c1", "c2"):
                            self.db.execute("INSERT INTO assessment_claim VALUES (?,?,'supports')",
                                            (aid, cid))
                    if state == "returned":
                        self.decide(aid, "return")
                got = self.publishable()
                self.assertLessEqual(len(got), 1, combo)
                eligible_warnings = [f"v{n}" for n, (v, s) in enumerate(combo, 1)
                                     if s == "approved" and v in ("unsafe", "caution")]
                if got and combo[int(got[0][1]) - 1][0] == "safe_conditional":
                    self.assertEqual(got, ["v3"], combo)
                if eligible_warnings:
                    self.assertTrue(got, combo)
                    self.assertNotEqual(combo[int(got[0][1]) - 1][0], "unknown", combo)
                    self.assertNotEqual(combo[int(got[0][1]) - 1][0], "safe_conditional", combo)
                    self.assertGreaterEqual(got[0], eligible_warnings[-1], combo)
                for aid in got:
                    self.assertEqual(combo[int(aid[1]) - 1][1], "approved", combo)


    # ---- T006: šedá nesmí potlačit platné varování ani zakrýt ověřenou závažnou újmu ----

    def grey(self, aid="b", number=2, **kwargs):
        self.version(aid, number, verdict="unknown", state="vet_approved", approve=True, **kwargs)

    # Červená s ověřenou strukturovanou újmou sama blokuje šedou (viz dále); pro izolaci
    # výběrového pravidla používají tyto testy červenou s neutrálním zjištěním.
    WARNINGS = (("unsafe", "inconclusive"), ("caution", None))

    def test_approved_grey_does_not_replace_valid_warning(self):
        for verdict, finding in self.WARNINGS:
            with self.subTest(verdict=verdict), self.scenario():
                self.warning(verdict, finding)
                self.grey()
                self.assertEqual(self.publishable(), ["a"])
                self.assertIn("grey_does_not_replace_valid_warning", self.attention())
                self.assertIn("warning_kept_over_approved_newer", self.attention())

    def test_grey_after_newer_warning_and_after_several_greys(self):
        with self.scenario():
            self.warning("unsafe", "inconclusive")
            self.version("b", 2, verdict="caution", state="vet_approved", approve=True)
            self.grey("c", 3)
            self.grey("d", 4)
            self.assertEqual(self.publishable(), ["b"])
        with self.scenario():
            self.warning("caution")
            self.grey("b", 2)
            self.grey("c", 3)
            self.assertEqual(self.publishable(), ["a"])

    def test_grey_may_follow_only_after_recorded_invalidation(self):
        for verdict, finding in self.WARNINGS:
            for how in ("withdrawn", "expired", "reject", "return"):
                with self.subTest(verdict=verdict, how=how), self.scenario():
                    self.warning(verdict, finding)
                    self.grey()
                    if how == "withdrawn":
                        self.db.execute("UPDATE assessment SET workflow_state='withdrawn' "
                                        "WHERE assessment_id='a'")
                    elif how == "expired":
                        self.db.execute("UPDATE assessment SET review_due=date('now','-1 day') "
                                        "WHERE assessment_id='a'")
                    else:
                        self.decide("a", how)
                    self.assertEqual(self.publishable(), ["b"])  # nikdy původní varování ani zelená
                    self.assertNotIn("grey_does_not_replace_valid_warning", self.attention())

    def test_release_superseded_original_is_not_revived_by_grey(self):
        self.warning("unsafe", "inconclusive")
        self.version("b", 2, verdict="unsafe", state="vet_approved", approve=True)
        self.release("b")
        self.grey("c", 3)
        self.assertEqual(self.publishable(), ["b"])  # vydané b zůstává, šedá ho nepřebije
        self.db.execute("UPDATE assessment SET workflow_state='withdrawn' WHERE assessment_id='b'")
        self.assertEqual(self.publishable(), ["c"])   # a nevzniká znovu

    def test_grey_not_selected_cannot_be_recorded_as_release(self):
        self.warning("unsafe", "inconclusive")
        self.grey()
        with self.assertRaises(sqlite3.IntegrityError):
            self.release("b")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM content_release_item").fetchone()[0], 0)
        self.release("a")
        self.assertEqual(self.publishable(), ["a"])

    def harm(self, **kwargs):
        kwargs.setdefault("cid", "harm")
        kwargs.setdefault("source", "harm-src")
        kwargs.setdefault("group", None)
        kwargs.setdefault("relation", None)
        kwargs.setdefault("finding", "serious_harm")
        self.support(**kwargs)

    def test_grey_with_verified_serious_harm_is_not_exported_and_needs_review(self):
        for relation in (None, "supports", "context"):
            with self.subTest(relation=relation), self.scenario():
                self.assessment(verdict="unknown")
                self.assertEqual(self.publishable(), ["a"])  # běžná šedá zůstává dostupná
                self.assertEqual(self.attention(), [])
                self.harm(relation=relation)
                self.assertEqual(self.publishable(), [])
                self.assertIn("grey_conflicts_with_verified_serious_harm", self.attention())
                self.assertEqual(self.db.execute("SELECT verdict FROM assessment").fetchone()[0],
                                 "unknown")  # z újmy se verdikt automaticky nevytváří

    def test_harm_for_other_species_form_route_or_unverified_does_not_block_grey(self):
        for kwargs in ({"species": "s2"}, {"form": "f2"}, {"form": "f3"}, {"form": None},
                       {"verified": None}, {"finding": "conditional_risk"},
                       {"finding": "inconclusive"}):
            with self.subTest(kwargs=kwargs), self.scenario():
                self.assessment(verdict="unknown")
                self.harm(**kwargs)
                self.assertEqual(self.publishable(), ["a"])
                self.assertEqual(self.attention(), [])

    def test_red_with_verified_harm_blocks_newer_grey_and_flags_it(self):
        self.warning("unsafe")  # vlastní tvrzení c1 je ověřená závažná újma téže dvojice
        self.grey()
        self.assertEqual(self.publishable(), ["a"])
        self.assertIn("grey_conflicts_with_verified_serious_harm", self.attention())

    def test_grey_with_harm_next_to_valid_warning_keeps_warning(self):
        self.warning("unsafe", "inconclusive")
        self.grey()
        self.harm()
        self.assertEqual(self.publishable(), ["a"])
        self.assertIn("grey_conflicts_with_verified_serious_harm", self.attention())

    def test_grey_for_other_species_is_independent_of_warning(self):
        self.warning("unsafe", "inconclusive")
        self.db.execute("""INSERT INTO assessment
            (assessment_id,species_id,form_id,verdict,unknown_reason,workflow_state,review_due)
            VALUES ('x','s2','f1','unknown','insufficient','vet_approved',?)""", (self.tomorrow,))
        self.db.execute("INSERT INTO assessment_text VALUES ('x','cs','T','P'),('x','en','T','C')")
        self.db.execute("INSERT INTO review VALUES ('rx','x','veterinary','Synthetic reviewer',"
                        "'Test only','approve',?,NULL)", (self.today,))
        self.assertEqual(self.publishable(), ["a", "x"])  # jeden záznam na dvojici druh/forma


    # ---- T007: zelená nahradí platné varování jen s doloženým přehodnocením ----

    # Varování bez strukturované újmy či rizika (jinak by zelenou blokovalo samo).
    NEUTRAL = (("unsafe", "inconclusive"), ("caution", "inconclusive"))

    def green(self, aid="b", number=2):
        """Technicky způsobilá zelená verze (dva různé prameny a rodiny, schválená)."""
        self.version(aid, number, verdict="safe_conditional", state="vet_approved", approve=True)
        for cid, src, grp in (("gc1", "gsrc1", "gg1"), ("gc2", "gsrc2", "gg2")):
            if not self.db.execute("SELECT 1 FROM claim WHERE claim_id=?", (cid,)).fetchone():
                self.support(cid=cid, source=src, group=grp, relation=None, finding="suitable")
            self.db.execute("INSERT INTO assessment_claim VALUES (?,?,'supports')", (aid, cid))

    def reassess(self, warning="a", green="b", review=None, basis="gc1",
                 rationale="Synthetic rationale", rid=None):
        self.db.execute(
            "INSERT INTO warning_reassessment VALUES (?,?,?,?,?,?)",
            (rid or f"x-{warning}-{green}", warning, green, review or f"r-{green}", basis, rationale))

    def eligible(self):
        return [r[0] for r in self.db.execute("SELECT assessment_id FROM v_eligible ORDER BY 1")]

    def test_green_without_link_does_not_replace_warning(self):
        for verdict, finding in self.NEUTRAL:
            with self.subTest(verdict=verdict), self.scenario():
                self.warning(verdict, finding)
                self.green()
                self.assertIn("b", self.eligible())  # technicky způsobilá, a přesto nenahradí
                self.assertEqual(self.publishable(), ["a"])
                self.assertIn("green_without_valid_reassessment_keeps_warning", self.attention())

    def test_valid_reassessment_gives_exactly_one_record(self):
        for verdict, finding in self.NEUTRAL:
            with self.subTest(verdict=verdict), self.scenario():
                self.warning(verdict, finding)
                self.green()
                self.reassess()
                self.assertEqual(self.publishable(), ["b"])
                self.assertNotIn("green_without_valid_reassessment_keeps_warning", self.attention())

    def test_malformed_link_is_rejected_on_insert(self):
        bad = {
            "review of another assessment": {"review": "r"},
            "claim not attached to green": {"basis": "c1"},
            "empty rationale": {"rationale": "  "},
            "green used as warning": {"warning": "b", "green": "b"},
            "unknown review": {"review": "missing"},
        }
        for name, kwargs in bad.items():
            with self.subTest(name), self.scenario():
                self.warning("caution", "inconclusive")
                self.green()
                with self.assertRaises(sqlite3.IntegrityError):
                    self.reassess(**kwargs)
        with self.subTest("unverified or foreign basis claim"), self.scenario():
            self.warning("caution", "inconclusive")
            self.green()
            self.support(cid="unv", source="usrc", group=None, relation=None,
                         finding="suitable", verified=None)
            self.support(cid="oth", source="osrc", group=None, relation=None,
                         finding="suitable", species="s2")
            for cid in ("unv", "oth"):
                self.db.execute("INSERT INTO assessment_claim VALUES ('b',?,'supports')", (cid,))
                with self.assertRaises(sqlite3.IntegrityError):
                    self.reassess(basis=cid)
        with self.subTest("different species or reversed versions"), self.scenario():
            self.warning("caution", "inconclusive")
            self.green()
            self.db.execute("UPDATE assessment SET species_id='s2' WHERE assessment_id='b'")
            with self.assertRaises(sqlite3.IntegrityError):
                self.reassess()
        with self.subTest("immutable"), self.scenario():
            self.warning("caution", "inconclusive")
            self.green()
            self.reassess()
            for sql in ("DELETE FROM warning_reassessment",
                        "UPDATE warning_reassessment SET rationale='x'"):
                with self.assertRaises(sqlite3.IntegrityError):
                    self.db.execute(sql)

    def test_stale_or_invalidated_link_keeps_warning(self):
        for verdict, finding in self.NEUTRAL:
            with self.subTest(verdict=verdict, case="newer green revision"), self.scenario():
                self.warning(verdict, finding)
                self.green()
                self.reassess()
                self.green("c", 3)  # nová revize bez vlastní vazby
                self.assertEqual(self.publishable(), ["a"])
                self.assertIn("green_without_valid_reassessment_keeps_warning", self.attention())
            for how in ("return", "reject", "expired", "withdrawn"):
                with self.subTest(verdict=verdict, case=how), self.scenario():
                    self.warning(verdict, finding)
                    self.green()
                    self.reassess()
                    if how in ("return", "reject"):
                        self.decide("b", how)
                    elif how == "expired":
                        self.db.execute("UPDATE assessment SET review_due=date('now','-1 day') "
                                        "WHERE assessment_id='b'")
                    else:
                        self.db.execute("UPDATE assessment SET workflow_state='withdrawn' "
                                        "WHERE assessment_id='b'")
                    self.assertEqual(self.publishable(), ["a"])  # nikdy zelená, varování zůstává

    def test_link_to_withdrawn_warning_is_not_needed_and_old_green_not_revived(self):
        self.warning("caution", "inconclusive")
        self.green()
        self.reassess()
        self.db.execute("UPDATE assessment SET workflow_state='withdrawn' WHERE assessment_id='a'")
        self.assertEqual(self.publishable(), ["b"])  # varování stažené, zelená je řádně způsobilá

    def test_reassessment_never_overrides_blocking_evidence(self):
        def add_harm(): self.harm()
        def add_risk(): self.harm(cid="risk", source="risk-src", finding="conditional_risk")
        def one_source(): self.db.execute(
            "DELETE FROM assessment_claim WHERE assessment_id='b' AND claim_id='gc2'")
        def gap(): self.db.execute("INSERT INTO evidence_gap VALUES ('g','b','Synthetic gap',0)")
        def contradiction(): self.db.execute(
            "INSERT INTO assessment_claim VALUES ('b','c1','contradicts')")
        def no_en(): self.db.execute("DELETE FROM assessment_text WHERE assessment_id='b' AND lang='en'")
        for verdict, finding in self.NEUTRAL:
            for name, block in (("serious_harm", add_harm), ("conditional_risk", add_risk),
                                ("one_source", one_source), ("evidence_gap", gap),
                                ("contradiction", contradiction), ("missing_en", no_en)):
                with self.subTest(verdict=verdict, block=name), self.scenario():
                    self.warning(verdict, finding)
                    self.green()
                    self.reassess()
                    self.assertEqual(self.publishable(), ["b"])
                    block()
                    self.assertEqual(self.publishable(), ["a"])

    def test_link_must_cite_currently_valid_approval_of_that_green(self):
        self.warning("caution", "inconclusive")
        self.green()
        # Druhé schválení téže verze s budoucím datem: platná je jen první, odkaz na budoucí ne.
        self.db.execute("INSERT INTO review VALUES ('rf','b','veterinary','Synthetic reviewer',"
                        "'Test only','approve',?,NULL)", (self.tomorrow,))
        self.reassess(review="rf")
        self.assertEqual(self.publishable(), ["a"])
        self.db.execute("DROP TRIGGER reassessment_no_delete")  # jen pro tuto zkoušku
        self.db.execute("DELETE FROM warning_reassessment")
        self.reassess(review="r-b")
        self.assertEqual(self.publishable(), ["b"])

    def test_link_loses_effect_when_basis_claim_is_no_longer_verified(self):
        self.warning("caution", "inconclusive")
        self.green()
        self.support(cid="gc3", source="gsrc3", group=None, relation=None, finding="suitable")
        self.db.execute("INSERT INTO assessment_claim VALUES ('b','gc3','supports')")
        self.reassess(basis="gc3")
        self.assertEqual(self.publishable(), ["b"])
        self.db.execute("UPDATE claim SET verified_by=NULL WHERE claim_id='gc3'")
        self.assertIn("b", self.eligible())  # zelená je dál technicky způsobilá
        self.assertEqual(self.publishable(), ["a"])  # ale odkaz na podklad už neplatí

    # ---- T008: konkrétní podklad přehodnocení musí splnit podmínky přímé podpory ----

    def basis(self, cid="gc3", relation="supports", aid="b", **kwargs):
        """Třetí tvrzení připojené k zelené b; výchozí hodnoty = způsobilá přímá podpora."""
        kwargs.setdefault("source", "gsrc" + cid[2:])
        self.support(cid=cid, group=None, relation=None, finding="suitable", **kwargs)
        if relation:
            self.db.execute("INSERT INTO assessment_claim VALUES (?,?,?)", (aid, cid, relation))

    def basis_ready(self, verdict="caution", finding="inconclusive", **kwargs):
        self.warning(verdict, finding)
        self.green()
        self.basis(**kwargs)

    def test_basis_must_meet_direct_support_conditions_on_insert(self):
        cases = {
            "abstract only": {"access": "abstract"},
            "snippet": {"access": "snippet"},
            "unavailable": {"access": "unavailable"},
            "source type other": {"source_type": "other"},
            "unverified": {"verified": None},
            "other species": {"species": "s2"},
            "other form": {"form": "f2"},
            "other route": {"form": "f3"},
            "no matched form": {"form": None},
            "attached only as context": {"relation": "context"},
            "not attached": {"relation": None},
        }
        for verdict in ("unsafe", "caution"):
            for name, kwargs in cases.items():
                with self.subTest(verdict=verdict, case=name), self.scenario():
                    self.basis_ready(verdict, "inconclusive", **kwargs)
                    self.assertIn("b", self.eligible())  # dva jiné dobré zdroje zelenou drží
                    with self.assertRaises(sqlite3.IntegrityError):
                        self.reassess(basis="gc3")
                    self.assertEqual(self.publishable(), ["a"])
                    self.assertIn("green_without_valid_reassessment_keeps_warning", self.attention())

    def test_qualified_basis_is_accepted(self):
        for verdict in ("unsafe", "caution"):
            with self.subTest(verdict=verdict), self.scenario():
                self.basis_ready(verdict)
                self.reassess(basis="gc3")
                self.assertEqual(self.publishable(), ["b"])

    def test_basis_loses_effect_when_its_qualification_is_lost_later(self):
        losses = {
            "abstract": "UPDATE claim SET access_level='abstract' WHERE claim_id='gc3'",
            "unavailable": "UPDATE claim SET access_level='unavailable' WHERE claim_id='gc3'",
            "source other": "UPDATE source SET source_type='other' WHERE source_id='gsrc3'",
            "unverified": "UPDATE claim SET verified_by=NULL WHERE claim_id='gc3'",
            "other species": "UPDATE claim SET matched_species_id='s2' WHERE claim_id='gc3'",
            "other form": "UPDATE claim SET matched_form_id='f2' WHERE claim_id='gc3'",
            "now context": "UPDATE assessment_claim SET relation='context' "
                           "WHERE assessment_id='b' AND claim_id='gc3'",
            "detached": "DELETE FROM assessment_claim WHERE assessment_id='b' AND claim_id='gc3'",
        }
        for verdict in ("unsafe", "caution"):
            for name, sql in losses.items():
                with self.subTest(verdict=verdict, loss=name), self.scenario():
                    self.basis_ready(verdict)
                    self.reassess(basis="gc3")
                    self.assertEqual(self.publishable(), ["b"])
                    self.db.execute(sql)
                    self.assertIn("b", self.eligible())  # obecná pravidla zelené jsou dál splněna
                    self.assertEqual(self.publishable(), ["a"])
                    self.assertIn("green_without_valid_reassessment_keeps_warning", self.attention())
                    with self.assertRaises(sqlite3.IntegrityError):
                        self.release("b")
                    self.assertEqual(
                        self.db.execute("SELECT COUNT(*) FROM content_release_item").fetchone()[0], 0)

    def test_defective_basis_inserted_around_the_trigger_is_still_ignored(self):
        for name, kwargs in (("abstract", {"access": "abstract"}),
                             ("source other", {"source_type": "other"})):
            with self.subTest(case=name), self.scenario():
                self.basis_ready("caution", "inconclusive", **kwargs)
                self.db.execute("DROP TRIGGER reassessment_structure")  # jen pro tuto zkoušku
                self.reassess(basis="gc3")
                self.assertEqual(self.publishable(), ["a"])
                self.assertIn("green_without_valid_reassessment_keeps_warning", self.attention())

    # ---- T009: vydaná zelená platí jen dokud platí přehodnocení, na kterém stojí ----

    LOSSES = {
        "abstract": "UPDATE claim SET access_level='abstract' WHERE claim_id='gc3'",
        "unavailable": "UPDATE claim SET access_level='unavailable' WHERE claim_id='gc3'",
        "source other": "UPDATE source SET source_type='other' WHERE source_id='gsrc3'",
        "unverified": "UPDATE claim SET verified_by=NULL WHERE claim_id='gc3'",
        "other species": "UPDATE claim SET matched_species_id='s2' WHERE claim_id='gc3'",
        "other form": "UPDATE claim SET matched_form_id='f2' WHERE claim_id='gc3'",
        "now context": "UPDATE assessment_claim SET relation='context' "
                       "WHERE assessment_id='b' AND claim_id='gc3'",
        "detached": "DELETE FROM assessment_claim WHERE assessment_id='b' AND claim_id='gc3'",
    }

    def released_green(self, verdict="caution"):
        self.basis_ready(verdict)
        self.reassess(basis="gc3")
        self.release("b")

    def count(self, table):
        return self.db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]

    def test_valid_release_keeps_recorded_basis_and_next_selection(self):
        for verdict in ("unsafe", "caution"):
            with self.subTest(verdict=verdict), self.scenario():
                self.released_green(verdict)
                self.assertEqual(self.count("content_release_basis"), 1)
                self.assertEqual(self.publishable(), ["b"])
                self.assertEqual(self.publishable(), ["b"])  # i při dalším výběru; a se neoživí
                self.assertEqual(self.attention(), [])

    def test_lost_basis_after_release_stops_green_and_keeps_history(self):
        for verdict in ("unsafe", "caution"):
            for name, sql in self.LOSSES.items():
                with self.subTest(verdict=verdict, loss=name), self.scenario():
                    self.released_green(verdict)
                    self.db.execute(sql)
                    self.assertIn("b", self.eligible())  # dva jiné dobré zdroje obecná pravidla plní
                    self.assertEqual(self.publishable(), [])  # zelená se nevydá, varování se neoživí
                    self.assertIn("released_green_basis_claim_lost", self.attention())
                    self.assertEqual(self.count("content_release_item"), 1)   # historie zůstává
                    self.assertEqual(self.count("content_release_basis"), 1)
                    with self.assertRaises(sqlite3.IntegrityError):
                        self.release("b", release_id="rel2")
                    self.assertEqual(self.count("content_release_item"), 1)
                    self.assertEqual(self.count("content_release_basis"), 1)

    def test_invalid_linked_review_after_release_is_reported_with_reason(self):
        self.released_green()
        self.db.execute("INSERT INTO review VALUES ('r2','b','veterinary','Synthetic reviewer',"
                        "'Test only','approve',?,NULL)", (self.today,))
        self.db.execute("UPDATE review SET review_date=? WHERE review_id='r-b'", (self.tomorrow,))
        self.assertIn("b", self.eligible())  # jiné platné schválení zelenou drží
        self.assertEqual(self.publishable(), [])
        self.assertIn("released_green_review_invalid", self.attention())

    def test_green_no_longer_eligible_after_release_is_reported(self):
        self.released_green()
        self.decide("b", "reject")
        self.assertEqual(self.publishable(), [])
        self.assertIn("released_green_no_longer_eligible", self.attention())

    def test_new_approved_warning_can_follow_lost_basis(self):
        self.released_green()
        self.db.execute(self.LOSSES["abstract"])
        self.assertEqual(self.publishable(), [])
        self.version("w3", 3, verdict="unsafe", state="vet_approved", approve=True)
        self.assertEqual(self.publishable(), ["w3"])
        self.release("w3", release_id="rel3")
        self.assertEqual(self.publishable(), ["w3"])

    def test_several_reassessed_warnings_each_basis_matters(self):
        for degraded in ("gc3", "gc4"):
            with self.subTest(degraded=degraded), self.scenario():
                self.warning("caution", "inconclusive")
                self.version("w2", 2, verdict="unsafe", state="vet_approved", approve=True)
                self.green("c", 3)
                self.basis("gc3", aid="c")
                self.basis("gc4", aid="c")
                self.reassess(warning="a", green="c", basis="gc3")
                self.reassess(warning="w2", green="c", basis="gc4")
                self.release("c")
                self.assertEqual(self.count("content_release_basis"), 2)
                self.assertEqual(self.publishable(), ["c"])
                self.db.execute(f"UPDATE claim SET access_level='abstract' WHERE claim_id='{degraded}'")
                self.assertEqual(self.publishable(), [])
                self.assertIn("released_green_basis_claim_lost", self.attention())

    def test_unrelated_record_is_not_affected(self):
        self.released_green()
        self.db.execute("""INSERT INTO assessment
            (assessment_id,species_id,form_id,verdict,unknown_reason,workflow_state,review_due)
            VALUES ('x','s2','f1','unknown','insufficient','vet_approved',?)""", (self.tomorrow,))
        self.db.execute("INSERT INTO assessment_text VALUES ('x','cs','T','P'),('x','en','T','C')")
        self.db.execute("INSERT INTO review VALUES ('rx','x','veterinary','Synthetic reviewer',"
                        "'Test only','approve',?,NULL)", (self.today,))
        self.db.execute(self.LOSSES["abstract"])
        self.assertEqual(self.publishable(), ["x"])

    def test_green_without_replaced_warning_records_no_basis(self):
        self.setup_green()
        self.release("a")
        self.assertEqual(self.count("content_release_basis"), 0)
        self.assertEqual(self.publishable(), ["a"])

    def test_release_basis_is_immutable_and_rolls_back_with_failed_release(self):
        self.basis_ready("caution")
        with self.assertRaises(sqlite3.IntegrityError):
            self.release("b")  # bez přehodnocení výběrem neprojde
        self.assertEqual(self.count("content_release_basis"), 0)
        self.reassess(basis="gc3")
        self.release("b")
        for sql in ("DELETE FROM content_release_basis",
                    "UPDATE content_release_basis SET release_id='rel1'"):
            with self.subTest(sql=sql), self.assertRaises(sqlite3.IntegrityError):
                self.db.execute(sql)

    def test_multiple_warnings_are_not_bypassed(self):
        with self.scenario():
            self.warning("caution", "inconclusive")
            self.version("b", 2, verdict="unsafe", state="vet_approved", approve=True)
            self.db.execute("UPDATE claim SET finding='inconclusive'")
            self.green("c", 3)
            for covered, expected in ((("a",), ["b"]), (("b",), ["b"]), ((), ["b"])):
                with self.scenario():
                    for w in covered:
                        self.reassess(warning=w, green="c")
                    self.assertEqual(self.publishable(), expected, covered)
            self.reassess(warning="a", green="c")
            self.reassess(warning="b", green="c")
            self.assertEqual(self.publishable(), ["c"])

    def test_green_that_lost_selection_cannot_be_recorded_as_release(self):
        self.warning("caution", "inconclusive")
        self.green()
        with self.assertRaises(sqlite3.IntegrityError):
            self.release("b")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM content_release_item").fetchone()[0], 0)
        self.reassess()
        self.release("b")
        self.assertEqual(self.publishable(), ["b"])

    def test_release_and_items_roll_back_together(self):
        self.warning("caution", "inconclusive")
        self.db.commit()
        counts = lambda: self.db.execute(
            "SELECT (SELECT COUNT(*) FROM content_release), "
            "(SELECT COUNT(*) FROM content_release_item)").fetchone()
        self.db.execute("BEGIN")
        self.release("a")
        self.assertEqual(counts(), (1, 1))
        self.db.execute("ROLLBACK")
        self.assertEqual(counts(), (0, 0))
        self.db.execute("BEGIN")  # selhání položky uprostřed: nezůstane ani hlavička
        self.db.execute("INSERT INTO content_release VALUES ('rel9',?,'Synthetic owner')", (self.today,))
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO content_release_item VALUES ('rel9','missing')")
        self.db.execute("ROLLBACK")
        self.assertEqual(counts(), (0, 0))


    # ---- T012: výchozí „bez verdiktu“ (unknown/not_researched) není schválitelná šedá ----

    def placeholder(self, aid="a", number=1, state="draft"):
        """Výchozí hodnoty verdiktu a důvodu: tak vzniká koncept bez verdiktu."""
        self.db.execute("""INSERT INTO assessment
            (assessment_id,species_id,form_id,version,workflow_state,review_due)
            VALUES (?, 's1','f1',?,?,?)""", (aid, number, state, self.tomorrow))
        for lang in ("cs", "en"):
            self.db.execute("INSERT INTO assessment_text VALUES (?,?,'Test','Podmínka')", (aid, lang))

    def legacy_approved_placeholder(self, aid="b", number=2):
        """Historický vzor z dřívějších verzí: schválený placeholder (obejde kontroly nového schématu)."""
        self.db.execute("DROP TRIGGER review_no_approval_of_placeholder")
        self.db.execute("PRAGMA ignore_check_constraints = ON")
        self.placeholder(aid, number, state="vet_approved")
        self.db.execute("PRAGMA ignore_check_constraints = OFF")
        self.db.execute("INSERT INTO review VALUES (?,?,'veterinary','Synthetic reviewer',"
                        "'Test only','approve',?,NULL)", (f"r-{aid}", aid, self.today))

    def test_default_placeholder_remains_possible_as_draft_and_source_checked(self):
        self.placeholder()
        self.assertEqual(self.publishable(), [])
        self.db.execute("INSERT INTO review VALUES ('rs','a','source_check','Synthetic checker',"
                        "NULL,'approve',?,NULL)", (self.today,))
        self.db.execute("UPDATE assessment SET workflow_state='source_checked'")
        self.db.execute("INSERT INTO review VALUES ('rr','a','veterinary','Synthetic reviewer',"
                        "'Test only','return',?,NULL)", (self.today,))  # vrácení je možné
        self.assertEqual(self.publishable(), [])
        self.assertEqual(self.attention(), [])

    def test_placeholder_cannot_be_marked_or_reviewed_as_approved(self):
        self.placeholder()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE assessment SET workflow_state='vet_approved'")
        with self.assertRaises(sqlite3.IntegrityError):
            self.review()  # veterinární schválení placeholderu
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("""INSERT INTO assessment
                (assessment_id,species_id,form_id,version,workflow_state,review_due)
                VALUES ('n','s1','f2',1,'vet_approved',?)""", (self.tomorrow,))
        # ani zpětné přepnutí schválené šedé na placeholder
        self.db.execute("DELETE FROM assessment_text")
        self.db.execute("DELETE FROM assessment")
        self.assessment(verdict="unknown")
        self.assertEqual(self.publishable(), ["a"])
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE assessment SET unknown_reason='not_researched'")
        self.assertEqual(self.publishable(), ["a"])

    def test_legacy_approved_placeholder_is_not_eligible_or_releasable(self):
        self.legacy_approved_placeholder("a", 1)
        self.assertNotIn("a", self.eligible())
        self.assertEqual(self.publishable(), [])
        with self.assertRaises(sqlite3.IntegrityError):
            self.release("a")
        self.assertEqual(self.count("content_release_item"), 0)
        self.assertIn("placeholder_marked_approved", self.attention())

    def test_legacy_release_history_is_not_rewritten_but_is_flagged(self):
        self.legacy_approved_placeholder("a", 1)
        self.db.execute("DROP TRIGGER release_item_only_publishable")  # jako dřívější vydání
        self.db.execute("DROP TRIGGER release_item_record_basis")
        self.release("a")
        self.assertEqual(self.count("content_release_item"), 1)  # historie zůstává
        self.assertEqual(self.publishable(), [])                # další výběr placeholder nevydá
        self.assertIn("released_placeholder_needs_review", self.attention())
        self.assertEqual(self.count("content_release_item"), 1)

    def test_explicit_grey_reviews_remain_eligible_only_with_valid_approval(self):
        for reason in ("insufficient", "conflicting"):
            with self.subTest(reason=reason, case="valid"), self.scenario():
                self.assessment(verdict="unknown")
                self.db.execute("UPDATE assessment SET unknown_reason=?", (reason,))
                self.assertEqual(self.publishable(), ["a"])
            broken = {
                "no review": "DELETE FROM review",
                "future review": "UPDATE review SET review_date=date('now','+1 day')",
                "rejected": "INSERT INTO review VALUES ('rx','a','veterinary','R','Q','reject',"
                            "date('now'),NULL)",
                "returned": "INSERT INTO review VALUES ('rx','a','veterinary','R','Q','return',"
                            "date('now'),NULL)",
                "expired": "UPDATE assessment SET review_due=date('now','-1 day')",
                "only source check": "UPDATE review SET role='source_check', qualification=NULL",
                "not approved state": "UPDATE assessment SET workflow_state='draft'",
            }
            for name, sql in broken.items():
                with self.subTest(reason=reason, case=name), self.scenario():
                    self.assessment(verdict="unknown")
                    self.db.execute("UPDATE assessment SET unknown_reason=?", (reason,))
                    self.db.execute(sql)
                    self.assertEqual(self.publishable(), [])

    def test_placeholder_never_suppresses_valid_warning(self):
        for verdict in ("unsafe", "caution"):
            with self.subTest(verdict=verdict, kind="draft"), self.scenario():
                self.warning(verdict)
                self.placeholder("b", 2)
                self.assertEqual(self.publishable(), ["a"])
            with self.subTest(verdict=verdict, kind="legacy approved"), self.scenario():
                self.warning(verdict)
                self.legacy_approved_placeholder("b", 2)
                self.assertEqual(self.publishable(), ["a"])
                self.assertIn("placeholder_marked_approved", self.attention())

    def test_placeholder_does_not_reveal_old_green_or_replace_it(self):
        self.setup_green()
        self.placeholder("b", 2)
        self.assertEqual(self.publishable(), [])  # novější koncept stará zelená nenahradí ani neodkryje

    def test_explicit_grey_is_not_derived_from_default_or_missing_sources(self):
        self.placeholder()
        self.assertEqual(self.db.execute(
            "SELECT verdict, unknown_reason FROM assessment").fetchone(), ("unknown", "not_researched"))
        self.assertEqual(self.publishable(), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
