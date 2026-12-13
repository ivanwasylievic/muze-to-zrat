#!/usr/bin/env python3
"""Formální kontrola připravenosti podkladu k předání (protokol 0.2, podmínky a-h).

Co to JE: malá kontrola struktury a vnitřní shody záznamu podle `docs/PILOT_PROTOCOL.md`
0.2, jen standardní knihovna Pythonu, bez internetu, bez databáze, bez zápisu kamkoli.
Vstup je strukturovaný slovník (v testech syntetický). Výstup je seznam stabilních kódů.

Co to NENÍ: posouzení bezpečnosti, veterinární rozhodnutí, verdikt, publikace ani export.
Výsledek `ready_for_handover=True` říká jen „formální podmínky a-h jsou splněny“.
Nic nepřebírá z výchozích hodnot: chybějící, neznámý, nesprávně typovaný nebo rozporný
vstup je vždy blokující důvod. Do výstupu se nikdy neopisují hodnoty ze vstupu (ani
poznámky), jen kódy a cesty tvořené názvy polí a pořadovými čísly.

Strojově nelze ověřit (výstup to vždy uvádí jako `manual_checks`): pravdivost tvrzení,
skutečnou existenci zdroje, skutečnou nezávislost důkazů, skutečnou identitu osob
a kvalifikaci veterináře. Kontrola jen porovnává zadané identifikátory.

Doklad rozporu (pole E). Je-li některé tvrzení ve vztahu `contradicts`, musí záznam
obsahovat volitelný klíč `contradictions` se seznamem dokladů tvaru

    {"contradiction_id": "X1",              # identifikátor dokladu
     "code": "opačné zjištění",            # jeden z CONTRADICTION_CODES (formální štítek)
     "has_description": true,               # popis existuje; text se sem NEUKLÁDÁ
     "supports_claim_id": "T1",             # tvrzení ve vztahu `supports`
     "contradicts_claim_id": "T2"}          # tvrzení ve vztahu `contradicts`, jiný zdroj

Odkazy musí mířit na existující tvrzení správného typu ze dvou různých zdrojů; obě strany
musí mít ověřený plný text, ověřovatele shodného s kontrolorem z pole F a přesný druh
i formu. Každé tvrzení `contradicts` musí být v některém dokladu. U záznamů bez rozporu se
klíč vynechá (nebo je prázdný seznam). Nástroj validuje jen formu a odkazy; zda si tvrzení
věcně odporují, neposuzuje.

Použití: python3 tools/pilot_handoff_check.py syntetický_vstup.json
Návratový kód: 0 = formálně připraveno, 1 = blokováno, 2 = nelze načíst vstup.
Do souboru nikdy nevkládejte skutečná data ani poznámky.
"""
import datetime
import json
import re
import sys

SCHEMA_VERSION = "0.1"
SCOPE = ("formální kontrola šablony předání (protokol 0.2); není posouzení bezpečnosti "
         "ani veterinární rozhodnutí; nic nezapisuje")

STATUSES = ("koncept", "ke_kontrole_zdroje", "vráceno_k_doplnění", "zdroje_zkontrolovány",
            "předáno_recenzentovi", "rozhodnuto_recenzentem")
SOURCE_TYPES = ("peer_reviewed", "vet_reference", "poison_centre", "nutrition_guideline",
                "official_database", "other")
ACCESS_LEVELS = ("full_text", "abstract", "snippet", "unavailable")
USES = ("support", "trace")
FINDINGS = ("serious_harm", "conditional_risk", "suitable", "no_harm_observed", "inconclusive")
EVIDENCE_KINDS = ("experimental", "case_report", "case_series", "review", "guideline",
                  "database_entry", "expert_statement")
MATCHES = ("ano", "ne", "částečně")
RELATIONS = ("supports", "contradicts", "context", "none")
INDEPENDENCE = ("ano", "ne", "nelze určit")
CHECK_OUTCOMES = ("ano", "ne", "část")
ATTEMPT_OUTCOMES = ("nezískáno", "získáno")
CONTRADICTION_CODES = ("opačné zjištění", "různá závažnost", "jiný")
GAP_CODES = ("chybí zdroj pro druh", "chybí zdroj pro formu", "jen neověřená stopa",
             "zdroj nedostupný", "rozpor nelze posoudit", "jiná")
