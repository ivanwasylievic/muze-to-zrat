#!/usr/bin/env python3
"""Testy formální kontroly připravenosti podkladů (tools/pilot_handoff_check.py).

Všechna data jsou SYNTETICKÁ a zástupná (PF-xx, SP-x, F-n). Žádná databáze, žádný
internet, žádné skutečné položky. Spuštění: python3 tests/test_pilot_handoff_check.py
"""
import copy
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import pilot_handoff_check as hc  # noqa: E402

SECRET = "TAJNA_POZNAMKA_XYZ"


def src(sid, access="full_text", use="support", reasons=None, stype="vet_reference"):
    return {"source_id": sid, "source_type": stype, "access_level": access,
            "date_accessed": "2026-12-12", "has_title": True, "has_origin": True,
            "has_url_or_doi": True, "use": use, "unusable_reasons": reasons or []}


def clm(cid, sid, relation="supports", species="SP-A", form="PF-01", sm="ano", fm="ano",
        family=None, verified="K1", finding="conditional_risk"):
    c = {"claim_id": cid, "source_id": sid, "finding": finding, "evidence_kind": "review",
         "species_tested": species, "form_tested": form, "species_match": sm,
         "form_match": fm, "has_summary": True, "has_locator": True, "relation": relation}
    if family:
        c["family"] = family
    if verified:
        c["verified_by"] = verified
    return c


def case1():
    """Fiktivní případ 1: PF-01 x SP-A, zdroje zkontrolovány, lze předat."""
    return {
        "case_id": "C1", "version": 1, "species_id": "SP-A", "form_id": "PF-01",
        "prepared_by": "P1", "status": "zdroje_zkontrolovány", "next_owner": "R1",
        "sources": [src("F-1"), src("F-2", stype="peer_reviewed")],
        "claims": [clm("T1", "F-1", family="FAM-1"), clm("T2", "F-2", family="FAM-2")],
        "independence": {"status": "ano", "reason_recorded": True},
        "gaps": [],
        "check": {"checker_id": "K1", "date": "2026-12-12", "outcome": "ano"},
        "work_note_separate": True,
    }


def case2():
    """Případ 2: PF-01 x SP-B, zdroje jen pro SP-A, koncept, bez přenosu mezi druhy."""
    r = case1()
    r.update({"case_id": "C2", "species_id": "SP-B", "status": "koncept", "next_owner": "P1",
              "sources": [], "claims": [], "gaps": [
                  {"gap_id": "G1", "code": "chybí zdroj pro druh", "has_description": True}],
              "independence": {"status": "nelze určit", "reason_recorded": True}})
    del r["check"]["outcome"]
    return r


def case3():
    """Případ 3: PF-08 x SP-A, F-5 jen abstrakt, F-6 nedostupný, pokusy nezapsány."""
    r = case1()
    r.update({
        "case_id": "C3", "form_id": "PF-08", "status": "vráceno_k_doplnění", "next_owner": "P1",
        "return_reason": "pokusy nezapsány",
        "sources": [src("F-4"),
                    src("F-5", access="abstract", use="trace",
                        reasons=["jen abstrakt"], stype="peer_reviewed"),
                    src("F-6", access="unavailable", use="trace",
                        reasons=["nedostupný"], stype="official_database")],
        "claims": [clm("T4", "F-4", form="PF-08", family="FAM-4", finding="suitable"),
                   clm("T5", "F-5", relation="context", form="PF-08", fm="částečně",
                       verified=None),
                   ],
        "independence": {"status": "nelze určit", "reason_recorded": True},
        "gaps": [{"gap_id": "G1", "code": "jen neověřená stopa", "has_description": True,
                  "source_id": "F-5"},
                 {"gap_id": "G2", "code": "zdroj nedostupný", "has_description": True,
                  "source_id": "F-6"}],
    })
    # claim z F-5 je z abstraktu, forma nejistá
    r["claims"][1]["form_tested"] = "PF-08"
    r["sources"][1]["unusable_reasons"] = ["jen abstrakt", "jiná forma"]
    return r


def case3_with_attempts():
    """Stejná stopa, ale s dohledatelným bezplatným pokusem (existující výjimka protokolu)."""
    r = case3()
    r["status"] = "zdroje_zkontrolovány"
    del r["return_reason"]
    for g in r["gaps"]:
        g["attempts"] = [{"date": "2026-12-12", "free_route": True, "outcome": "nezískáno"}]
    return r


def contradiction_case():
    """Úplný rozpor: dva zdroje s ověřeným plným textem a přesným přiřazením."""
    r = case1()
    r["case_id"] = "C5"
    r["claims"] = [clm("T1", "F-1", relation="supports", family="FAM-1", finding="suitable"),
                   clm("T2", "F-2", relation="contradicts", family="FAM-2",
                       finding="serious_harm")]
    r["contradictions"] = [doc("X1", "T1", "T2")]
    return r


