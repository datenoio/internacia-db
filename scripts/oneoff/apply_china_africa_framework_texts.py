#!/usr/bin/env python3
"""One-off: dates and entry into force of China–Africa framework agreements from their texts.

MOFCOM's Department of WTO Affairs publishes the texts of 23 framework agreements on economic
partnership for shared development (page posted 2024-11-11, checked 2026-12-12): the 22 signed
around the FOCAC Beijing Summit of September 2024 and the one with Egypt. Each text is dated
and signed in Beijing. In 22 of them Article 7 (Article 9 for Djibouti) says the agreement enters
into force on signature; the Zimbabwe text adds "subject to domestic laws and procedures".

This script:

- adds ``CNEG``, the China–Egypt framework agreement, signed in Beijing on 4 December 2024
  (MOFCOM's 2025 country guide for Egypt also dates it to December 2024);
- gives the 19 framework records from ``import_china_africa_frameworks.py`` their exact date of
  signature, the official Chinese title, and links to the Chinese and partner-language texts;
  18 become ``in_force`` on that date, and ``CNZW`` stays ``signed`` because of its condition;
- dates the framework agreement in the notes of the early harvest records ``CGCN``, ``CNSC``
  and ``CNGA``.

Idempotent: records already updated are skipped.
Usage: python -I scripts/oneoff/apply_china_africa_framework_texts.py [--write]
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "data" / "trade_agreements"
RETRIEVED = "2026-12-12"
MOFCOM_WTO = "Ministry of Commerce of the People's Republic of China, Department of WTO Affairs"
MOFCOM = "Ministry of Commerce of the People's Republic of China"
TEXTS_PAGE = "https://sms.mofcom.gov.cn/yadlyfzoydqzmxdhz/art/2024/art_f9e2731f62dd4e42a47eb223116b5b46.html"
ATTACH = "https://sms.mofcom.gov.cn/cms_files/filemanager/676898164/attach/"
EGYPT_GUIDE = "https://www.mofcom.gov.cn/dl/gbdqzn/upload/aiji.pdf"
BATCH_2025 = "https://sms.mofcom.gov.cn/gzdt/art/2025/art_0126506c021243b7b8384c7a83fee32c.html"
AFRICA_PAGE = "https://fta.mofcom.gov.cn/channel/african_special.shtml"
FOCAC_2024 = "https://2024focacsummit.mfa.gov.cn/pthd/202409/t20240914_11490655.htm"

SCOPE = ("It sets out objectives, principles, the scope of negotiations, institutional arrangements, entry into "
         "force, amendment and termination, and future negotiations on trade, investment and other specific areas.")
OLD_FOCAC_NOTE = ("One of the 22 framework agreements on economic partnership for shared development that China and "
                  "African countries agreed and signed during the Beijing Summit of the Forum on China-Africa "
                  "Cooperation in September 2024. " + SCOPE)
SUMMIT = ("One of the 22 framework agreements on economic partnership for shared development that China and "
          "African countries agreed and signed around the Beijing Summit of the Forum on China-Africa Cooperation "
          "in September 2024.")
EIF = " Under Article {} it entered into force on signature."
UGANDA_EIF = (" Under Article 7 it took effect on signature for five years, renewable for further five-year periods "
              "unless either party terminates it.")
ZIMBABWE_EIF = (" Article 7 says it enters into force on signature \"subject to domestic laws and procedures\"; no "
                "completion of those procedures was found, so the record stays signed.")
DONE = " Signed in Beijing on {}."

# record id -> (Chinese title, signed, day as words, article, partner language, Chinese text, partner text)
TEXTS: dict[str, tuple[str, str, str, int, str, str, str]] = {
    "CNET": ("中华人民共和国政府和埃塞俄比亚联邦民主共和国政府共同发展经济伙伴关系框架协定", "2024-09-05",
             "5 September 2024", 7, "en", "202411/4ecadf6e0c7542a6bd7f0fcefd66c20a.pdf",
             "202411/560d5e0f46df4a03af6df8180af744bc.pdf"),
    "BICN": ("中华人民共和国政府和布隆迪共和国政府共同发展经济伙伴关系框架协定", "2024-09-06", "6 September 2024", 7,
             "fr", "202411/82542857313a474fa155bd37536b9801.pdf", "202411/4b89aad46077488f843cf73da75a502a.pdf"),
    "CNGQ": ("中华人民共和国政府和赤道几内亚共和国政府共同发展经济伙伴关系框架协定", "2024-09-06", "6 September 2024",
             7, "es", "202411/49a350d648b3488a8d17b9e1abbcf588.pdf", "202411/d467a5585e214f638dfcf739c8363f7e.pdf"),
    "CDCN": ("中华人民共和国政府和刚果民主共和国政府共同发展经济伙伴关系框架协定", "2024-09-06", "6 September 2024", 7,
             "fr", "202411/a59779ef6f1e4e35811a33196a4f53c8.pdf", "202411/68273a1bb1e24882ba7b7aa3ecbf8cf3.pdf"),
    "CNDJ": ("中华人民共和国政府和吉布提共和国政府共同发展经济伙伴关系框架协定", "2024-09-06", "6 September 2024", 9,
             "fr", "202411/0f5f8a6811244f53afc9e893af602e5b.pdf", "202411/914640dd81d6432ab4bccae6e42799f3.pdf"),
    "CNZW": ("中华人民共和国政府和津巴布韦共和国政府共同发展经济伙伴关系框架协定", "2024-09-03", "3 September 2024", 7,
             "en", "202411/27f7b414e5084c2ba9e5187f7b41599d.pdf", "202411/3cff32af79c2439dae4a71599380f034.pdf"),
    "CNGW": ("中华人民共和国政府和几内亚比绍共和国政府共同发展经济伙伴关系框架协定", "2024-09-06", "6 September 2024",
             7, "en", "202411/d1ba5edeafe245e58002de50d0e39340.pdf", "202411/8ee7696ca96a4da6914b865e0e5d7f4a.pdf"),
    "CNKM": ("中华人民共和国政府和科摩罗联盟政府共同发展经济伙伴关系框架协定", "2024-09-06", "6 September 2024", 7,
             "fr", "202411/4e9fc6fc79bb4a568dd34f56e627de37.pdf", "202411/2503411f1002448eabbe89fc3dab89bb.pdf"),
    "CICN": ("中华人民共和国政府和科特迪瓦共和国政府共同发展经济伙伴关系框架协定", "2024-09-06", "6 September 2024", 7,
             "fr", "202411/a9539b07aa4d4efd9bf2d5b6bc9c846e.pdf", "202411/8870a33162f341bd961a302db51a69d3.pdf"),
    "CNLR": ("中华人民共和国政府和利比里亚共和国政府共同发展经济伙伴关系框架协定", "2024-09-06", "6 September 2024", 7,
             "en", "202411/5a736174b2354de28ff4e7091a020b3f.pdf", "202411/a6c52612121e4c558e8b78bda34acbe4.pdf"),
    "CNLY": ("中华人民共和国政府和利比亚国政府共同发展经济伙伴关系框架协定", "2024-09-06", "6 September 2024", 7,
             "ar", "202411/8b155188f508438d88e675bd532ea876.pdf", "202411/c7c2618e6f9f4412b1f21aa45241ebd0.pdf"),
    "CNMG": ("中华人民共和国政府和马达加斯加共和国政府共同发展经济伙伴关系框架协定", "2024-09-06", "6 September 2024",
             7, "fr", "202411/4f8e0daf99aa4fc7902885eecebd8e51.pdf", "202411/efa139220d62430f82243a0d4a96821d.pdf"),
    "CNMR": ("中华人民共和国政府和毛里塔尼亚伊斯兰共和国政府共同发展经济伙伴关系框架协定", "2024-09-06",
             "6 September 2024", 7, "fr", "202411/ac6f0a5827b94615af73c1466e116d46.pdf",
             "202411/fe7bef2204ee42ea8ff7edfb388d4245.pdf"),
    "CNSS": ("中华人民共和国政府和南苏丹共和国政府共同发展经济伙伴关系框架协定", "2024-09-06", "6 September 2024", 7,
             "en", "202411/f24a689ee4d24cbb9d628fc8226feb37.pdf", "202411/313f3f7d6b3d44fea25ac55df66f1336.pdf"),
    "CNSL": ("中华人民共和国政府和塞拉利昂共和国政府共同发展经济伙伴关系框架协定", "2024-09-06", "6 September 2024", 7,
             "en", "202411/a81ddfc4138643a0a25d5fba0416afd7.pdf", "202411/7a778ea1f0b74cb0a7680af4db106044.pdf"),
    "CNST": ("中华人民共和国政府与圣多美和普林西比民主共和国政府共同发展经济伙伴关系框架协定", "2024-09-06",
             "6 September 2024", 7, "en", "202411/0943c147c0ce4a04b3f2ad5098fdf3de.pdf",
             "202411/7c607413db4448028ed8394c16701c0e.pdf"),
    "CNUG": ("中华人民共和国政府和乌干达共和国政府共同发展经济伙伴关系框架协定", "2024-09-06", "6 September 2024", 7,
             "en", "202411/e2f68d09ca3d40e48e750add4d626df3.pdf", "202411/308141e3565c4d72a2db42f9c9bf87d5.pdf"),
    "CNTD": ("中华人民共和国政府和乍得共和国政府共同发展经济伙伴关系框架协定", "2024-09-06", "6 September 2024", 7,
             "fr", "202411/454afdc7ec274dc78e57b2f300455e55.pdf", "202411/5b0d67adeff942079ef2fbe101651c91.pdf"),
    "CFCN": ("中华人民共和国政府和中非共和国政府共同发展经济伙伴关系框架协定", "2024-09-06", "6 September 2024", 7,
             "fr", "202411/c06481801ec34e31b3d181b7b886c0ec.pdf", "202411/72bb442268ee423cb1ff218ca9441df6.pdf"),
}

# Early harvest records: the framework agreement sentence in their notes gets its date.
EARLY_HARVEST = {
    "CGCN": ("The framework agreement on economic partnership for shared development was one of the 22 signed "
             "during the FOCAC Beijing Summit in September 2024.",
             "The framework agreement on economic partnership for shared development, one of the 22 signed around "
             "the FOCAC Beijing Summit, was signed in Beijing on 6 September 2024 and entered into force on "
             "signature (Article 7).", "202411/df49f5d0f802403abc7d2d72bf8560ff.pdf"),
    "CNSC": ("The framework agreement on economic partnership for shared development was one of the 22 signed "
             "during the FOCAC Beijing Summit in September 2024.",
             "The framework agreement on economic partnership for shared development, one of the 22 signed around "
             "the FOCAC Beijing Summit, was signed in Beijing on 6 September 2024 and entered into force on "
             "signature (Article 7).", "202411/54739fbf22024492be1d5d14b22c8844.pdf"),
    "CNGA": ("Gabon signed a framework agreement on economic partnership for shared development with China during "
             "the FOCAC Beijing Summit in September 2024, one of the first 22.",
             "Gabon signed a framework agreement on economic partnership for shared development with China in "
             "Beijing on 6 September 2024, one of the first 22, which entered into force on signature (Article 7).",
             "202411/1d74335eabff4b75abf9e6e8ad5e37b1.pdf"),
}

EGYPT = {
    "id": "CNEG",
    "name": ("Framework Agreement on Economic Partnership for Shared Development between the Government of the "
             "People's Republic of China and the Government of the Arab Republic of Egypt"),
    "other_names": [
        {"lang": "en", "name": "China-Egypt Framework Agreement on Economic Partnership for Shared Development"},
        {"lang": "zh", "name": "中华人民共和国政府和阿拉伯埃及共和国政府共同发展经济伙伴关系框架协定"},
    ],
    "agreement_type": "framework",
    "status": "in_force",
    "signed": "2024-12-04",
    "in_force": "2024-12-04",
    "parties": [{"id": "CN", "type": "country"}, {"id": "EG", "type": "country"}],
    "links": [
        {"url": TEXTS_PAGE, "type": "website"},
        {"url": ATTACH + "20252/bc6014deed9e4878bd4b655f5712abc2.doc", "type": "treaty_text"},
        {"url": ATTACH + "20252/6fbc59d588fc469fa35e6d4f2db7ad26.doc", "type": "treaty_text"},
    ],
    "notes": ("Signed in Beijing on 4 December 2024, in Chinese and English; under Article 7 it entered into force "
              "on signature. MOFCOM's 2025 country guide for Egypt also dates it to December 2024. Egypt was not "
              "among the 22 African countries that signed around the FOCAC Beijing Summit in September 2024; MOFCOM "
              "counted 31 such agreements by 1 July 2025. " + SCOPE + " Egypt, not a least developed country, has "
              "had China's zero-tariff treatment since 1 May 2026 (CN-AFRICA)."),
    "verification": "official",
    "last_verified": RETRIEVED,
    "provenance": [
        {"field": "parties", "source": MOFCOM_WTO, "url": TEXTS_PAGE, "retrieved_at": RETRIEVED},
        {"field": "signed", "source": MOFCOM_WTO, "url": ATTACH + "20252/6fbc59d588fc469fa35e6d4f2db7ad26.doc",
         "retrieved_at": RETRIEVED},
        {"field": "in_force", "source": MOFCOM_WTO, "url": ATTACH + "20252/6fbc59d588fc469fa35e6d4f2db7ad26.doc",
         "retrieved_at": RETRIEVED},
        {"field": "other_names", "source": MOFCOM_WTO, "url": ATTACH + "20252/bc6014deed9e4878bd4b655f5712abc2.doc",
         "retrieved_at": RETRIEVED},
        {"field": "notes", "source": MOFCOM + ", country guide for Egypt (2025 edition)", "url": EGYPT_GUIDE,
         "retrieved_at": RETRIEVED},
        {"field": "notes", "source": MOFCOM, "url": BATCH_2025, "retrieved_at": RETRIEVED},
    ],
}


def prov(field: str, url: str, source: str = MOFCOM_WTO) -> dict[str, str]:
    return {"field": field, "source": source, "url": url, "retrieved_at": RETRIEVED}


def dump(path: Path, record: dict[str, Any]) -> None:
    path.write_text(yaml.safe_dump(record, sort_keys=False, allow_unicode=True, width=120), encoding="utf-8")


def update_framework(record: dict[str, Any], text: tuple) -> dict[str, Any] | None:
    zh, signed, day, article, _lang, zh_file, partner_file = text
    if record.get("signed") == signed:
        return None
    if record.get("notes") != OLD_FOCAC_NOTE or record.get("status") != "signed":
        raise ValueError(f"{record['id']}: notes or status changed since import_china_africa_frameworks.py")
    zh_url, partner_url = ATTACH + zh_file, ATTACH + partner_file
    rid = record["id"]
    if rid == "CNZW":
        eif = ZIMBABWE_EIF
    elif rid == "CNUG":
        eif = UGANDA_EIF
    else:
        eif = EIF.format(article)
    out: dict[str, Any] = {}
    for key, value in record.items():
        if key == "other_names":
            value = [*value, {"lang": "zh", "name": zh}]
        elif key == "status":
            value = "signed" if rid == "CNZW" else "in_force"
        elif key == "signed":
            value = signed
        elif key == "links":
            value = [*value, {"url": zh_url, "type": "treaty_text"}, {"url": partner_url, "type": "treaty_text"}]
        elif key == "notes":
            value = SUMMIT + DONE.format(day) + eif + " " + SCOPE
        elif key == "last_verified":
            value = RETRIEVED
        out[key] = value
        if key == "signed" and rid != "CNZW":
            out["in_force"] = signed
    out["provenance"] = [
        *record["provenance"],
        prov("signed", partner_url),
        *([] if rid == "CNZW" else [prov("in_force", partner_url)]),
        prov("other_names", zh_url),
        prov("links", TEXTS_PAGE),
        prov("notes", partner_url),
    ]
    return out


def main(argv: list[str]) -> int:
    write = "--write" in argv
    added = updated = 0
    path = REGISTRY / "CNEG.yaml"
    if not path.exists():
        added += 1
        if write:
            dump(path, EGYPT)
    for rid, text in TEXTS.items():
        path = REGISTRY / f"{rid}.yaml"
        new = update_framework(yaml.safe_load(path.read_text(encoding="utf-8")), text)
        if new is None:
            continue
        updated += 1
        if write:
            dump(path, new)
    for rid, (old, new_text, file) in EARLY_HARVEST.items():
        path = REGISTRY / f"{rid}.yaml"
        record = yaml.safe_load(path.read_text(encoding="utf-8"))
        if new_text in record["notes"]:
            continue
        if old not in record["notes"]:
            raise ValueError(f"{rid}: framework sentence not found in notes")
        record["notes"] = record["notes"].replace(old, new_text)
        record["last_verified"] = RETRIEVED
        record["provenance"].append(prov("notes", ATTACH + file))
        updated += 1
        if write:
            dump(path, record)
    print(f"added {added}, updated {updated}{'' if write else ' (dry run)'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