UNUSABLE_REASONS = ("jen abstrakt", "útržek", "nedostupný", "typ other", "jiný druh",
                    "jiná forma", "neověřeno", "sdílená rodina", "jiný")
RETURN_REASONS = ("pole neúplná", "jen abstrakt", "nedostupný", "neověřeno",
                  "přiřazení nejasné", "pokusy nezapsány", "jiný")
ACCESS_REASON = {"abstract": "jen abstrakt", "snippet": "útržek", "unavailable": "nedostupný"}
TRACE_GAP_CODES = ("jen neověřená stopa", "zdroj nedostupný")
NOTE_KEYS = ("work_note", "note", "notes", "poznamka", "poznámka")

ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,40}$")

CODES = {
    # struktura vstupu
    "INPUT_NOT_OBJECT": "vstup není objekt",
    "FIELD_MISSING": "povinné pole chybí nebo je prázdné",
    "FIELD_TYPE": "pole má nesprávný typ",
    "FIELD_VALUE": "pole má hodnotu mimo povolenou množinu",
    "FIELD_UNKNOWN": "neznámé pole",
    "ID_FORMAT": "identifikátor nemá povolený tvar",
    "DATE_FORMAT": "datum není ve tvaru RRRR-MM-DD",
    "DUPLICATE_ID": "identifikátor se opakuje",
    "INTERNAL_ERROR": "kontrola selhala, výsledek nelze použít",
    # a)
    "SOURCES_MISSING": "žádný zdroj v poli A",
    "CLAIMS_MISSING": "žádné tvrzení v poli B",
    "SOURCE_INCOMPLETE": "pole A zdroje není úplné",
    "CLAIM_INCOMPLETE": "pole B tvrzení není úplné (shrnutí nebo místo ve zdroji)",
    "CLAIM_UNKNOWN_SOURCE": "tvrzení odkazuje na neexistující zdroj",
    "SUPPORT_WITHOUT_CLAIM": "zdroj použitý jako podpora nemá žádné tvrzení",
    # b)
    "SUPPORT_NOT_FULL_TEXT": "podpora bez plného textu",
    "SUPPORT_UNVERIFIED": "podpora bez ověření jinou osobou než autor",
    "CLAIM_VERIFIER_MISMATCH": "ověřovatel tvrzení neodpovídá platnému kontrolorovi v poli F",
    "SUPPORT_HAS_TRACE_REASON": "podpora má uveden důvod nepoužitelnosti",
    "TRACE_AS_SUPPORT": "neověřená stopa zapsána jako podpora",
    "TRACE_AS_CONTRADICTION_SIDE": "neověřená stopa zapsána jako strana rozporu",
    "TRACE_REASON_MISSING": "neověřená stopa bez kódu důvodu",
    "TRACE_REASON_MISMATCH": "kód důvodu neodpovídá stavu zdroje",
    "TRACE_NO_GAP": "neověřená stopa bez zapsané mezery",
    "TRACE_NO_ATTEMPT": "u stopy není zapsán pokus o získání plného textu",
    "ATTEMPT_NOT_FREE": "pokus o získání nebyl bezplatnou cestou",
    "ATTEMPT_RESOLVED_CONFLICT": "pokus uvádí získání, ale zdroj stále není plný text",
    # c)
    "CHECK_SAME_PERSON": "kontrola zdroje má stejný identifikátor jako příprava",
    "CHECK_BEFORE_ACCESS": "kontrola je datována před datem přístupu ke zdroji",
    "CHECK_OUTCOME_NEGATIVE": "kontrola zdroje skončila negativně",
    # d)
    "SUPPORT_SPECIES_MISMATCH": "podpora pro jiný nebo neurčený druh",
    "SUPPORT_FORM_MISMATCH": "podpora pro jinou nebo neurčenou formu",
    "MATCH_INCONSISTENT": "uvedená shoda druhu či formy odporuje identifikátorům",
    # e)
    "INDEPENDENCE_UNSUPPORTED": "nezávislost uvedena bez rodiny důkazů u každé podpory",
    "INDEPENDENCE_SHARED_FAMILY": "různé podpory sdílejí rodinu důkazů",
    "INDEPENDENCE_UNKNOWN_NO_REASON": "„nelze určit“ bez zapsaného důvodu",
    # f)
    "GAP_INCOMPLETE": "mezera bez popisu",
    "NO_SUPPORT_NO_GAP": "žádná podpora a žádná zapsaná mezera",
    "CONTRADICTION_SINGLE_SIDE": "rozpor nemá dvě strany z různých zdrojů",
    "CONTRADICTION_SIDE_INVALID": "strana rozporu nemá ověřený plný text a přesné přiřazení",
    "CONTRADICTION_UNDOCUMENTED": "tvrzení contradicts nemá doklad rozporu v poli E",
    "CONTRADICTION_DOC_INCOMPLETE": "doklad rozporu nemá vyznačený popis",
    "CONTRADICTION_REF_UNKNOWN": "doklad rozporu odkazuje na neexistující tvrzení",
    "CONTRADICTION_REF_WRONG_TYPE": "odkaz v dokladu nemíří na tvrzení správného typu strany",
    "CONTRADICTION_SAME_SOURCE": "obě strany dokladu pocházejí ze stejného zdroje",
    # g) a J
    "RESERVED_PREFILLED": "pole vyhrazené recenzentovi (G nebo H) je předvyplněno",
    "NOTE_IN_RECORD": "pracovní poznámka je uvnitř záznamu",
    "NOTE_NOT_SEPARATED": "pracovní poznámka není potvrzena jako oddělená",
    # h)
    "STATUS_NOT_SOURCE_CHECKED": "stav práce není zdroje_zkontrolovány",
    "NEXT_OWNER_MISSING": "není určen vlastník dalšího kroku",
    "RETURN_REASON_MISSING": "stav vráceno_k_doplnění bez kódu důvodu",
    "RETURN_REASON_UNEXPECTED": "kód důvodu vrácení u stavu, který není vrácením",
    # ručně
    "MANUAL_CLAIM_TRUTH": "pravdivost tvrzení musí posoudit člověk",
    "MANUAL_SOURCE_EXISTENCE": "existenci a obsah zdroje musí ověřit člověk",
    "MANUAL_TRUE_INDEPENDENCE": "skutečnou nezávislost důkazů musí posoudit člověk",
    "MANUAL_IDENTITY": "skutečnou identitu osob kontrola neověřuje, porovnává jen zadaná ID",
    "MANUAL_REVIEWER_QUALIFICATION": "kvalifikaci veterinárního recenzenta musí ověřit koordinátor",
    # informace
    "INFO_CONTRADICTION_FOR_REVIEW": "předává se jako rozpor ke zhodnocení, bez verdiktu",
    "INFO_TRACES_WITH_DOCUMENTED_GAP": "předává se s neověřenou stopou a zapsanou mezerou",
}