def doc(did, sup, con, code="opačné zjištění", described=True):
    """Doklad rozporu v poli E: kód, přítomnost popisu a odkazy na obě tvrzení."""
    return {"contradiction_id": did, "code": code, "has_description": described,
            "supports_claim_id": sup, "contradicts_claim_id": con}


def three_source_contradiction():
    """Dvě rozporná tvrzení (F-2, F-3) proti jedné podpoře (F-1)."""
    r = contradiction_case()
    r["sources"].append(src("F-3", stype="peer_reviewed"))
    r["claims"].append(clm("T3", "F-3", relation="contradicts", family="FAM-3",
                           finding="serious_harm"))
    return r


def codes(result):
    return {b["code"] for b in result["blockers"]}


class Base(unittest.TestCase):
    def assertReady(self, rec):
        res = hc.check(rec)
        self.assertTrue(res["ready_for_handover"], res["blockers"])
        self.assertEqual(res["blockers"], [])
        return res

    def assertBlocked(self, rec, *expected):
        before = copy.deepcopy(rec)
        res = hc.check(rec)
        self.assertEqual(rec, before, "kontrola nesmí měnit vstup")
        self.assertFalse(res["ready_for_handover"])
        self.assertNotIn("INTERNAL_ERROR", codes(res))
        for e in expected:
            self.assertIn(e, codes(res), res["blockers"])
        return res


class TestThreeCases(Base):
    def test_case1_ready_without_verdict(self):
        res = self.assertReady(case1())
        flat = json.dumps(res, ensure_ascii=False)
        for forbidden in ("verdict", "zelená", "oranžová", "červená", "safe", "unsafe"):
            self.assertNotIn(forbidden, flat)

    def test_case2_stays_draft_no_cross_species_transfer(self):
        res = self.assertBlocked(case2(), "SOURCES_MISSING", "CLAIMS_MISSING",
                                 "STATUS_NOT_SOURCE_CHECKED")
        self.assertFalse(res["ready_for_handover"])

    def test_case2_reusing_other_species_sources_is_blocked(self):
        r = case1()
        r["species_id"] = "SP-B"   # zdroje F-1, F-2 zůstávají pro SP-A
        self.assertBlocked(r, "MATCH_INCONSISTENT")
        for c in r["claims"]:      # přiznané „ne“ a stále použité jako podpora
            c["species_match"] = "ne"
        self.assertBlocked(r, "SUPPORT_SPECIES_MISMATCH")

    def test_case3_returned_to_complete(self):
        self.assertBlocked(case3(), "TRACE_NO_ATTEMPT", "STATUS_NOT_SOURCE_CHECKED")

    def test_case3_trace_with_documented_search_is_ready(self):
        res = self.assertReady(case3_with_attempts())
        self.assertIn("INFO_TRACES_WITH_DOCUMENTED_GAP", res["info"])

    def test_complete_contradiction_for_review_without_verdict(self):
        res = self.assertReady(contradiction_case())
        self.assertIn("INFO_CONTRADICTION_FOR_REVIEW", res["info"])

    def test_manual_checks_always_listed(self):
        for rec in (case1(), case2(), "nonsense"):
            res = hc.check(rec)
            for m in ("MANUAL_CLAIM_TRUTH", "MANUAL_TRUE_INDEPENDENCE",
                      "MANUAL_REVIEWER_QUALIFICATION", "MANUAL_IDENTITY",
                      "MANUAL_SOURCE_EXISTENCE"):
                self.assertIn(m, res["manual_checks"])


class TestReservedAndNotes(Base):
    def test_prefilled_review_fields_blocked(self):
        for k in hc.REVIEW_KEYS:
            r = case1()
            r["review"] = {k: "x"}
            self.assertBlocked(r, "RESERVED_PREFILLED")

    def test_prefilled_result_blocked_including_no_verdict_text(self):
        for v in ("zelená", "šedá: rozpor", "bez verdiktu", "x", 0, False, ["a"]):
            if v in (0, False):
                continue
            r = case1()
            r["result"] = v
            self.assertBlocked(r, "RESERVED_PREFILLED")

    def test_empty_reserved_fields_are_ok(self):
        for rv, vv in ((None, None), ({}, ""), ({k: None for k in hc.REVIEW_KEYS}, "  ")):
            r = case1()
            r["review"], r["result"] = rv, vv
            self.assertReady(r)

    def test_note_inside_record_blocked_and_never_echoed(self):
        for where in ("top", "source", "claim", "gap", "check"):
            r = case3_with_attempts()
            target = {"top": r, "source": r["sources"][0], "claim": r["claims"][0],
                      "gap": r["gaps"][0], "check": r["check"]}[where]
            target["work_note"] = SECRET
            res = self.assertBlocked(r, "NOTE_IN_RECORD")
            self.assertNotIn(SECRET, json.dumps(res, ensure_ascii=False))

    def test_note_separation_must_be_confirmed(self):
        for v in (False, None, "ano", 1):
            r = case1()
            r["work_note_separate"] = v
            self.assertBlocked(r, "NOTE_NOT_SEPARATED")
        r = case1()
        del r["work_note_separate"]
        self.assertBlocked(r, "NOTE_NOT_SEPARATED", "FIELD_MISSING")

    def test_input_values_never_echoed(self):
        r = case1()
        r["case_id"] = SECRET + " !"
        r["sources"][0]["source_id"] = SECRET + "/x"
        r["claims"][0]["species_match"] = SECRET
        r["status"] = SECRET
        r["unknown_" + SECRET] = SECRET
        res = hc.check(r)
        self.assertFalse(res["ready_for_handover"])
        self.assertNotIn(SECRET, json.dumps(res, ensure_ascii=False))


