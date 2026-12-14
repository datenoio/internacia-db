"""Write the China trade agreements that the PRC MFA treaty database walk held (follow-up of 2026-12-12).

One-off script. The walk of the PRC Ministry of Foreign Affairs treaty database
(``scripts/oneoff/apply_china_mfa_trade_relations.py``) held agreements whose current status no official source
confirmed, and agreements for which the database gives no date of entry into force. This follow-up checked each
of them against the partner government's own treaty database or official list, the UN Treaty Series and the
Ministry of Commerce country guides. An agreement is written here only when such a source gives its status (or,
for a superseded agreement, when its successor's text ends it); the others stay held, with the source checked
named in docs/intblock-sources.md.

Records keep the conventions of the first walk: ``verification: official``, the Chinese title as ``other_names``,
the database's detail page and scanned text as links, and an earlier agreement of a pair moved from
``terminated`` to ``superseded`` when its successor is written.

Usage: python scripts/oneoff/apply_china_held_trade_relations.py [--dry-run]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import apply_china_mfa_trade_relations as base  # noqa: E402

DATA = base.DATA
TODAY = "2026-12-12"
MFA = base.MFA
PRC = base.PRC
detail, pdf, guide, listed, trade = base.detail, base.pdf, base.guide, base.listed, base.trade


def prov_entry(field: str, source: str, url: str) -> dict:
    return {"field": field, "source": source, "url": url, "retrieved_at": TODAY}


# Each agreement: id -> MFA objid and text path, partner, English name, Chinese title, signed, in force, place,
# status, the source of that status (source, url), and optional links, UNTS number, chain fields and notes.
A: dict[str, dict] = {}
# UNTS detail pages: id -> (source, url).
UNTS: dict[str, tuple[str, str]] = {}


def add(rid, objid, path, partner, name, zh, signed, in_force, place, status="in_force", *, status_src,
        in_force_src=None, provisional=None, note="", ended=None, ended_src=None, supersedes=None,
        superseded_by=None, unts=None, extra_links=()):
    A[rid] = dict(objid=objid, path=path, partner=partner, name=name, zh=zh, signed=signed, in_force=in_force,
                  place=place, status=status, status_src=status_src, in_force_src=in_force_src,
                  provisional=provisional, note=note,
                  ended=ended, ended_src=ended_src, supersedes=supersedes, superseded_by=superseded_by, unts=unts,
                  extra_links=list(extra_links))


# --- agreements (filled from the source checks) ----------------------------------------------------------------
UNTC = "United Nations Treaty Collection, United Nations Treaty Series"


def unts_page(objid: str) -> str:
    return f"https://treaties.un.org/Pages/showDetails.aspx?objid={objid}&clang=_en"


NDL_JP = "https://hourei.ndl.go.jp/simple/detail?lawId=0000064430"
add("CNJP-TRA", "1531876488864", "/tykfiles/20180718/1531876488876.pdf", "JP",
    "Trade Agreement between the People's Republic of China and Japan", "中华人民共和国和日本国贸易协定",
    "1974-01-05", "1974-06-22", "Beijing", unts="I-14708",
    status_src=("National Diet Library, Japanese Law Index (日本法令索引)", NDL_JP),
    extra_links=[(NDL_JP, "website"), (unts_page("0800000280103c71"), "website")],
    note="Japanese Treaty No. 4 of 1974 (昭和49年条約第4号), promulgated on 15 June 1974. It entered into force on "
         "the thirtieth day after the exchange of notes of 24 May 1974 confirming each side's domestic procedures; "
         "concluded for three years, it then continues until either party ends it on three months' written notice. "
         "The National Diet Library's Japanese Law Index records it as in force (効力：有効), and the Ministry of "
         "Foreign Affairs of Japan lists the 1974 trade agreement among the bilateral treaties with China.")
UNTS["CNJP-TRA"] = (UNTC, unts_page("0800000280103c71"))

KR_DB = ("https://treatyweb.mofa.go.kr/usr/treaty/selectTreatyInfomationDetail.do?contId=2014102100001965"
         "&contSid=0001&menuType=info")
add("CNKR-TRA", "1531876669586", "/tykfiles/20180718/1531876669598.pdf", "KR",
    trade("the Republic of Korea"), "中华人民共和国政府和大韩民国政府贸易协定", "1992-09-30", "1992-10-30",
    "Beijing", unts="I-30363",
    status_src=("Ministry of Foreign Affairs of the Republic of Korea, Treaty Information System", KR_DB),
    extra_links=[(KR_DB, "website"), (unts_page("08000002800b3f73"), "website")],
    note="Korean Treaty No. 1107. In force from 30 October 1992 after the parties notified each other that their "
         "legal procedures were complete. Concluded for three years and extended automatically by one-year "
         "periods unless a party gives written notice three months before expiry. The treaty database of the "
         "Korean Ministry of Foreign Affairs records it as in force (발효); the 2015 China-Korea free trade "
         "agreement did not end it.")
UNTS["CNKR-TRA"] = (UNTC, unts_page("08000002800b3f73"))

VN_DB = "https://treaty.mofa.gov.vn/vi-vn/tim-kiem-nang-cao/ket-qua-tim-kiem/?q=HB1148&lang=vi"
add("CNVN-TRA", "1531876656589", "/tykfiles/20180718/1531876656602.pdf", "VN",
    trade("the Socialist Republic of Viet Nam"), "中华人民共和国政府和越南社会主义共和国政府贸易协定",
    "1991-11-07", "1991-11-07", "Beijing",
    status_src=("Ministry of Foreign Affairs of Viet Nam, International Treaties Database", VN_DB),
    extra_links=[(VN_DB, "website")],
    note="In force from signature for three years and extended automatically by one-year periods unless a party "
         "gives written notice three months before expiry. The treaty database of the Vietnamese Ministry of "
         "Foreign Affairs (file HB1148) records it as in force (Đang hiệu lực), with the Ministry of Industry and "
         "Trade as the proposing body.")


NZ_DB = ("https://web.archive.org/web/20230218213125/https://www.treaties.mfat.govt.nz/search/details/t/660/c_1")
add("CNNZ-TRA", "1531876485009", "/tykfiles/20180718/1531876485021.pdf", "NZ", trade("New Zealand"),
    "中华人民共和国政府和新西兰政府贸易协定", "1973-10-09", "1973-10-09", "Beijing", unts="I-15831",
    status_src=("Ministry of Foreign Affairs and Trade of New Zealand, New Zealand Treaties Online (Wayback Machine "
                "capture of 18 February 2023)", NZ_DB),
    extra_links=[(NZ_DB, "website"), (unts_page("08000002800fcf2b"), "website")],
    note="New Zealand treaty B1973/14, NZTS 1973 No 12. In force from signature for three years, then until six "
         "months after either party gives notice of termination. It does not apply to the Cook Islands, Niue or "
         "Tokelau unless New Zealand extends it to them. An exchange of letters of 1 May 1976 added a "
         "most-favoured-nation article. New Zealand Treaties Online, the Ministry of Foreign Affairs and Trade's "
         "treaty register, recorded it as in force with no termination date in its last capture (18 February "
         "2023); the site is no longer online. The 2008 China-New Zealand free trade agreement keeps the parties' "
         "rights under other agreements and does not end it.")
UNTS["CNNZ-TRA"] = (UNTC, unts_page("08000002800fcf2b"))

AR_DB = "https://tratados.cancilleria.gob.ar/tratado_ficha.php?id=lKGlng=="
AR_SRC = ("Ministry of Foreign Affairs of Argentina, Biblioteca Digital de Tratados", AR_DB)
add("ARCN-TRA", "1531876516516", "/tykfiles/20180718/1531876516528.pdf", "AR", trade("the Argentine Republic"),
    "中华人民共和国政府和阿根廷共和国政府贸易协定", "1977-02-02", "1978-05-30", "Buenos Aires",
    status_src=AR_SRC, in_force_src=AR_SRC, provisional=("1977-02-02", AR_SRC), extra_links=[(AR_DB, "website")],
    note="Applied provisionally from signature; in force definitively from 30 May 1978, when China notified the "
         "completion of its legal requirements (Argentina had notified on 22 May 1978, after approval by Law "
         "21.758). Concluded for one year and renewed automatically by one-year periods until denounced. "
         "Argentina's treaty library (instrument 3439) records it as in force (Vigente).")

BD80 = ("Long-Term Trade Agreement between the Government of the People's Republic of China and the Government of "
        "the People's Republic of Bangladesh (1980)")
BD80_TEXT = pdf("/tykfiles/20180718/1531876554004.pdf")
add("BDCN-TRA", "1531876516889", "/tykfiles/20180718/1531876516901.pdf", "BD",
    f"Trade and Payments Agreement between {PRC} and the Government of the People's Republic of Bangladesh",
    "中华人民共和国政府和孟加拉人民共和国政府贸易和支付协定", "1977-01-04", "1977-01-04", "Beijing", "terminated",
    status_src=(f"{MFA}, {BD80}", BD80_TEXT), ended="1980-01-01",
    note="In force from signature for two years and extended automatically by two-year periods unless a party "
         "gives written notice six months before expiry. Ended automatically when the long-term trade agreement "
         "signed at Dhaka on 1 March 1980 entered into force on 1 January 1980 (Article 13 of that agreement). "
         "The long-term agreement, concluded for 1980 to 1984, is not in the registry.")

# Existing records whose successor is written here: id -> (new status, superseded_by, note to replace, new note).
CHAIN: dict[str, tuple[str, str, str, str]] = {}


def build_new(rid: str, a: dict) -> dict:
    if (DATA / f"{rid}.yaml").exists():
        raise SystemExit(f"{rid}: exists, but marked new")
    parties = sorted([{"id": a["partner"], "type": "country"}, {"id": "CN", "type": "country"}],
                     key=lambda p: p["id"])
    record = {
        "id": rid, "name": a["name"], "other_names": [{"lang": "zh", "name": a["zh"]}],
        "agreement_type": "trade_relations", "status": a["status"], "signed": a["signed"],
        "in_force": a["in_force"], "parties": parties,
    }
    if a["provisional"]:
        record["provisional_application"] = a["provisional"][0]
    if a["ended"]:
        record["ended"] = a["ended"]
    if a["supersedes"]:
        record["supersedes"] = a["supersedes"]
    if a["superseded_by"]:
        record["superseded_by"] = a["superseded_by"]
    if a["unts"]:
        record["unts_registration"] = a["unts"]
    record["links"] = ([{"url": detail(a["objid"]), "type": "website"}, {"url": pdf(a["path"]), "type": "treaty_text"}]
                       + [{"url": u, "type": t} for u, t in a["extra_links"]])
    record["notes"] = f"Signed at {a['place']}. {a['note']}".strip()
    record["verification"] = "official"
    record["last_verified"] = TODAY
    src_url = detail(a["objid"])
    prov = [prov_entry("name", MFA, src_url), prov_entry("other_names", MFA, src_url),
            prov_entry("parties", MFA, src_url), prov_entry("signed", MFA, src_url),
            prov_entry("in_force", *(a["in_force_src"] or (MFA, src_url))),
            prov_entry("status", *a["status_src"])]
    if a["provisional"]:
        prov.append(prov_entry("provisional_application", *a["provisional"][1]))
    if a["ended"]:
        prov.append(prov_entry("ended", *(a["ended_src"] or a["status_src"])))
    if a["supersedes"]:
        prov.append(prov_entry("supersedes", MFA, pdf(a["path"])))
    if a["superseded_by"]:
        prov.append(prov_entry("superseded_by", MFA, pdf(A[a["superseded_by"]]["path"])))
    if a["unts"]:
        prov.append(prov_entry("unts_registration", *UNTS[rid]))
    prov.append(prov_entry("notes", MFA, pdf(a["path"])))
    record["provenance"] = prov
    return base.ordered(record)


def chain(rid: str, status: str, successor: str, old_note: str, new_note: str) -> dict:
    record = yaml.safe_load((DATA / f"{rid}.yaml").read_text(encoding="utf-8"))
    if old_note not in record["notes"]:
        raise SystemExit(f"{rid}: note to replace not found")
    record["status"] = status
    record["superseded_by"] = successor
    record["notes"] = record["notes"].replace(old_note, new_note)
    url = pdf(A[successor]["path"])
    if not any(p["field"] == "superseded_by" for p in record["provenance"]):
        record["provenance"].append(prov_entry("superseded_by", MFA, url))
    record["last_verified"] = TODAY
    return base.ordered(record)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    out = {rid: build_new(rid, a) for rid, a in A.items()}
    out.update({rid: chain(rid, *v) for rid, v in CHAIN.items()})
    for rid, record in out.items():
        text = yaml.safe_dump(record, sort_keys=False, allow_unicode=True, width=120)
        if args.dry_run:
            print(text)
        else:
            (DATA / f"{rid}.yaml").write_text(text, encoding="utf-8")
    counts: dict[str, int] = {}
    for a in A.values():
        counts[a["status"]] = counts.get(a["status"], 0) + 1
    print(f"{len(A)} new ({counts}), {len(CHAIN)} updated")


if __name__ == "__main__":
    main()