MANUAL_CHECKS = ("MANUAL_CLAIM_TRUTH", "MANUAL_SOURCE_EXISTENCE", "MANUAL_TRUE_INDEPENDENCE",
                 "MANUAL_IDENTITY", "MANUAL_REVIEWER_QUALIFICATION")

TOP_REQUIRED = ("case_id", "version", "species_id", "form_id", "prepared_by", "status",
                "next_owner", "sources", "claims", "independence", "gaps", "check",
                "work_note_separate")
TOP_OPTIONAL = ("return_reason", "review", "result", "contradictions")
SOURCE_KEYS = ("source_id", "source_type", "access_level", "date_accessed", "has_title",
               "has_origin", "has_url_or_doi", "use", "unusable_reasons")
CLAIM_KEYS = ("claim_id", "source_id", "finding", "evidence_kind", "species_tested",
              "form_tested", "species_match", "form_match", "has_summary", "has_locator",
              "relation")
CLAIM_OPTIONAL = ("family", "verified_by")
INDEP_KEYS = ("status", "reason_recorded")
GAP_KEYS = ("gap_id", "code", "has_description")
GAP_OPTIONAL = ("source_id", "attempts")
CONTRA_KEYS = ("contradiction_id", "code", "has_description", "supports_claim_id",
               "contradicts_claim_id")
ATTEMPT_KEYS = ("date", "free_route", "outcome")
CHECK_KEYS = ("checker_id", "date", "outcome")
REVIEW_KEYS = ("reviewer", "qualification", "date", "decision", "valid_until")


class _Ctx:
    def __init__(self):
        self.blockers = set()
        self.info = set()

    def block(self, code, path):
        assert code in CODES, code
        self.blockers.add((code, path))