class TestSupportRules(Base):
    def test_same_person_for_prepare_and_check(self):
        r = case1()
        r["check"]["checker_id"] = "P1"
        self.assertBlocked(r, "CHECK_SAME_PERSON")

    def test_claim_verified_by_preparer_is_not_verified(self):
        r = case1()
        r["claims"][0]["verified_by"] = "P1"
        self.assertBlocked(r, "SUPPORT_UNVERIFIED")

    def test_unverified_source_as_support(self):
        r = case1()
        del r["claims"][0]["verified_by"]
        self.assertBlocked(r, "SUPPORT_UNVERIFIED")

    def test_abstract_unavailable_snippet_as_support(self):
        for access in ("abstract", "snippet", "unavailable"):
            r = case1()
            r["sources"][0]["access_level"] = access
            self.assertBlocked(r, "SUPPORT_NOT_FULL_TEXT")

    def test_trace_as_support_or_contradiction_side(self):
        r = case3_with_attempts()
        r["claims"][1]["relation"] = "supports"
        self.assertBlocked(r, "TRACE_AS_SUPPORT")
        r = case3_with_attempts()
        r["claims"][1]["relation"] = "contradicts"
        self.assertBlocked(r, "TRACE_AS_CONTRADICTION_SIDE")

    def test_other_species_or_form_as_support(self):
        r = case1()
        r["claims"][0].update(species_tested="SP-B", species_match="ne")
        self.assertBlocked(r, "SUPPORT_SPECIES_MISMATCH")
        r = case1()
        r["claims"][0].update(form_tested="PF-09", form_match="ne")
        self.assertBlocked(r, "SUPPORT_FORM_MISMATCH")
        r = case1()
        r["claims"][0]["form_match"] = "částečně"
        self.assertBlocked(r, "SUPPORT_FORM_MISMATCH")

    def test_declared_match_contradicting_ids(self):
        r = case1()
        r["claims"][0]["species_tested"] = "SP-B"   # uvedeno „ano“, ID říká jinak
        self.assertBlocked(r, "MATCH_INCONSISTENT")
        r = case1()
        r["claims"][0]["form_match"] = "ne"          # uvedeno „ne“, ID shodná
        self.assertBlocked(r, "MATCH_INCONSISTENT")

    def test_support_with_trace_reason(self):
        r = case1()
        r["sources"][0]["unusable_reasons"] = ["jen abstrakt"]
        self.assertBlocked(r, "SUPPORT_HAS_TRACE_REASON")

    def test_support_without_claim(self):
        r = case1()
        r["claims"] = [c for c in r["claims"] if c["source_id"] != "F-2"]
        self.assertBlocked(r, "SUPPORT_WITHOUT_CLAIM")


