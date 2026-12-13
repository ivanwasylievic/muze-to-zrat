"""Run the five fixed fictional handoff cases. No files or actual cases are accepted."""
import sys

sys.dont_write_bytecode = True
from pilot_handoff_check import check


def _source(index, access="full_text"):
    return dict(source_id=f"F-{index}", source_type="vet_reference",
                access_level=access, date_accessed="2026-12-12",
                has_title=True, has_origin=True, has_url_or_doi=True,
                use="support" if access == "full_text" else "trace",
                unusable_reasons=[] if access == "full_text" else ["jen abstrakt"])


def _claim(index, relation="supports", verified=True):
    claim = dict(claim_id=f"C-{index}", source_id=f"F-{index}",
                 finding="inconclusive", evidence_kind="review",
                 species_tested="SP-A", form_tested="PF-01",
                 species_match="ano", form_match="ano",
                 has_summary=True, has_locator=True, relation=relation)
    if verified:
        claim["verified_by"] = "K1"
    return claim


def _record():
    return dict(case_id="DRY-1", version=1, species_id="SP-A", form_id="PF-01",
                prepared_by="P1", status="zdroje_zkontrolovány", next_owner="R1",
                work_note_separate=True, sources=[_source(1)], claims=[_claim(1)],
                independence={"status": "nelze určit", "reason_recorded": True},
                gaps=[], check={"checker_id": "K1", "date": "2026-12-12",
                                "outcome": "ano"})


def _cases():
    draft = _record()
    draft.update(species_id="SP-B", status="koncept", sources=[], claims=[])
    trace = _record()
    trace.update(status="vráceno_k_doplnění", return_reason="pokusy nezapsány")
    trace["sources"].append(_source(2, "abstract"))
    trace["claims"].append(_claim(2, "context", False))
    trace["gaps"].append(dict(gap_id="G1", code="jen neověřená stopa",
                              has_description=True, source_id="F-2"))
    conflict = _record()
    conflict["sources"].append(_source(2))
    conflict["claims"].append(_claim(2, "contradicts"))
    conflict["contradictions"] = [dict(contradiction_id="X1", code="opačné zjištění",
        has_description=True, supports_claim_id="C-1", contradicts_claim_id="C-2")]
    undocumented = dict(conflict)
    del undocumented["contradictions"]
    return (
        ("zaklad", _record(), True, set(), set()),
        ("jiny_druh", draft, False, {"SOURCES_MISSING", "CLAIMS_MISSING", "STATUS_NOT_SOURCE_CHECKED"}, set()),
        ("stopa_bez_pokusu", trace, False, {"TRACE_NO_ATTEMPT", "STATUS_NOT_SOURCE_CHECKED"}, set()),
        ("rozpor_dolozen", conflict, True, set(), {"INFO_CONTRADICTION_FOR_REVIEW"}),
        ("rozpor_nedolozen", undocumented, False, {"CONTRADICTION_UNDOCUMENTED"}, set()),
    )


def main(args, validator=check):
    if args:
        print("Příkaz nepřijímá žádné argumenty ani vstupy.", file=sys.stderr)
        return 2
    print("Smyšlené cvičení. Skutečný pilot neproběhl; M1–M9 nejsou měřeny.")
    ready = blocked = errors = 0
    cases = _cases()
    for name, rec, expected_ready, expected_codes, expected_info in cases:
        try:
            result = validator(rec)
            state = result["ready_for_handover"]
            codes = {entry["code"] for entry in result["blockers"]}
            info = set(result["info"])
            if type(state) is not bool or "INTERNAL_ERROR" in codes:
                raise ValueError
            ready += state
            blocked += not state
            match = state == expected_ready and codes == expected_codes and info == expected_info
            errors += not match
            # Emit only predeclared labels/codes, never unexpected return strings.
            if match:
                print(name, "formálně připraveno" if state else "blokováno",
                      ",".join(sorted(expected_codes | expected_info)) or "-")
            else:
                print(name, "ODCHYLKA")
        except Exception:
            errors += 1
            print(name, "CHYBA_KONTROLY")
    print(f"Scénáře: {len(cases)}; formálně připraveno: {ready}; blokováno: {blocked}; odchylky: {errors}")
    return int(errors != 0)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