def _empty(v):
    return v is None or (isinstance(v, str) and v.strip() == "")


def _dict(ctx, v, path):
    if not isinstance(v, dict):
        ctx.block("FIELD_TYPE", path)
        return None
    return v


def _list(ctx, v, path):
    if not isinstance(v, list):
        ctx.block("FIELD_TYPE", path)
        return None
    return v


def _keys(ctx, d, path, required, optional=()):
    for k in required:
        if k not in d:
            ctx.block("FIELD_MISSING", f"{path}.{k}")
    for k in d:
        if k in required or k in optional:
            continue
        if isinstance(k, str) and k in NOTE_KEYS:
            ctx.block("NOTE_IN_RECORD", path)
        else:
            ctx.block("FIELD_UNKNOWN", f"{path}.<neznámé>")


def _id(ctx, d, k, path, optional=False):
    v = d.get(k)
    if _empty(v):
        if not optional:
            ctx.block("FIELD_MISSING", f"{path}.{k}")
        return None
    if not isinstance(v, str):
        ctx.block("FIELD_TYPE", f"{path}.{k}")
        return None
    if not ID_RE.match(v):
        ctx.block("ID_FORMAT", f"{path}.{k}")
        return None
    return v


def _enum(ctx, d, k, path, allowed):
    v = d.get(k)
    if _empty(v):
        ctx.block("FIELD_MISSING", f"{path}.{k}")
        return None
    if not isinstance(v, str):
        ctx.block("FIELD_TYPE", f"{path}.{k}")
        return None
    if v not in allowed:
        ctx.block("FIELD_VALUE", f"{path}.{k}")
        return None
    return v


def _bool(ctx, d, k, path):
    v = d.get(k)
    if v is None:
        ctx.block("FIELD_MISSING", f"{path}.{k}")
        return None
    if not isinstance(v, bool):
        ctx.block("FIELD_TYPE", f"{path}.{k}")
        return None
    return v