class TestTraceRules(Base):
    def test_trace_needs_reason_matching_state(self):
        r = case3_with_attempts()
        r["sources"][1]["unusable_reasons"] = []
        self.assertBlocked(r, "TRACE_REASON_MISSING")
        r = case3_with_attempts()
        r["sources"][1]["unusable_reasons"] = ["sdílená rodina"]
        self.assertBlocked(r, "TRACE_REASON_MISMATCH")
        r = case3_with_attempts()
        r["sources"][2]["unusable_reasons"] = ["jen abstrakt"]   # F-6 je nedostupný
        self.assertBlocked(r, "TRACE_REASON_MISMATCH")

    def test_trace_needs_gap_and_attempt(self):
        r = case3_with_attempts()
        r["gaps"] = [g for g in r["gaps"] if g["source_id"] != "F-5"]
        self.assertBlocked(r, "TRACE_NO_GAP")
        r = case3_with_attempts()
        r["gaps"][0]["attempts"] = []
        self.assertBlocked(r, "TRACE_NO_ATTEMPT")
        r = case3_with_attempts()
        del r["gaps"][1]["attempts"]
        self.assertBlocked(r, "TRACE_NO_ATTEMPT")

    def test_attempt_must_be_free_and_consistent(self):
        r = case3_with_attempts()
        r["gaps"][0]["attempts"][0]["free_route"] = False
        self.assertBlocked(r, "ATTEMPT_NOT_FREE")
        r = case3_with_attempts()
        r["gaps"][0]["attempts"][0]["outcome"] = "získáno"
        self.assertBlocked(r, "ATTEMPT_RESOLVED_CONFLICT")

    def test_gap_without_description(self):
        r = case3_with_attempts()
        r["gaps"][0]["has_description"] = False
        self.assertBlocked(r, "GAP_INCOMPLETE")

    def test_no_support_requires_documented_gap(self):
        r = case3_with_attempts()
        r["claims"] = [c for c in r["claims"] if c["relation"] != "supports"]
        r["sources"] = [s for s in r["sources"] if s["use"] == "trace"]
        r["gaps"] = []
        self.assertBlocked(r, "NO_SUPPORT_NO_GAP")


class TestContradictionRules(Base):
    def test_single_side_is_not_a_contradiction(self):
        r = contradiction_case()
        r["claims"][0]["relation"] = "context"
        self.assertBlocked(r, "CONTRADICTION_SINGLE_SIDE")

    def test_unverified_or_abstract_side_is_not_a_real_contradiction(self):
        r = contradiction_case()
        del r["claims"][1]["verified_by"]
        self.assertBlocked(r, "CONTRADICTION_SIDE_INVALID")
        r = contradiction_case()
        r["sources"][1]["access_level"] = "abstract"
        self.assertBlocked(r, "CONTRADICTION_SIDE_INVALID")
        r = contradiction_case()
        r["claims"][1].update(species_tested="SP-B", species_match="ne")
        self.assertBlocked(r, "CONTRADICTION_SIDE_INVALID")

    def test_trace_cannot_be_second_side(self):
        r = case3_with_attempts()
        r["claims"][0]["relation"] = "contradicts"
        r["claims"][1]["relation"] = "contradicts"
        self.assertBlocked(r, "TRACE_AS_CONTRADICTION_SIDE", "CONTRADICTION_SINGLE_SIDE")

    def test_two_claims_of_one_source_are_one_side(self):
        r = contradiction_case()
        r["claims"][1]["source_id"] = "F-1"
        self.assertBlocked(r, "CONTRADICTION_SINGLE_SIDE")


class TestVerifierLinkedToChecker(Base):
    """T015: verified_by u podpory a strany rozporu musí odpovídat check.checker_id."""

    def test_other_verifier_than_checker_on_ordinary_support(self):
        for i in (0, 1):
            r = case1()
            r["claims"][i]["verified_by"] = "K2"      # v poli F je K1
            res = self.assertBlocked(r, "CLAIM_VERIFIER_MISMATCH")
            self.assertEqual([b["path"] for b in res["blockers"]
                              if b["code"] == "CLAIM_VERIFIER_MISMATCH"],
                             [f"record.claims[{i}]"])

    def test_other_verifier_on_each_side_of_former_valid_contradiction(self):
        self.assertReady(contradiction_case())
        for i in (0, 1):
            r = contradiction_case()
            r["claims"][i]["verified_by"] = "K2"
            res = self.assertBlocked(r, "CLAIM_VERIFIER_MISMATCH")
            self.assertNotIn("INFO_CONTRADICTION_FOR_REVIEW", res["info"])
            self.assertEqual(res["info"], [])

    def test_missing_or_invalid_checker_id(self):
        for v in ("delete", None, "", "  ", "špatné id!", 5, ["K1"]):
            r = case1()
            if v == "delete":
                del r["check"]["checker_id"]
            else:
                r["check"]["checker_id"] = v
            res = self.assertBlocked(r)
            self.assertIn("CLAIM_VERIFIER_MISMATCH", codes(res), v)

    def test_missing_or_invalid_checker_blocks_contradiction_too(self):
        r = contradiction_case()
        del r["check"]["checker_id"]
        res = self.assertBlocked(r, "CLAIM_VERIFIER_MISMATCH")
        self.assertEqual(res["info"], [])

    def test_author_as_checker_and_as_verifier(self):
        r = case1()
        r["check"]["checker_id"] = "P1"
        self.assertBlocked(r, "CHECK_SAME_PERSON")
        r = case1()
        r["claims"][0]["verified_by"] = "P1"          # autor jako ověřovatel, kontrolor K1
        self.assertBlocked(r, "SUPPORT_UNVERIFIED")
        r = case1()
        for c in r["claims"]:
            c["verified_by"] = "P1"
        r["check"]["checker_id"] = "P1"
        self.assertBlocked(r, "CHECK_SAME_PERSON", "SUPPORT_UNVERIFIED")

    def test_missing_verifier_stays_unverified_not_mismatch(self):
        r = case1()
        del r["claims"][0]["verified_by"]
        res = self.assertBlocked(r, "SUPPORT_UNVERIFIED")
        self.assertNotIn("CLAIM_VERIFIER_MISMATCH", codes(res))

    def test_positive_support_and_real_contradiction_with_k1(self):
        self.assertReady(case1())
        self.assertReady(contradiction_case())

    def test_documented_trace_needs_no_verifier(self):
        r = case3_with_attempts()
        self.assertNotIn("verified_by", r["claims"][1])
        res = self.assertReady(r)
        self.assertIn("INFO_TRACES_WITH_DOCUMENTED_GAP", res["info"])

    def test_ids_never_echoed(self):
        r = case1()
        r["claims"][0]["verified_by"] = "ZZ9"
        r["check"]["checker_id"] = "QQ8"
        res = hc.check(r)
        text = json.dumps(res, ensure_ascii=False)
        for forbidden in ("ZZ9", "QQ8", "P1", "R1", "C1", "SP-A", "F-1"):
            self.assertNotIn(forbidden, text)


class TestContradictionDocumentation(Base):
    """T016: skutečný rozpor se předává jen s dokladem v poli E (podmínka f)."""

    def blocked(self, r, *c):
        res = self.assertBlocked(r, *c)
        self.assertEqual(res["info"], [])
        self.assertNotIn("INFO_CONTRADICTION_FOR_REVIEW", json.dumps(res))
        return res

    def test_two_eligible_claims_without_documentation_are_blocked(self):
        for mode in ("delete", None, []):
            r = contradiction_case()
            if mode == "delete":
                del r["contradictions"]
            else:
                r["contradictions"] = mode
            self.blocked(r, "CONTRADICTION_UNDOCUMENTED")

    def test_general_gap_or_marking_is_not_documentation(self):
        r = contradiction_case()
        del r["contradictions"]
        r["gaps"] = [{"gap_id": "G1", "code": "rozpor nelze posoudit", "has_description": True}]
        self.blocked(r, "CONTRADICTION_UNDOCUMENTED")

    def test_documentation_without_code_or_description(self):
        r = contradiction_case()
        del r["contradictions"][0]["code"]
        self.blocked(r, "FIELD_MISSING")
        r = contradiction_case()
        r["contradictions"][0]["code"] = "libovolný text"
        self.blocked(r, "FIELD_VALUE")
        r = contradiction_case()
        r["contradictions"][0]["has_description"] = False
        self.blocked(r, "CONTRADICTION_DOC_INCOMPLETE")
        r = contradiction_case()
        del r["contradictions"][0]["has_description"]
        self.blocked(r, "FIELD_MISSING")

    def test_unknown_or_malformed_reference(self):
        for k in ("supports_claim_id", "contradicts_claim_id"):
            r = contradiction_case()
            r["contradictions"][0][k] = "T99"
            self.blocked(r, "CONTRADICTION_REF_UNKNOWN")
            r = contradiction_case()
            r["contradictions"][0][k] = "špatné id!"
            self.blocked(r, "ID_FORMAT")
            r = contradiction_case()
            del r["contradictions"][0][k]
            self.blocked(r, "FIELD_MISSING")

    def test_same_source_twice(self):
        r = contradiction_case()
        r["claims"].append(clm("T3", "F-1", relation="contradicts", family="FAM-1",
                               finding="serious_harm"))
        r["contradictions"] = [doc("X1", "T1", "T3"), doc("X2", "T1", "T2")]
        self.blocked(r, "CONTRADICTION_SAME_SOURCE")

    def test_mere_trace_is_not_documentation(self):
        r = case3_with_attempts()
        r["claims"][1]["relation"] = "contradicts"      # stopa z abstraktu jako strana
        r["contradictions"] = [doc("X1", "T4", "T5")]
        self.blocked(r, "TRACE_AS_CONTRADICTION_SIDE")
        r = case3_with_attempts()                      # odkaz na stopu s vztahem context
        r["contradictions"] = [doc("X1", "T4", "T5")]
        self.blocked(r, "CONTRADICTION_REF_WRONG_TYPE")

    def test_wrong_side_types(self):
        r = contradiction_case()
        r["contradictions"] = [doc("X1", "T2", "T1")]               # prohozené strany
        self.blocked(r, "CONTRADICTION_REF_WRONG_TYPE", "CONTRADICTION_UNDOCUMENTED")
        r = contradiction_case()
        r["contradictions"] = [doc("X1", "T1", "T1")]               # dvakrát supports
        self.blocked(r, "CONTRADICTION_REF_WRONG_TYPE")
        r = contradiction_case()
        r["claims"][0]["relation"] = "contradicts"
        r["contradictions"] = [doc("X1", "T2", "T2")]               # dvakrát contradicts
        self.blocked(r, "CONTRADICTION_REF_WRONG_TYPE")

    def test_verifier_mismatch_on_either_side(self):
        for i in (0, 1):
            r = contradiction_case()
            r["claims"][i]["verified_by"] = "K2"
            self.blocked(r, "CLAIM_VERIFIER_MISMATCH", "CONTRADICTION_SIDE_INVALID")

    def test_inexact_side_is_invalid_in_documentation(self):
        r = contradiction_case()
        r["claims"][0].update(form_match="částečně")
        self.blocked(r, "CONTRADICTION_SIDE_INVALID")
        r = contradiction_case()
        r["sources"][0]["access_level"] = "abstract"
        self.blocked(r, "CONTRADICTION_SIDE_INVALID")

    def test_uncovered_contradicting_claim(self):
        r = three_source_contradiction()
        res = self.blocked(r, "CONTRADICTION_UNDOCUMENTED")
        self.assertEqual([b["path"] for b in res["blockers"]
                          if b["code"] == "CONTRADICTION_UNDOCUMENTED"], ["record.claims[2]"])

    def test_every_contradicting_claim_needs_its_pair(self):
        r = three_source_contradiction()
        r["contradictions"].append(doc("X2", "T1", "T3"))
        res = self.assertReady(r)
        self.assertIn("INFO_CONTRADICTION_FOR_REVIEW", res["info"])

    def test_complete_pair_ready_without_verdict(self):
        res = self.assertReady(contradiction_case())
        flat = json.dumps(res, ensure_ascii=False)
        for forbidden in ("verdict", "zelená", "oranžová", "červená", "šedá"):
            self.assertNotIn(forbidden, flat)

    def test_no_artificial_documentation_for_records_without_contradiction(self):
        self.assertReady(case1())
        self.assertReady(case3_with_attempts())
        for v in ([],):
            r = case1()
            r["contradictions"] = v
            self.assertReady(r)

    def test_documentation_without_any_contradicting_claim(self):
        r = case1()
        r["contradictions"] = [doc("X1", "T1", "T2")]
        self.blocked(r, "CONTRADICTION_REF_WRONG_TYPE")

    def test_duplicate_id_unknown_key_note_and_no_echo(self):
        r = three_source_contradiction()
        r["contradictions"].append(doc("X1", "T1", "T3"))
        self.blocked(r, "DUPLICATE_ID")
        r = contradiction_case()
        r["contradictions"][0]["extra"] = 1
        self.blocked(r, "FIELD_UNKNOWN")
        r = contradiction_case()
        r["contradictions"][0]["note"] = SECRET
        res = self.blocked(r, "NOTE_IN_RECORD")
        self.assertNotIn(SECRET, json.dumps(res, ensure_ascii=False))
        r = contradiction_case()
        r["contradictions"][0]["code"] = SECRET
        r["contradictions"][0]["supports_claim_id"] = SECRET + "!"
        res = hc.check(r)
        self.assertFalse(res["ready_for_handover"])
        self.assertNotIn(SECRET, json.dumps(res, ensure_ascii=False))

    def test_valid_looking_ids_are_never_echoed(self):
        for k in ("supports_claim_id", "contradicts_claim_id"):
            r = contradiction_case()
            r["contradictions"][0][k] = "ZZ9"           # platný tvar, ale neexistuje
            res = self.blocked(r, "CONTRADICTION_REF_UNKNOWN")
            text = json.dumps(res, ensure_ascii=False)
            for forbidden in ("ZZ9", "X1", "T1", "T2", "F-1", "F-2", "K1", "P1"):
                self.assertNotIn(forbidden, text)

    def test_input_not_mutated_and_no_recommendation_when_blocked(self):
        r = contradiction_case()
        del r["contradictions"]
        before = copy.deepcopy(r)
        res = hc.check(r)
        self.assertEqual(r, before)
        self.assertFalse(res["ready_for_handover"])
        self.assertEqual(res["info"], [])