def _date(ctx, d, k, path):
    v = d.get(k)
    if _empty(v):
        ctx.block("FIELD_MISSING", f"{path}.{k}")
        return None
    if not isinstance(v, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        ctx.block("DATE_FORMAT", f"{path}.{k}")
        return None
    try:
        return datetime.date.fromisoformat(v)
    except ValueError:
        ctx.block("DATE_FORMAT", f"{path}.{k}")
        return None


def _reasons(ctx, d, k, path, allowed):
    v = d.get(k)
    if v is None:
        ctx.block("FIELD_MISSING", f"{path}.{k}")
        return None
    lst = _list(ctx, v, f"{path}.{k}")
    if lst is None:
        return None
    out = []
    for i, x in enumerate(lst):
        if not isinstance(x, str):
            ctx.block("FIELD_TYPE", f"{path}.{k}[{i}]")
        elif x not in allowed:
            ctx.block("FIELD_VALUE", f"{path}.{k}[{i}]")
        else:
            out.append(x)
    return out


def _check(ctx, rec):
    if not isinstance(rec, dict):
        ctx.block("INPUT_NOT_OBJECT", "record")
        return
    _keys(ctx, rec, "record", TOP_REQUIRED, TOP_OPTIONAL)
    _id(ctx, rec, "case_id", "record")
    ver = rec.get("version")
    if ver is None:
        ctx.block("FIELD_MISSING", "record.version")
    elif isinstance(ver, bool) or not isinstance(ver, int) or ver < 1:
        ctx.block("FIELD_VALUE", "record.version")
    species = _id(ctx, rec, "species_id", "record")
    form = _id(ctx, rec, "form_id", "record")
    preparer = _id(ctx, rec, "prepared_by", "record")
    status = _enum(ctx, rec, "status", "record", STATUSES)
    _id(ctx, rec, "next_owner", "record")
    if _empty(rec.get("next_owner")):
        ctx.block("NEXT_OWNER_MISSING", "record.next_owner")

    # h) stav a důvod vrácení
    if status is not None and status != "zdroje_zkontrolovány":
        ctx.block("STATUS_NOT_SOURCE_CHECKED", "record.status")
    rr = rec.get("return_reason")
    if status == "vráceno_k_doplnění":
        if _empty(rr):
            ctx.block("RETURN_REASON_MISSING", "record.return_reason")
        elif not isinstance(rr, str):
            ctx.block("FIELD_TYPE", "record.return_reason")
        elif rr not in RETURN_REASONS:
            ctx.block("FIELD_VALUE", "record.return_reason")
    elif not _empty(rr):
        ctx.block("RETURN_REASON_UNEXPECTED", "record.return_reason")

    # g) pole vyhrazená recenzentovi musí být prázdná; J oddělené
    review = rec.get("review")
    if review is not None:
        rd = _dict(ctx, review, "record.review")
        if rd is not None:
            for k in rd:
                if k not in REVIEW_KEYS:
                    ctx.block("FIELD_UNKNOWN", "record.review.<neznámé>")
                elif not _empty(rd[k]):
                    ctx.block("RESERVED_PREFILLED", f"record.review.{k}")
    if not _empty(rec.get("result")):
        ctx.block("RESERVED_PREFILLED", "record.result")
    if rec.get("work_note_separate") is not True:
        ctx.block("NOTE_NOT_SEPARATED", "record.work_note_separate")

    # kontrolor z pole F (jen se přečte; samotné pole se hodnotí níže)
    checker = None
    chk0 = rec.get("check")
    if isinstance(chk0, dict) and isinstance(chk0.get("checker_id"), str) \
            and ID_RE.match(chk0["checker_id"]):
        checker = chk0["checker_id"]

    # zdroje (A)
    sources = {}
    src_list = _list(ctx, rec.get("sources"), "record.sources") if "sources" in rec else None
    if src_list is not None and not src_list:
        ctx.block("SOURCES_MISSING", "record.sources")
    max_access = None
    for i, s in enumerate(src_list or []):
        p = f"record.sources[{i}]"
        sd = _dict(ctx, s, p)
        if sd is None:
            continue
        _keys(ctx, sd, p, SOURCE_KEYS)
        sid = _id(ctx, sd, "source_id", p)
        stype = _enum(ctx, sd, "source_type", p, SOURCE_TYPES)
        access = _enum(ctx, sd, "access_level", p, ACCESS_LEVELS)
        acc_date = _date(ctx, sd, "date_accessed", p)
        flags = [_bool(ctx, sd, k, p) for k in ("has_title", "has_origin", "has_url_or_doi")]
        if any(f is False for f in flags):
            ctx.block("SOURCE_INCOMPLETE", p)
        use = _enum(ctx, sd, "use", p, USES)
        reasons = _reasons(ctx, sd, "unusable_reasons", p, UNUSABLE_REASONS)
        if acc_date is not None and (max_access is None or acc_date > max_access):
            max_access = acc_date
        if sid is None:
            continue
        if sid in sources:
            ctx.block("DUPLICATE_ID", f"{p}.source_id")
            continue
        sources[sid] = {"path": p, "type": stype, "access": access, "use": use,
                        "reasons": reasons, "claims": []}

    # tvrzení (B) a přiřazení (C)
    claim_ids = set()
    claims = []
    clm_list = _list(ctx, rec.get("claims"), "record.claims") if "claims" in rec else None
    if clm_list is not None and not clm_list:
        ctx.block("CLAIMS_MISSING", "record.claims")
    for i, c in enumerate(clm_list or []):
        p = f"record.claims[{i}]"
        cd = _dict(ctx, c, p)
        if cd is None:
            continue
        _keys(ctx, cd, p, CLAIM_KEYS, CLAIM_OPTIONAL)
        cid = _id(ctx, cd, "claim_id", p)
        sid = _id(ctx, cd, "source_id", p)
        _enum(ctx, cd, "finding", p, FINDINGS)
        _enum(ctx, cd, "evidence_kind", p, EVIDENCE_KINDS)
        st = _id(ctx, cd, "species_tested", p)
        ft = _id(ctx, cd, "form_tested", p)
        sm = _enum(ctx, cd, "species_match", p, MATCHES)
        fm = _enum(ctx, cd, "form_match", p, MATCHES)
        summ = _bool(ctx, cd, "has_summary", p)
        loc = _bool(ctx, cd, "has_locator", p)
        rel = _enum(ctx, cd, "relation", p, RELATIONS)
        fam = _id(ctx, cd, "family", p, optional=True)
        ver_by = _id(ctx, cd, "verified_by", p, optional=True)
        if summ is False or loc is False:
            ctx.block("CLAIM_INCOMPLETE", p)
        if cid is not None:
            if cid in claim_ids:
                ctx.block("DUPLICATE_ID", f"{p}.claim_id")
            claim_ids.add(cid)
        # shoda uvedená vs. daná identifikátory
        if st is not None and species is not None:
            if (sm == "ano") != (st == species) and sm in ("ano", "ne"):
                ctx.block("MATCH_INCONSISTENT", f"{p}.species_match")
        if ft is not None and form is not None:
            if (fm == "ano") != (ft == form) and fm in ("ano", "ne"):
                ctx.block("MATCH_INCONSISTENT", f"{p}.form_match")
        by_other = ver_by is not None and preparer is not None and ver_by != preparer
        # doložené ověření: ověřovatel je kontrolor z pole F a není autor
        verified = by_other and checker is not None and ver_by == checker
        mismatch = by_other and not verified
        claim = {"path": p, "source_id": sid, "relation": rel, "sm": sm, "fm": fm,
                 "family": fam, "verified": verified, "by_other": by_other,
                 "mismatch": mismatch,
                 "consistent": not (st is None or ft is None or species is None or form is None
                                    or (sm == "ano") != (st == species)
                                    or (fm == "ano") != (ft == form))}
        claim["id"] = cid
        claims.append(claim)
        if sid is not None:
            if sid not in sources:
                ctx.block("CLAIM_UNKNOWN_SOURCE", f"{p}.source_id")
            else:
                sources[sid]["claims"].append(claim)

    # b) použití zdroje, stopy, mezery a pokusy (E)
    gaps = []
    gap_ids = set()
    gap_list = _list(ctx, rec.get("gaps"), "record.gaps") if "gaps" in rec else None
    for i, g in enumerate(gap_list or []):
        p = f"record.gaps[{i}]"
        gd = _dict(ctx, g, p)
        if gd is None:
            continue
        _keys(ctx, gd, p, GAP_KEYS, GAP_OPTIONAL)
        gid = _id(ctx, gd, "gap_id", p)
        if gid is not None:
            if gid in gap_ids:
                ctx.block("DUPLICATE_ID", f"{p}.gap_id")
            gap_ids.add(gid)
        code = _enum(ctx, gd, "code", p, GAP_CODES)
        if _bool(ctx, gd, "has_description", p) is False:
            ctx.block("GAP_INCOMPLETE", p)
        gsid = _id(ctx, gd, "source_id", p, optional=True)
        if gsid is not None and gsid not in sources:
            ctx.block("CLAIM_UNKNOWN_SOURCE", f"{p}.source_id")
        attempts = []
        if "attempts" in gd and gd["attempts"] is not None:
            al = _list(ctx, gd["attempts"], f"{p}.attempts")
            for j, a in enumerate(al or []):
                ap = f"{p}.attempts[{j}]"
                ad = _dict(ctx, a, ap)
                if ad is None:
                    continue
                _keys(ctx, ad, ap, ATTEMPT_KEYS)
                _date(ctx, ad, "date", ap)
                free = _bool(ctx, ad, "free_route", ap)
                out = _enum(ctx, ad, "outcome", ap, ATTEMPT_OUTCOMES)
                attempts.append({"path": ap, "free": free, "outcome": out})
        gaps.append({"path": p, "code": code, "source_id": gsid, "attempts": attempts})

    supports_total = 0
    for sid, s in sources.items():
        p = s["path"]
        access, use = s["access"], s["use"]
        cl = s["claims"]
        if use == "support":
            if s["reasons"]:
                ctx.block("SUPPORT_HAS_TRACE_REASON", p)
            if access is not None and access != "full_text":
                ctx.block("SUPPORT_NOT_FULL_TEXT", p)
            if not cl:
                ctx.block("SUPPORT_WITHOUT_CLAIM", p)
            for c in cl:
                if c["mismatch"]:
                    ctx.block("CLAIM_VERIFIER_MISMATCH", c["path"])
                elif not c["verified"]:
                    ctx.block("SUPPORT_UNVERIFIED", c["path"])
                if c["sm"] != "ano":
                    ctx.block("SUPPORT_SPECIES_MISMATCH", c["path"])
                if c["fm"] != "ano":
                    ctx.block("SUPPORT_FORM_MISMATCH", c["path"])
        elif use == "trace":
            if not s["reasons"]:
                ctx.block("TRACE_REASON_MISSING", p)
            implied = set()
            if access in ACCESS_REASON:
                implied.add(ACCESS_REASON[access])
            if any(c["sm"] != "ano" for c in cl):
                implied.add("jiný druh")
            if any(c["fm"] != "ano" for c in cl):
                implied.add("jiná forma")
            if access == "full_text" and cl and not all(c["by_other"] for c in cl):
                implied.add("neověřeno")
            if s["reasons"] and not implied.issubset(set(s["reasons"])):
                ctx.block("TRACE_REASON_MISMATCH", p)
            for c in cl:
                if c["relation"] == "supports":
                    ctx.block("TRACE_AS_SUPPORT", c["path"])
                if c["relation"] == "contradicts":
                    ctx.block("TRACE_AS_CONTRADICTION_SIDE", c["path"])
            if access in ACCESS_REASON:
                mine = [g for g in gaps if g["source_id"] == sid and g["code"] in TRACE_GAP_CODES]
                if not mine:
                    ctx.block("TRACE_NO_GAP", p)
                elif not any(g["attempts"] for g in mine):
                    ctx.block("TRACE_NO_ATTEMPT", p)
                for g in mine:
                    for a in g["attempts"]:
                        if a["free"] is False:
                            ctx.block("ATTEMPT_NOT_FREE", a["path"])
                        if a["outcome"] == "získáno":
                            ctx.block("ATTEMPT_RESOLVED_CONFLICT", a["path"])
    # podpory (vztah supports) musí pocházet z použití support
    for c in claims:
        sid = c["source_id"]
        if c["relation"] == "supports" and sid in sources and sources[sid]["use"] == "support":
            supports_total += 1

    # f) žádná podpora => zapsaná mezera
    if sources and supports_total == 0 and not gaps:
        ctx.block("NO_SUPPORT_NO_GAP", "record.gaps")

    # f) skutečný rozpor
    def side_ok(c):
        src = sources.get(c["source_id"])
        return (src is not None and src["use"] == "support" and src["access"] == "full_text"
                and c["verified"] and c["sm"] == "ano" and c["fm"] == "ano" and c["consistent"])

    by_id = {}
    for c in claims:
        if c["id"] is not None:
            by_id.setdefault(c["id"], c)
    covered = set()
    if rec.get("contradictions") is not None:
        dl = _list(ctx, rec["contradictions"], "record.contradictions")
        dids = set()
        for i, d in enumerate(dl or []):
            p = f"record.contradictions[{i}]"
            dd = _dict(ctx, d, p)
            if dd is None:
                continue
            _keys(ctx, dd, p, CONTRA_KEYS)
            did = _id(ctx, dd, "contradiction_id", p)
            if did is not None:
                if did in dids:
                    ctx.block("DUPLICATE_ID", f"{p}.contradiction_id")
                dids.add(did)
            _enum(ctx, dd, "code", p, CONTRADICTION_CODES)
            if _bool(ctx, dd, "has_description", p) is False:
                ctx.block("CONTRADICTION_DOC_INCOMPLETE", p)
            sup_id = _id(ctx, dd, "supports_claim_id", p)
            con_id = _id(ctx, dd, "contradicts_claim_id", p)
            sup = by_id.get(sup_id) if sup_id is not None else None
            con = by_id.get(con_id) if con_id is not None else None
            if sup_id is not None and sup is None:
                ctx.block("CONTRADICTION_REF_UNKNOWN", f"{p}.supports_claim_id")
            if con_id is not None and con is None:
                ctx.block("CONTRADICTION_REF_UNKNOWN", f"{p}.contradicts_claim_id")
            typed = True
            if sup is not None and sup["relation"] != "supports":
                ctx.block("CONTRADICTION_REF_WRONG_TYPE", f"{p}.supports_claim_id")
                typed = False
            if con is not None and con["relation"] != "contradicts":
                ctx.block("CONTRADICTION_REF_WRONG_TYPE", f"{p}.contradicts_claim_id")
                typed = False
            if sup is not None and con is not None and typed:
                if sup["source_id"] is not None and sup["source_id"] == con["source_id"]:
                    ctx.block("CONTRADICTION_SAME_SOURCE", p)
                else:
                    covered.add(con["path"])
                    if not side_ok(sup) or not side_ok(con):
                        ctx.block("CONTRADICTION_SIDE_INVALID", p)

    contra = [c for c in claims if c["relation"] == "contradicts"]
    if contra:
        sides = [c for c in claims if c["relation"] in ("supports", "contradicts")
                 and c["source_id"] in sources and sources[c["source_id"]]["use"] == "support"]
        for c in contra:
            src = sources.get(c["source_id"])
            if not side_ok(c) and (src is None or src["use"] != "trace"):
                ctx.block("CONTRADICTION_SIDE_INVALID", c["path"])
            if c["path"] not in covered:
                ctx.block("CONTRADICTION_UNDOCUMENTED", c["path"])
        if len({c["source_id"] for c in sides}) < 2:
            ctx.block("CONTRADICTION_SINGLE_SIDE", "record.claims")
        else:
            ctx.info.add("INFO_CONTRADICTION_FOR_REVIEW")

    # e) nezávislost (D)
    ind = rec.get("independence")
    if "independence" in rec:
        idd = _dict(ctx, ind, "record.independence")
        if idd is not None:
            _keys(ctx, idd, "record.independence", INDEP_KEYS)
            istat = _enum(ctx, idd, "status", "record.independence", INDEPENDENCE)
            reason = _bool(ctx, idd, "reason_recorded", "record.independence")
            sup = [c for c in claims if c["relation"] == "supports"]
            if istat == "nelze určit" and reason is not True:
                ctx.block("INDEPENDENCE_UNKNOWN_NO_REASON", "record.independence")
            if istat == "ano":
                if not sup or any(c["family"] is None for c in sup):
                    ctx.block("INDEPENDENCE_UNSUPPORTED", "record.independence")
                fams = {}
                for c in sup:
                    if c["family"] is not None:
                        fams.setdefault(c["family"], set()).add(c["source_id"])
                if any(len(v) > 1 for v in fams.values()):
                    ctx.block("INDEPENDENCE_SHARED_FAMILY", "record.independence")

    # c) kontrola zdroje (F)
    chk = rec.get("check")
    if "check" in rec:
        cd = _dict(ctx, chk, "record.check")
        if cd is not None:
            _keys(ctx, cd, "record.check", CHECK_KEYS)
            checker = _id(ctx, cd, "checker_id", "record.check")
            cdate = _date(ctx, cd, "date", "record.check")
            out = _enum(ctx, cd, "outcome", "record.check", CHECK_OUTCOMES)
            if checker is not None and preparer is not None and checker == preparer:
                ctx.block("CHECK_SAME_PERSON", "record.check.checker_id")
            if cdate is not None and max_access is not None and cdate < max_access:
                ctx.block("CHECK_BEFORE_ACCESS", "record.check.date")
            if out == "ne":
                ctx.block("CHECK_OUTCOME_NEGATIVE", "record.check.outcome")

    if any(s["use"] == "trace" for s in sources.values()) and not ctx.blockers:
        ctx.info.add("INFO_TRACES_WITH_DOCUMENTED_GAP")


def check(record):
    """Vrátí slovník s `ready_for_handover`, `blockers`, `manual_checks`, `info`.

    Vstup se nemění. Při jakékoli chybě je výsledek blokující, nikdy „připraveno“."""
    ctx = _Ctx()
    try:
        _check(ctx, record)
    except Exception:  # noqa: BLE001 - chyba kontroly nesmí vést k výsledku „připraveno“
        ctx.block("INTERNAL_ERROR", "record")
    blockers = sorted(ctx.blockers)
    return {
        "schema_version": SCHEMA_VERSION,
        "scope": SCOPE,
        "ready_for_handover": not blockers,
        "blockers": [{"code": c, "path": p} for c, p in blockers],
        "manual_checks": list(MANUAL_CHECKS),
        "info": sorted(ctx.info) if not blockers else [],
    }


def main(argv):
    if len(argv) != 2:
        print("Použití: pilot_handoff_check.py syntetický_vstup.json", file=sys.stderr)
        return 2
    try:
        with open(argv[1], encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        print("Vstup nelze načíst jako JSON.", file=sys.stderr)
        return 2
    result = check(data)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ready_for_handover"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