class TestIndependenceAndCheck(Base):
    def test_unknown_independence_needs_reason(self):
        r = case1()
        r["independence"] = {"status": "nelze určit", "reason_recorded": False}
        self.assertBlocked(r, "INDEPENDENCE_UNKNOWN_NO_REASON")
        r["independence"]["reason_recorded"] = True
        self.assertReady(r)

    def test_claimed_independence_needs_families(self):
        r = case1()
        del r["claims"][0]["family"]
        self.assertBlocked(r, "INDEPENDENCE_UNSUPPORTED")
        r = case1()
        r["claims"][1]["family"] = "FAM-1"
        self.assertBlocked(r, "INDEPENDENCE_SHARED_FAMILY")

    def test_check_dates_and_outcome(self):
        r = case1()
        r["check"]["date"] = "2026-12-11"
        self.assertBlocked(r, "CHECK_BEFORE_ACCESS")
        r = case1()
        r["check"]["outcome"] = "ne"
        self.assertBlocked(r, "CHECK_OUTCOME_NEGATIVE")

    def test_status_and_owner(self):
        for st in hc.STATUSES:
            r = case1()
            r["status"] = st
            if st == "vráceno_k_doplnění":
                r["return_reason"] = "pole neúplná"
            if st == "zdroje_zkontrolovány":
                self.assertReady(r)
            else:
                self.assertBlocked(r, "STATUS_NOT_SOURCE_CHECKED")
        for v in (None, "", "  "):
            r = case1()
            r["next_owner"] = v
            self.assertBlocked(r, "NEXT_OWNER_MISSING")

    def test_return_reason_rules(self):
        r = case1()
        r["status"] = "vráceno_k_doplnění"
        self.assertBlocked(r, "RETURN_REASON_MISSING")
        r = case1()
        r["return_reason"] = "pole neúplná"
        self.assertBlocked(r, "RETURN_REASON_UNEXPECTED")
        r = case1()
        r["status"] = "vráceno_k_doplnění"
        r["return_reason"] = "libovolný text"
        self.assertBlocked(r, "FIELD_VALUE")


def delete_path(rec, path):
    cur = rec
    for p in path[:-1]:
        cur = cur[p]
    del cur[path[-1]]


class TestMissingAndMalformed(Base):
    def test_every_required_field_missing_blocks(self):
        paths = [(k,) for k in hc.TOP_REQUIRED]
        for k in hc.SOURCE_KEYS:
            paths.append(("sources", 0, k))
        for k in hc.CLAIM_KEYS:
            paths.append(("claims", 0, k))
        for k in hc.INDEP_KEYS:
            paths.append(("independence", k))
        for k in hc.CHECK_KEYS:
            paths.append(("check", k))
        for p in paths:
            r = case1()
            delete_path(r, p)
            res = hc.check(r)
            self.assertFalse(res["ready_for_handover"], p)
            self.assertNotIn("INTERNAL_ERROR", codes(res), p)

    def test_gap_and_attempt_required_fields(self):
        for k in hc.GAP_KEYS:
            r = case3_with_attempts()
            del r["gaps"][0][k]
            self.assertFalse(hc.check(r)["ready_for_handover"], k)
        for k in hc.ATTEMPT_KEYS:
            r = case3_with_attempts()
            del r["gaps"][0]["attempts"][0][k]
            self.assertFalse(hc.check(r)["ready_for_handover"], k)

    def test_empty_and_wrong_type_values_block(self):
        bad_values = [None, "", [], {}, 5, True, "x" * 300]
        targets = [("species_id",), ("form_id",), ("prepared_by",), ("status",),
                   ("sources",), ("claims",), ("check",), ("independence",),
                   ("sources", 0), ("claims", 0), ("sources", 0, "access_level"),
                   ("claims", 0, "relation"), ("check", "date")]
        for t in targets:
            for v in bad_values:
                r = case1()
                cur = r
                for p in t[:-1]:
                    cur = cur[p]
                cur[t[-1]] = v
                res = hc.check(r)
                self.assertFalse(res["ready_for_handover"], (t, v))
                self.assertNotIn("INTERNAL_ERROR", codes(res), (t, v))

    def test_unknown_fields_and_enum_values(self):
        r = case1()
        r["extra"] = 1
        self.assertBlocked(r, "FIELD_UNKNOWN")
        r = case1()
        r["sources"][0]["access_level"] = "full-text"
        self.assertBlocked(r, "FIELD_VALUE")
        r = case1()
        r["claims"][0]["finding"] = "safe"
        self.assertBlocked(r, "FIELD_VALUE")
        r = case1()
        r["claims"][0]["source_id"] = "F-99"
        self.assertBlocked(r, "CLAIM_UNKNOWN_SOURCE")

    def test_duplicates_and_bad_dates(self):
        r = case1()
        r["sources"][1]["source_id"] = "F-1"
        self.assertBlocked(r, "DUPLICATE_ID")
        r = case1()
        r["sources"][0]["date_accessed"] = "12.12.2026"
        self.assertBlocked(r, "DATE_FORMAT")
        r = case1()
        r["sources"][0]["date_accessed"] = "2026-02-30"
        self.assertBlocked(r, "DATE_FORMAT")

    def test_incomplete_source_and_claim_fields(self):
        for k in ("has_title", "has_origin", "has_url_or_doi"):
            r = case1()
            r["sources"][0][k] = False
            self.assertBlocked(r, "SOURCE_INCOMPLETE")
        for k in ("has_summary", "has_locator"):
            r = case1()
            r["claims"][0][k] = False
            self.assertBlocked(r, "CLAIM_INCOMPLETE")

    def test_non_object_inputs(self):
        for v in (None, [], "x", 5, True):
            res = hc.check(v)
            self.assertFalse(res["ready_for_handover"])
            self.assertIn("INPUT_NOT_OBJECT", codes(res))

    def test_empty_object_blocks_not_defaulted(self):
        res = hc.check({})
        self.assertFalse(res["ready_for_handover"])
        self.assertIn("FIELD_MISSING", codes(res))

    def test_random_mutations_never_crash_and_never_ready_by_accident(self):
        rnd = random.Random(20261212)
        junk = [None, "", "špatná hodnota!", 0, -1, 3.5, [], {}, [1], {"a": 1}, True, False]
        def paths(o, pre=()):
            yield pre
            if isinstance(o, dict):
                for k, v in o.items():
                    yield from paths(v, pre + (k,))
            elif isinstance(o, list):
                for i, v in enumerate(o):
                    yield from paths(v, pre + (i,))
        bases = [case1(), contradiction_case()]
        allp = [(i, p) for i, b in enumerate(bases) for p in paths(b) if p]
        for _ in range(1200):
            bi, p = rnd.choice(allp)
            base = bases[bi]
            r = copy.deepcopy(base)
            cur = r
            for k in p[:-1]:
                cur = cur[k]
            cur[p[-1]] = rnd.choice(junk)
            res = hc.check(r)
            self.assertNotIn("INTERNAL_ERROR", codes(res), p)
            if res["ready_for_handover"]:
                # „připraveno“ smí zůstat jen tehdy, když náhodná změna vstup vůbec nezměnila
                # výjimky: pole bez vlivu na výsledek
                if p == ("independence", "reason_recorded") and r[p[0]][p[1]] is False:
                    continue   # důvod se vyžaduje jen u „nelze určit“, ne u „ano“
                if bi == 1 and p == ("claims", 1, "family"):
                    continue   # rodina strany contradicts se do nezávislosti podpor nepočítá
                self.assertEqual(r, base, p)


class TestResultContract(Base):
    def test_internal_error_is_blocking_never_ready(self):
        original = hc._check
        try:
            def boom(ctx, rec):
                raise RuntimeError("simulovaná chyba")
            hc._check = boom
            res = hc.check(case1())
        finally:
            hc._check = original
        self.assertFalse(res["ready_for_handover"])
        self.assertIn("INTERNAL_ERROR", codes(res))
        self.assertNotIn("simulovaná", json.dumps(res, ensure_ascii=False))

    def test_all_emitted_codes_are_registered_and_documented(self):
        seen = set()
        for rec in (case1(), case2(), case3(), case3_with_attempts(), contradiction_case(), {}):
            res = hc.check(rec)
            seen |= codes(res) | set(res["info"]) | set(res["manual_checks"])
        for c in seen:
            self.assertIn(c, hc.CODES)
        for c, text in hc.CODES.items():
            self.assertRegex(c, r"^[A-Z_]+$")
            self.assertTrue(text)

    def test_result_is_deterministic_and_json_serialisable(self):
        a = hc.check(case3())
        b = hc.check(copy.deepcopy(case3()))
        self.assertEqual(a, b)
        json.dumps(a, ensure_ascii=False)
        self.assertEqual(a["blockers"], sorted(a["blockers"], key=lambda x: (x["code"], x["path"])))

    def test_scope_states_not_a_safety_assessment(self):
        res = hc.check(case1())
        self.assertIn("není posouzení bezpečnosti", res["scope"])
        self.assertNotIn("verdict", res)


class TestCli(unittest.TestCase):
    def run_cli(self, data):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "in.json")
            with open(p, "w", encoding="utf-8") as f:
                f.write(data if isinstance(data, str) else json.dumps(data))
            return subprocess.run([sys.executable, os.path.join(ROOT, "tools", "pilot_handoff_check.py"), p],
                                  capture_output=True, text=True)

    def test_exit_codes(self):
        self.assertEqual(self.run_cli(case1()).returncode, 0)
        self.assertEqual(self.run_cli(case2()).returncode, 1)
        self.assertEqual(self.run_cli("{nevalidni").returncode, 2)
        p = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "pilot_handoff_check.py")],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)

    def test_cli_does_not_write_files(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "in.json")
            with open(p, "w", encoding="utf-8") as f:
                json.dump(case1(), f)
            before = set(os.listdir(d))
            subprocess.run([sys.executable, os.path.join(ROOT, "tools", "pilot_handoff_check.py"), p],
                           capture_output=True, text=True)
            self.assertEqual(set(os.listdir(d)), before)


if __name__ == "__main__":
    unittest.main(verbosity=1)
