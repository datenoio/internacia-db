"""Apply the PRC Ministry of Foreign Affairs treaty database walk (2026-12-12) to data/trade_agreements/.

One-off script. The treaty database (https://treaty.mfa.gov.cn/) lists every bilateral treaty of the People's
Republic of China with its date of signature, its date of entry into force and a scan of its text. It does not
say whether a treaty is still in force: of 275 trade agreement pages read, only the 1960 treaty with the GDR is
marked as no longer in force, although later agreements end many of the others. So a trade relations agreement
is written as in force only when a current official source confirms it:

- the Ministry of Commerce country guide for overseas investment and cooperation (2025 edition for most
  countries) lists it among the bilateral economic and trade agreements, or names it as the agreement in
  force;
- a later official text relies on it (Indonesia), or EUR-Lex records it as in force (European Union);
- it was concluded in 2000 or later and no later agreement in the database replaces it (the rule the UN Treaty
  Series walk used).

An earlier agreement is written as superseded, or terminated, when the text of its successor ends it and gives
the date. Agreements without a date of entry into force in the database, without a confirmed status, with
current EU member states, with states that later broke off relations with China, and fixed-term or long-term
agreements are reported in docs/intblock-sources.md and not written.

Usage: python scripts/oneoff/apply_china_mfa_trade_relations.py [--dry-run]
"""

from __future__ import annotations

import argparse
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "trade_agreements"
TODAY = "2026-12-12"

FIELD_ORDER = [
    "id", "name", "acronyms", "other_names", "agreement_type", "status", "signed", "in_force",
    "provisional_application", "ended", "parties", "instruments", "intblock", "supersedes", "superseded_by",
    "wto_rta_id", "aric_id", "gptad_id", "dta_id", "unctad_iia_id", "unts_registration", "wikidata_id", "links",
    "description", "notes", "verification", "last_verified", "provenance",
]

MFA = "Ministry of Foreign Affairs of the People's Republic of China, Treaty Database"
EURLEX = "EUR-Lex (Publications Office Cellar)"
PRC = "the Government of the People's Republic of China"


def detail(objid: str) -> str:
    return f"https://treaty.mfa.gov.cn/web/detail1.jsp?objid={objid}"


def pdf(path: str) -> str:
    return f"https://treaty.mfa.gov.cn{path}"


def guide(country: str, slug: str, edition: str = "2025") -> tuple[str, str]:
    return (f"Ministry of Commerce of the People's Republic of China, Country (Region) Guide for Overseas "
            f"Investment and Cooperation: {country} ({edition} edition)",
            f"https://www.mofcom.gov.cn/dl/gbdqzn/upload/{slug}.pdf")


def listed(country: str, edition: str = "2025") -> str:
    return (f"The Ministry of Commerce country guide for {country} ({edition} edition) lists it among the "
            "bilateral economic and trade agreements.")


RECENT = "Concluded in 2000 or later; no later agreement in the treaty database replaces it."

# Each agreement: id -> objid, MFA text path, partner id, party type, English name, Chinese title, signed,
# in force, place, status, then optional ended, supersedes / superseded_by, status source and notes.
# "status_src" is (source, url); "ended_by" is the id whose text ends this agreement.
A: dict[str, dict] = {}


def add(rid, objid, path, partner, name, zh, signed, in_force, place, status="in_force", *, ptype="country",
        status_src=None, note="", ended=None, ended_by=None, supersedes=None, superseded_by=None, extra_links=()):
    A[rid] = dict(objid=objid, path=path, partner=partner, ptype=ptype, name=name, zh=zh, signed=signed,
                  in_force=in_force, place=place, status=status, status_src=status_src, note=note, ended=ended,
                  ended_by=ended_by, supersedes=supersedes, superseded_by=superseded_by,
                  extra_links=list(extra_links))


def trade(gov: str) -> str:
    return f"Trade Agreement between {PRC} and the Government of {gov}"


# --- in force, listed in the MOFCOM country guide -----------------------------------------------------------
add("ALCN-TRA", "1531876698844", "/tykfiles/20180718/1531876698855.pdf", "AL", trade("the Republic of Albania"),
    "中华人民共和国政府和阿尔巴尼亚共和国政府贸易协定", "1993-02-13", "1993-02-13", "Beijing",
    status_src=guide("Albania", "aerbaniya"), note=listed("Albania"))
add("AOCN-TRA", "1531876581109", "/tykfiles/20180718/1531876581121.pdf", "AO",
    trade("the People's Republic of Angola"), "中华人民共和国政府和安哥拉人民共和国政府贸易协定", "1984-06-12",
    "1984-06-12", "Beijing", status_src=guide("Angola", "angela"),
    note="The Ministry of Commerce country guide for Angola (2025 edition) names the bilateral trade agreement "
         "signed in June 1984.")
add("BICN-TRA-1972", "1531876477593", "/tykfiles/20180718/1531876477605.pdf", "BI",
    trade("the Republic of Burundi"), "中华人民共和国政府和布隆迪共和国政府贸易协定", "1972-01-06", "1972-01-06",
    "Beijing", status_src=guide("Burundi", "bulongdi"),
    note="Grants most-favoured-nation treatment. Concluded for one year and extended automatically year by year "
         "unless a party proposes amendment or abolition three months before expiry. The Ministry of Commerce "
         "country guide for Burundi (2025 edition) names it as the trade agreement of January 1972, under which "
         "trade is paid in convertible currency. The trade agreement of 22 October 1964 is not written here.")
add("BWCN-TRA", "1531876605872", "/tykfiles/20180718/1531876605884.pdf", "BW", trade("the Republic of Botswana"),
    "中华人民共和国政府和博茨瓦纳共和国政府贸易协定", "1986-09-29", "1986-09-29", "Gaborone",
    status_src=guide("Botswana", "bociwana"), note=listed("Botswana"))
add("BYCN-TRA", "1531876677461", "/tykfiles/20180718/1531876677473.pdf", "BY",
    f"Agreement on Economic and Trade Cooperation between {PRC} and the Government of the Republic of Belarus",
    "中华人民共和国政府和白俄罗斯共和国政府经济贸易合作协定", "1992-01-20", "1992-01-20", "Beijing",
    status_src=guide("Belarus", "baieluosi"), note=listed("Belarus"))
add("CACN-TRA", "1531876482244", "/tykfiles/20180718/1531876482256.pdf", "CA", trade("Canada"),
    "中华人民共和国政府和加拿大政府贸易协定", "1973-10-13", "1973-10-13", "Beijing",
    status_src=guide("Canada", "jianada"),
    note=listed("Canada") + " The agreement set up the joint economic and trade committee of the two countries.")
add("CGCN-TRA-1978", "1531876526282", "/tykfiles/20180718/1531876526293.pdf", "CG",
    trade("the People's Republic of the Congo"), "中华人民共和国政府和刚果人民共和国政府贸易协定", "1978-09-27",
    "1978-09-27", "Brazzaville", status_src=guide("the Republic of the Congo", "gangguobu"),
    note="Grants most-favoured-nation treatment. Concluded for one year and extended automatically year by year "
         "unless a party proposes amendment or termination three months before expiry. The Ministry of Commerce "
         "country guide for the Republic of the Congo (2025 edition) says the two countries concluded it anew in "
         "September 1978. The trade agreement of 23 July 1964 is not written here.")
add("CNCO-TRA", "1531876565007", "/tykfiles/20180718/1531876565019.pdf", "CO",
    trade("the Republic of Colombia"), "中华人民共和国政府和哥伦比亚共和国政府贸易协定", "1981-07-17",
    "1983-12-28", "Beijing", status_src=guide("Colombia", "gelunbiya"),
    note="The Ministry of Commerce country guide for Colombia (2025 edition) names the government trade "
         "agreement signed on 17 July 1981.")
add("CNGH-TRA-1989", "1531876638915", "/tykfiles/20180718/1531876638926.pdf", "GH",
    trade("the Republic of Ghana"), "中华人民共和国政府和加纳共和国政府贸易协定", "1989-07-27", "1989-07-27",
    "Beijing", status_src=guide("Ghana", "jiana"),
    note="Concluded for two years and extended automatically by two-year periods unless a party gives written "
         "notice three months before expiry. The Ministry of Commerce country guide for Ghana (2025 edition) "
         "names it. The trade and payments agreement of 18 August 1961 and the long-term agreements of 1972 and "
         "1977 are not written here.")
add("CNGQ-TRA", "1531876479075", "/tykfiles/20180718/1531876479087.pdf", "GQ",
    trade("the Republic of Equatorial Guinea"), "中华人民共和国政府和赤道几内亚共和国政府贸易协定", "1971-01-22",
    "1971-01-22", "Beijing", status_src=guide("Equatorial Guinea", "chidaojineiya"),
    note="The Ministry of Commerce country guide for Equatorial Guinea (2025 edition) says the two governments "
         "have an intergovernmental trade agreement; this is the only one in the treaty database.")
add("CNJO-TRA", "1531876539292", "/tykfiles/20180718/1531876539304.pdf", "JO",
    trade("the Hashemite Kingdom of Jordan"), "中华人民共和国政府和约旦哈希姆王国政府贸易协定", "1979-05-12",
    "1979-05-12", "Beijing", status_src=guide("Jordan", "yuedan"), note=listed("Jordan"))
add("CNKE-TRA", "1531876526772", "/tykfiles/20180718/1531876526784.pdf", "KE", trade("the Republic of Kenya"),
    "中华人民共和国政府和肯尼亚共和国政府贸易协定", "1978-05-23", "1978-11-30", "Nairobi",
    status_src=guide("Kenya", "kenniya"), note=listed("Kenya"))
add("CNKW-TRA", "1531876554323", "/tykfiles/20180718/1531876554335.pdf", "KW", trade("the State of Kuwait"),
    "中华人民共和国政府和科威特国政府贸易协定", "1980-10-06", "1980-12-15", "Kuwait City",
    status_src=guide("Kuwait", "keweite"), note=listed("Kuwait"))
add("CNKZ-TRA", "1531876656440", "/tykfiles/20180718/1531876656453.pdf", "KZ",
    f"Economic and Trade Agreement between {PRC} and the Government of the Republic of Kazakhstan",
    "中华人民共和国政府和哈萨克斯坦共和国政府经济贸易协定", "1991-12-22", "1991-12-22", "Beijing",
    status_src=guide("Kazakhstan", "hasakesitan"),
    note="The Ministry of Commerce country guide for Kazakhstan (2025 edition) lists the economic and trade "
         "cooperation agreement of 22 December 1991 among the agreements concluded.")
add("CNLA-TRA-1997", "1531876764500", "/tykfiles/20180718/1531876764513.pdf", "LA",
    trade("the Lao People's Democratic Republic"), "中华人民共和国政府和老挝人民民主共和国政府贸易协定",
    "1997-06-11", "1997-06-11", "Vientiane", status_src=guide("Laos", "laowo"),
    note="Concluded for five years and extended automatically by one-year periods unless a party gives written "
         "notice three months before expiry. The Ministry of Commerce country guide for Laos (2025 edition) "
         "names it. The trade agreement of 22 December 1988 is not written here.")
add("CNMD-TRA", "1531876679928", "/tykfiles/20180718/1531876679940.pdf", "MD",
    f"Economic and Trade Agreement between {PRC} and the Government of the Republic of Moldova",
    "中华人民共和国政府和摩尔多瓦共和国政府经济贸易协定", "1992-01-18", "1992-01-18", "Chișinău",
    status_src=guide("Moldova", "moerduowa"),
    note="The Ministry of Commerce country guide for Moldova (2025 edition) names it as the first "
         "intergovernmental economic and trade agreement, signed in 1992.")
add("CNML-TRA", "1531876525971", "/tykfiles/20180718/1531876525983.pdf", "ML", trade("the Republic of Mali"),
    "中华人民共和国政府和马里共和国政府贸易协定", "1978-10-07", "1978-10-07", "Bamako",
    status_src=guide("Mali", "mali"), note=listed("Mali"))
add("CNMX-TRA", "1531876485151", "/tykfiles/20180718/1531876485162.pdf", "MX",
    trade("the United Mexican States"), "中华人民共和国政府和墨西哥合众国政府贸易协定", "1973-04-22",
    "1975-11-26", "Beijing", status_src=guide("Mexico", "moxige"), note=listed("Mexico"))
add("CNOM-TRA", "1531876553828", "/tykfiles/20180718/1531876553839.pdf", "OM", trade("the Sultanate of Oman"),
    "中华人民共和国政府和阿曼苏丹国政府贸易协定", "1980-10-14", "1981-01-15", "Beijing",
    status_src=guide("Oman", "aman"),
    note="The Ministry of Commerce country guide for Oman (2025 edition) names it and says it runs for one year "
         "and is extended automatically unless a party proposes in writing to amend or abolish it.")
add("CNPG-TRA", "1531876762659", "/tykfiles/20180718/1531876762671.pdf", "PG",
    trade("the Independent State of Papua New Guinea"), "中华人民共和国政府和巴布亚新几内亚独立国政府贸易协定",
    "1996-07-16", "1996-11-01", "Port Moresby", status_src=guide("Papua New Guinea", "babuyaxinjineiya"),
    note=listed("Papua New Guinea"))
add("CNQA-TRA", "1531876687581", "/tykfiles/20180718/1531876687593.pdf", "QA", trade("the State of Qatar"),
    "中华人民共和国政府与卡塔尔国政府贸易协定", "1993-07-01", "1994-01-27", "Doha",
    status_src=guide("Qatar", "kataer"), note=listed("Qatar"))
add("CNRW-TRA", "1531876477543", "/tykfiles/20180718/1531876477555.pdf", "RW", trade("the Republic of Rwanda"),
    "中华人民共和国政府和卢旺达共和国政府贸易协定", "1972-06-23", "1975-07-06", "Beijing",
    status_src=guide("Rwanda", "luwangda"),
    note="The Ministry of Commerce country guide for Rwanda (2025 edition) names the 1972 trade agreement, under "
         "which trade is paid in convertible currency.")
add("CNTG-TRA", "1531876564379", "/tykfiles/20180718/1531876564391.pdf", "TG", trade("the Togolese Republic"),
    "中华人民共和国政府和多哥共和国政府贸易协定", "1981-03-12", "1984-04-23", "Lomé",
    status_src=guide("Togo", "duoge"),
    note="Grants most-favoured-nation treatment. The Ministry of Commerce country guide for Togo (2025 edition) "
         "names it as the first trade agreement of the two governments.")
add("CNTZ-TRA", "1531876431233", "/tykfiles/20180718/1531876431244.pdf", "TZ",
    trade("the United Republic of Tanzania"), "中华人民共和国政府和坦桑尼亚联合共和国政府贸易协定", "1965-02-10",
    "1965-08-10", "Beijing", status_src=guide("Tanzania", "tansangniya"), note=listed("Tanzania"))
add("CNVU-TRA", "1531876780219", "/tykfiles/20180718/1531876780231.pdf", "VU", trade("the Republic of Vanuatu"),
    "中华人民共和国政府和瓦努阿图共和国政府贸易协定", "1997-01-20", "1997-01-20", "Beijing",
    status_src=guide("Vanuatu", "wanuatu"),
    note="Grants most-favoured-nation treatment. The Ministry of Commerce country guide for Vanuatu "
         "(2025 edition) names it.")
add("CNFM-TRA", "1531876806293", "/tykfiles/20180718/1531876806306.pdf", "FM",
    trade("the Federated States of Micronesia"), "中华人民共和国政府和密克罗尼西亚联邦政府贸易协定", "1999-11-26",
    "1999-11-26", "Palikir", status_src=guide("Micronesia", "mikeluonixiya"), note=listed("Micronesia"))
add("AECN-TRA", "1531876585659", "/tykfiles/20180718/1531876585672.pdf", "AE",
    f"Agreement on Economic, Trade and Technical Cooperation between {PRC} and the Government of the United "
    "Arab Emirates", "中华人民共和国政府与阿拉伯联合酋长国政府经济、贸易、技术合作协定", "1985-11-14",
    "1987-02-21", "Abu Dhabi", status_src=guide("the United Arab Emirates", "alianqiu"),
    note=listed("the United Arab Emirates"))
add("AMCN-TRA", "1531876678193", "/tykfiles/20180718/1531876678205.pdf", "AM",
    f"Economic and Trade Agreement between {PRC} and the Government of the Republic of Armenia",
    "中华人民共和国政府和亚美尼亚共和国政府经济贸易协定", "1992-01-09", "1992-01-09", "Yerevan",
    status_src=guide("Armenia", "yameiniya"), note=listed("Armenia"))
add("BRCN-TRA", "1531876526070", "/tykfiles/20180718/1531876526081.pdf", "BR",
    trade("the Federative Republic of Brazil"), "中华人民共和国政府和巴西联邦共和国政府贸易协定", "1978-01-07",
    "1978-11-22", "Beijing", status_src=guide("Brazil", "baxi"),
    note=listed("Brazil") + " A supplementary protocol was signed on 22 May 1979.")
add("CICN-TRA", "1531876754962", "/tykfiles/20180718/1531876754973.pdf", "CI",
    trade("the Republic of Côte d'Ivoire"), "中华人民共和国政府和科特迪瓦共和国政府贸易协定", "1996-07-08",
    "1996-07-08", "Beijing", status_src=guide("Côte d'Ivoire", "ketediwa"), note=listed("Côte d'Ivoire"))
add("CLCN-TRA", "1531876479907", "/tykfiles/20180718/1531876479919.pdf", "CL", trade("the Republic of Chile"),
    "中华人民共和国政府和智利共和国政府贸易协定", "1971-04-20", "1971-04-20", "Santiago",
    status_src=guide("Chile", "zhili"), note=listed("Chile"))
add("CNJM-TRA", "1531876510280", "/tykfiles/20180718/1531876510292.pdf", "JM", trade("Jamaica"),
    "中华人民共和国政府和牙买加政府贸易协定", "1976-09-26", "1976-09-26", "Beijing",
    status_src=guide("Jamaica", "yamaijia"), note=listed("Jamaica"))
add("CNMM-TRA-1971", "1531876474649", "/tykfiles/20180718/1531876474662.pdf", "MM", trade("the Union of Burma"),
    "中华人民共和国政府和缅甸联邦政府贸易协定", "1971-11-19", "1971-11-19", "Beijing",
    status_src=guide("Myanmar", "miandian"),
    note="Grants most-favoured-nation treatment. Valid until 31 December 1972 and extended automatically year "
         "by year unless a party gives written notice three months before expiry. The Ministry of Commerce "
         "country guide for Myanmar (2025 edition) names it. The trade agreements of 1954, 1958 and 1961 are "
         "not written here.")
add("CNPH-TRA", "1531876504799", "/tykfiles/20180718/1531876504811.pdf", "PH",
    trade("the Republic of the Philippines"), "中华人民共和国政府和菲律宾共和国政府贸易协定", "1975-06-09",
    "1975-06-09", "Beijing", status_src=guide("the Philippines", "feilvbin"),
    note=listed("the Philippines") + " The long-term trade agreement of 8 July 1979 is not written here.")
add("CNSA-TRA", "1531876668083", "/tykfiles/20180718/1531876668095.pdf", "SA",
    f"Agreement on Economic, Trade, Investment and Technical Cooperation between {PRC} and the Government of the "
    "Kingdom of Saudi Arabia", "中华人民共和国政府和沙特阿拉伯王国政府经济、贸易、投资和技术合作协定",
    "1992-11-05", "1993-01-12", "Beijing", status_src=guide("Saudi Arabia", "shatealabo", "2026"),
    note=listed("Saudi Arabia", "2026") + " The two governments exchanged notes granting each other "
         "most-favoured-nation treatment in trade in 1993.")
add("CNUA-TRA", "1531876674342", "/tykfiles/20180718/1531876674354.pdf", "UA",
    f"Agreement on Economic and Trade Cooperation between {PRC} and the Government of Ukraine",
    "中华人民共和国政府和乌克兰政府经济贸易合作协定", "1992-08-08", "1992-08-08", "Beijing",
    status_src=guide("Ukraine", "wukelan", "2021"), note=listed("Ukraine", "2021"))
add("CNUZ-TRA", "1531876667232", "/tykfiles/20180718/1531876667244.pdf", "UZ",
    f"Economic and Trade Agreement between {PRC} and the Government of the Republic of Uzbekistan",
    "中华人民共和国政府和乌兹别克斯坦共和国政府经济贸易协定", "1992-01-02", "1992-01-02", "Tashkent",
    status_src=guide("Uzbekistan", "wuzibieke"), note=listed("Uzbekistan"))
add("CNMN-TRA", "1531876656691", "/tykfiles/20180718/1531876656703.pdf", "MN",
    trade("the Mongolian People's Republic"), "中华人民共和国政府和蒙古人民共和国政府贸易协定", "1991-01-10",
    "1991-01-10", "Ulaanbaatar", status_src=guide("Mongolia", "mengguguo"),
    note="The Ministry of Commerce country guide for Mongolia (2025 edition) says the two governments concluded "
         "a new trade agreement in 1991 that replaced clearing trade with trade in convertible currency.")
add("CNMA-TRA-1995", "1531876734096", "/tykfiles/20180718/1531876734108.pdf", "MA",
    f"Economic and Trade Agreement between {PRC} and the Government of the Kingdom of Morocco",
    "中华人民共和国政府和摩洛哥王国政府经济和贸易协定", "1995-03-28", "1995-03-28", "Rabat",
    status_src=guide("Morocco", "moluoge"),
    note=listed("Morocco") + " The guide dates the first intergovernmental trade agreement to 1958; it and the "
         "long-term trade agreement of 18 March 1975 are not written here.")
add("CNFJ-TRA", "1531876780596", "/tykfiles/20180718/1531876780609.pdf", "FJ",
    trade("the Sovereign Democratic Republic of Fiji"), "中华人民共和国政府和斐济主权民主共和国政府贸易协定",
    "1997-12-11", "1997-12-11", "Beijing", status_src=guide("Fiji", "feiji"),
    note="The Ministry of Commerce country guide for Fiji (2025 edition) lists an agreement on trade cooperation "
         "among the bilateral economic and trade agreements; this is the only trade agreement of the two "
         "governments in the treaty database.")
add("CNRU-TRA", "1531876678681", "/tykfiles/20180718/1531876678693.pdf", "RU",
    f"Agreement on Economic and Trade Relations between {PRC} and the Government of the Russian Federation",
    "中华人民共和国政府和俄罗斯联邦政府关于经济贸易关系的协定", "1992-03-05", "1992-03-05", "Beijing",
    status_src=guide("Russia", "eluosi"),
    note="Concluded for five years and extended automatically by one-year periods unless a party gives written "
         "notice six months before expiry. " + listed("Russia"))
add("BACN-TRA", "1531876816889", "/tykfiles/20180718/1531876816902.pdf", "BA",
    "Economic and Trade Agreement between the People's Republic of China and Bosnia and Herzegovina",
    "中华人民共和国与波斯尼亚和黑塞哥维那经济贸易协定", "2000-05-16", "2000-08-01", "Sarajevo",
    status_src=guide("Bosnia and Herzegovina", "bohei"), note=listed("Bosnia and Herzegovina"))

# --- chains: the successor's text ends the earlier agreement -------------------------------------------------
add("CNMG-TRA", "1531876488813", "/tykfiles/20180718/1531876488825.pdf", "MG", trade("the Malagasy Republic"),
    "中华人民共和国政府和马尔加什共和国政府贸易协定", "1974-01-18", "1974-01-18", "Beijing", "superseded",
    ended="1995-06-30", ended_by="CNMG-TRA-1995", superseded_by="CNMG-TRA-1995",
    note="Ended when the 1995 agreement on trade, economic and technical cooperation entered into force.")
add("CNMG-TRA-1995", "1531876730305", "/tykfiles/20180718/1531876730317.pdf", "MG",
    f"Agreement on Trade, Economic and Technical Cooperation between {PRC} and the Government of the Republic "
    "of Madagascar", "中华人民共和国政府和马达加斯加共和国政府贸易、经济和技术合作协定", "1995-06-30",
    "1995-06-30", "Antananarivo", supersedes="CNMG-TRA", status_src=guide("Madagascar", "madajiasijia"),
    note="Concluded for three years and extended automatically by three-year periods unless a party gives "
         "written notice three months before expiry. It ends the trade agreement of 18 January 1974. "
         "The Ministry of Commerce country guide for Madagascar (2025 edition) names both agreements.")
add("CNTJ-TRA", "1531876669734", "/tykfiles/20180718/1531876669746.pdf", "TJ",
    f"Economic and Trade Agreement between {PRC} and the Government of the Republic of Tajikistan",
    "中华人民共和国政府和塔吉克斯坦共和国政府经济贸易协定", "1992-01-05", "1992-01-05", "Dushanbe", "superseded",
    ended="1996-09-16", ended_by="CNTJ-TRA-1996", superseded_by="CNTJ-TRA-1996",
    note="Ended on the date of signature of the 1996 agreement on economic and trade relations.")
add("CNTJ-TRA-1996", "1531876748933", "/tykfiles/20180718/1531876748945.pdf", "TJ",
    f"Agreement on Economic and Trade Relations between {PRC} and the Government of the Republic of Tajikistan",
    "中华人民共和国政府和塔吉克斯坦共和国政府经济贸易关系协定", "1996-09-16", "1996-09-16", "Beijing",
    supersedes="CNTJ-TRA", status_src=guide("Tajikistan", "tajikesitan"),
    note="Concluded for five years and extended automatically by one-year periods unless a party gives written "
         "notice six months before expiry. It ends the economic and trade agreement of 5 January 1992 from its "
         "own signature. " + listed("Tajikistan"))
add("CNTM-TRA", "1531876665440", "/tykfiles/20180718/1531876665452.pdf", "TM",
    f"Economic and Trade Agreement between {PRC} and the Government of Turkmenistan",
    "中华人民共和国政府和土库曼斯坦政府经济贸易协定", "1992-01-07", "1992-01-07", "Ashgabat", "superseded",
    ended="2012-01-20", ended_by="CNTM-TRA-2011", superseded_by="CNTM-TRA-2011",
    note="Ended when the 2011 agreement on economic and trade cooperation entered into force.")
add("CNTM-TRA-2011", "1531876959844", "/tykfiles/20180718/1531876959856.pdf", "TM",
    f"Agreement on Economic and Trade Cooperation between {PRC} and the Government of Turkmenistan",
    "中华人民共和国政府和土库曼斯坦政府经济贸易合作协定", "2011-11-23", "2012-01-20", "Beijing",
    supersedes="CNTM-TRA", status_src=guide("Turkmenistan", "tukumansitan"),
    note="Concluded for five years and extended automatically by five-year periods unless a party gives written "
         "notice six months before expiry. It ends the economic and trade agreement of 7 January 1992. "
         + listed("Turkmenistan"))
add("CNZW-TRA", "1531876564801", "/tykfiles/20180718/1531876564813.pdf", "ZW", trade("the Republic of Zimbabwe"),
    "中华人民共和国政府和津巴布韦共和国政府贸易协定", "1981-05-14", "1981-11-01", "Beijing", "superseded",
    ended="1999-03-22", ended_by="CNZW-TRA-1996", superseded_by="CNZW-TRA-1996",
    note="Ended when the 1996 agreement on trade, economic and technical cooperation entered into force.")
add("CNZW-TRA-1996", "1531876754844", "/tykfiles/20180718/1531876754857.pdf", "ZW",
    f"Agreement on Trade, Economic and Technical Cooperation between {PRC} and the Government of the Republic "
    "of Zimbabwe", "中华人民共和国政府和津巴布韦共和国政府贸易、经济和技术合作协定", "1996-05-21", "1999-03-22",
    "Harare", supersedes="CNZW-TRA", status_src=guide("Zimbabwe", "jinbabuwei"),
    note="Concluded for three years and extended automatically by three-year periods unless a party gives "
         "written notice three months before expiry. It ends the trade agreement of 14 May 1981, which the "
         "Ministry of Commerce country guide for Zimbabwe (2025 edition) still lists among the four main "
         "economic and trade agreements of the two governments.")
add("CNKG-TRA", "1531876667866", "/tykfiles/20180718/1531876667878.pdf", "KG",
    f"Economic and Trade Agreement between {PRC} and the Government of the Republic of Kyrgyzstan",
    "中华人民共和国政府和吉尔吉斯斯坦共和国政府经济贸易协定", "1992-01-06", "1992-01-06", "Bishkek", "superseded",
    ended="1998-04-27", ended_by="CNKG-TRA-1998", superseded_by="CNKG-TRA-1998",
    note="Ended on the date of signature of the 1998 agreement on economic and trade cooperation.")
add("CNKG-TRA-1998", "1531876783891", "/tykfiles/20180718/1531876783904.pdf", "KG",
    f"Agreement on Economic and Trade Cooperation between {PRC} and the Government of the Kyrgyz Republic",
    "中华人民共和国政府和吉尔吉斯共和国政府经济贸易合作协定", "1998-04-27", "1998-04-27", "Beijing",
    supersedes="CNKG-TRA", status_src=guide("Kyrgyzstan", "jierjisi"),
    note="Concluded for five years and extended automatically by one-year periods unless a party gives written "
         "notice six months before expiry. It ends the economic and trade agreement of 6 January 1992 from its "
         "own signature; the Ministry of Commerce country guide for Kyrgyzstan (2025 edition) still lists that "
         "earlier agreement.")
add("CNNP-TRA-1968", "1531876454323", "/tykfiles/20180718/1531876454335.pdf", "NP",
    f"Trade Agreement between {PRC} and His Majesty's Government of Nepal",
    "中华人民共和国政府和尼泊尔国王陛下政府贸易协定", "1968-05-28", "1968-05-19", "Beijing", "superseded",
    ended="1974-05-31", ended_by="CNNP-TRA-1974", superseded_by="CNNP-TRA-1974",
    note="Valid for two years from 19 May 1968, before its signature, and extended automatically by two-year "
         "periods. Replaced by the trade and payments agreement of 31 May 1974 (Article 14). The Ministry of "
         "Commerce country guide for Nepal (2025 edition) counts it as the second of four trade agreements, "
         "the first being that of 22 November 1964.")
add("CNNP-TRA-1974", "1531876489079", "/tykfiles/20180718/1531876489092.pdf", "NP",
    f"Trade and Payments Agreement between {PRC} and His Majesty's Government of Nepal",
    "中华人民共和国政府和尼泊尔国王陛下政府贸易和支付协定", "1974-05-31", "1974-05-31", "Kathmandu",
    "superseded", ended="1981-11-22", ended_by="CNNP-TRA-1981", supersedes="CNNP-TRA-1968",
    superseded_by="CNNP-TRA-1981",
    note="Concluded for three years and extended automatically by three-year periods. Replaced by the trade and "
         "payments agreement of 22 November 1981.")
add("CNNP-TRA-1981", "1531876564078", "/tykfiles/20180718/1531876564089.pdf", "NP",
    f"Trade and Payments Agreement between {PRC} and His Majesty's Government of Nepal",
    "中华人民共和国政府和尼泊尔国王陛下政府贸易和支付协定", "1981-11-22", "1981-11-22", "Kathmandu",
    supersedes="CNNP-TRA-1974", status_src=guide("Nepal", "niboer"),
    note="Concluded for three years and extended automatically by three-year periods unless a party gives "
         "written notice six months before expiry. It replaces the trade and payments agreement of 31 May 1974. "
         "The Ministry of Commerce country guide for Nepal (2025 edition) says this fourth trade agreement is "
         "the one applied today.")

# --- European Union ---------------------------------------------------------------------------------------------
EU78 = "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:21978A0403(01)"
EU85 = "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:21985A0919(01)"
add("EUCN-TRA", "1531876527487", "/tykfiles/20180718/1531876527499.pdf", "EU",
    "Trade Agreement between the European Economic Community and the People's Republic of China",
    "中华人民共和国和欧洲经济共同体贸易协定", "1978-04-03", "1978-06-01", "Brussels", "superseded", ptype="intblock",
    ended="1985-09-30", ended_by="EUCN-TRA-1985", superseded_by="EUCN-TRA-1985", extra_links=[(EU78, "treaty_text")],
    note="Replaced by the 1985 agreement on trade and economic cooperation (Article 17 of that agreement). "
         "Dates from EUR-Lex, which gives 30 September 1985 as the end of validity.")
add("EUCN-TRA-1985", "1531876598113", "/tykfiles/20180718/1531876598125.pdf", "EU",
    "Agreement on trade and economic cooperation between the European Economic Community and the People's "
    "Republic of China", "中华人民共和国和欧洲经济共同体贸易和经济合作协定", "1985-05-21", "1985-10-01", "Brussels",
    ptype="intblock", supersedes="EUCN-TRA", status_src=(EURLEX, EU85), extra_links=[(EU85, "treaty_text")],
    note="Concluded for five years and extended automatically by one-year periods unless a party gives written "
         "notice six months before expiry. It replaces the trade agreement of 3 April 1978 (Article 17). "
         "EUR-Lex records it as in force.")

# --- in force: concluded in 2000 or later, or relied on by a later text ----------------------------------------
add("CFCN-TRA-2000", "1531876813220", "/tykfiles/20180718/1531876813232.pdf", "CF",
    f"Agreement on Trade, Economic and Technical Cooperation between {PRC} and the Government of the Central "
    "African Republic", "中华人民共和国政府和中非共和国政府贸易、经济和技术合作协定", "2000-11-03", "2000-11-03",
    "Bangui", note="Concluded for five years and extended automatically by one-year periods unless a party asks "
                   "in writing 90 days before expiry to end it. " + RECENT + " The trade agreement of "
                   "16 November 1976 is not written here.")
add("CNMV-TRA", "1531876862197", "/tykfiles/20180718/1531876862209.pdf", "MV",
    f"Agreement on Trade and Economic Cooperation between {PRC} and the Government of the Republic of Maldives",
    "中华人民共和国政府和马尔代夫共和国政府贸易和经济合作协定", "2005-03-28", "2005-03-28", "Malé", note=RECENT)
add("CNTL-TRA", "1531876853141", "/tykfiles/20180718/1531876853153.pdf", "TL",
    trade("the Democratic Republic of Timor-Leste"), "中华人民共和国政府和东帝汶民主共和国政府贸易协定",
    "2003-09-17", "2003-09-17", "Beijing", note=RECENT)
ID11 = ("Agreement between the Government of the People's Republic of China and the Government of the Republic "
        "of Indonesia on Expanding and Deepening Bilateral Economic and Trade Cooperation (2011)")
add("CNID-TRA-1990", "1531876644250", "/tykfiles/20180718/1531876644262.pdf", "ID",
    trade("the Republic of Indonesia"), "中华人民共和国政府和印度尼西亚共和国政府贸易协定", "1990-08-08",
    "1990-08-08", "Jakarta", status_src=(f"{MFA}, {ID11}", detail("1531876960211")),
    note="Concluded for one year and extended automatically year by year unless a party gives written notice "
         "three months before expiry. The 2011 agreement of the two governments on expanding and deepening "
         "bilateral economic and trade cooperation cites it in its preamble. The trade agreements of 1953 and "
         "1956 are not written here.")

# --- ended by a later agreement that is not written (no confirmed status or no entry-into-force date) ---------
add("CNET-TRA", "1531876469436", "/tykfiles/20180718/1531876469447.pdf", "ET",
    f"Trade Agreement between {PRC} and the Imperial Ethiopian Government",
    "中华人民共和国政府和埃塞俄比亚帝国政府贸易协定", "1971-10-09", "1971-10-09", "Beijing", "superseded",
    ended="1976-06-30", ended_by="CNET-TRA-1976", superseded_by="CNET-TRA-1976",
    note="Ended when the 1976 trade agreement entered into force.")
add("CNET-TRA-1976", "1531876513391", "/tykfiles/20180718/1531876513403.pdf", "ET",
    f"Trade Agreement between {PRC} and the Provisional Military Government of Socialist Ethiopia",
    "中华人民共和国政府和社会主义埃塞俄比亚临时军政府贸易协定", "1976-06-30", "1976-06-30", "Beijing", "terminated",
    ended="1996-08-15", ended_by="ET1996", supersedes="CNET-TRA",
    note="Grants most-favoured-nation treatment. It ends the trade agreement of 9 October 1971. Ended when the "
         "agreement on trade, economic and technical cooperation of 13 May 1996 entered into force on "
         "15 August 1996; no current source checked here confirms the status of that agreement, which is not "
         "in the registry.")
add("CNIQ-TRA-1964", "1531876427413", "/tykfiles/20180718/1531876427425.pdf", "IQ", trade("the Republic of Iraq"),
    "中华人民共和国政府和伊拉克共和国政府贸易协定", "1964-09-23", "1964-12-20", "Beijing", "superseded",
    ended="1981-07-15", ended_by="CNIQ-TRA-1981", superseded_by="CNIQ-TRA-1981",
    note="Concluded for one year and renewed automatically year by year. Replaced, with its protocols and "
         "exchanges of letters, when the 1981 trade agreement entered into force. The trade agreements of 1959 "
         "and 1960 are not written here.")
add("CNIQ-TRA-1981", "1531876564283", "/tykfiles/20180718/1531876564294.pdf", "IQ", trade("the Republic of Iraq"),
    "中华人民共和国政府和伊拉克共和国政府贸易协定", "1981-05-08", "1981-07-15", "Beijing", "terminated",
    ended="1998-08-10", ended_by="IQ1997", supersedes="CNIQ-TRA-1964",
    note="Grants most-favoured-nation treatment. It replaces the trade agreement of 23 September 1964. Ended when "
         "the agreement on trade and economic and technical cooperation of 6 August 1997 entered into force on "
         "10 August 1998; no current source checked here confirms the status of that agreement, which is not "
         "in the registry.")
add("BDCN-TRA-1989", "1531876637940", "/tykfiles/20180718/1531876637951.pdf", "BD",
    trade("the People's Republic of Bangladesh"), "中华人民共和国政府和孟加拉人民共和国政府贸易协定", "1989-11-18",
    "1990-01-01", "Dhaka", "terminated", ended="1993-01-01", ended_by="BD1992",
    note="Ended when the trade agreement of 21 December 1992 entered into force on 1 January 1993; no current "
         "source checked here confirms the status of that agreement, which is not in the registry. The trade "
         "agreement of 4 January 1977 is not written here.")
add("BJCN-TRA", "1531876477876", "/tykfiles/20180718/1531876477888.pdf", "BJ",
    f"Trade and Payments Agreement between {PRC} and the Government of the Republic of Dahomey",
    "中华人民共和国政府和达荷美共和国政府贸易和支付协定", "1972-12-29", "1972-12-29", "Beijing", "terminated",
    ended="1982-07-07", ended_by="BJ1982",
    note="Abrogated by the trade agreement of 7 July 1982 from its signature. That agreement is not in the "
         "registry: the Ministry of Commerce country guide for Benin (2025 edition) also names a later agreement "
         "on trade, economic and technical cooperation that the treaty database does not hold.")
add("CNTN-TRA-1979", "1531876539633", "/tykfiles/20180718/1531876539645.pdf", "TN",
    trade("the Republic of Tunisia"), "中华人民共和国政府和突尼斯共和国政府贸易协定", "1979-05-17", "1979-05-17",
    "Beijing", "terminated", ended="1995-03-18", ended_by="TN1995",
    note="Valid until 16 May 1980 and extended automatically year by year. Ended on the signature of the "
         "agreement on trade, economic and technical cooperation of 18 March 1995, which is not in the registry "
         "because the treaty database gives no date of entry into force for it. The trade agreement of "
         "25 September 1958 is not written here.")

# Texts of successors that are not in the registry: (objid, MFA text path).
SUCCESSOR_TEXT = {
    "ET1996": ("1531876755288", "/tykfiles/20180718/1531876755301.pdf"),
    "IQ1997": ("1531876764400", "/tykfiles/20180718/1531876764412.pdf"),
    "BD1992": ("1531876668138", "/tykfiles/20180727/1532656749787.pdf"),
    "BJ1982": ("1531876570232", "/tykfiles/20180718/1531876570245.pdf"),
    "TN1995": ("1531876733772", "/tykfiles/20180718/1531876733784.pdf"),
}

# Existing records that the treaty database also lists: (objid, MFA text path, Chinese title).
ENRICH = {
    "AUCN-TRA": ("1531876485202", "/tykfiles/20180718/1531876485214.pdf", "中华人民共和国政府和澳大利亚政府贸易协定"),
    "CHCN-TRA": ("1531876493605", "/tykfiles/20180718/1531876493617.pdf", "中华人民共和国和瑞士联邦贸易协定"),
    "CNUS-TRA": ("1531876539683", "/tykfiles/20180718/1531876539695.pdf", "中华人民共和国和美利坚合众国贸易关系协定"),
}


def ordered(record: dict) -> dict:
    unknown = set(record) - set(FIELD_ORDER)
    if unknown:
        raise SystemExit(f"{record.get('id')}: unknown fields {sorted(unknown)}")
    return {k: record[k] for k in FIELD_ORDER if k in record}


def prov_entry(field: str, source: str, url: str) -> dict:
    return {"field": field, "source": source, "url": url, "retrieved_at": TODAY}


def text_of(ref: str) -> str:
    """URL of the text that ends an agreement: a registry record's MFA text, or a successor outside it."""
    if ref in A:
        return pdf(A[ref]["path"])
    return pdf(SUCCESSOR_TEXT[ref][1])


def build_new(rid: str, a: dict) -> dict:
    if (DATA / f"{rid}.yaml").exists():
        raise SystemExit(f"{rid}: exists, but marked new")
    parties = [{"id": a["partner"], "type": a["ptype"]}, {"id": "CN", "type": "country"}]
    if a["ptype"] == "country":
        parties.sort(key=lambda p: p["id"])
    record = {
        "id": rid, "name": a["name"], "other_names": [{"lang": "zh", "name": a["zh"]}],
        "agreement_type": "trade_relations", "status": a["status"], "signed": a["signed"],
        "in_force": a["in_force"], "parties": parties,
    }
    if a["ended"]:
        record["ended"] = a["ended"]
    if a["supersedes"]:
        record["supersedes"] = a["supersedes"]
    if a["superseded_by"]:
        record["superseded_by"] = a["superseded_by"]
    record["links"] = ([{"url": detail(a["objid"]), "type": "website"}, {"url": pdf(a["path"]), "type": "treaty_text"}]
                       + [{"url": u, "type": t} for u, t in a["extra_links"]])
    record["notes"] = f"Signed at {a['place']}. {a['note']}".strip()
    record["verification"] = "official"
    record["last_verified"] = TODAY
    src_url = detail(a["objid"])
    dates_src = (EURLEX, EU85 if rid == "EUCN-TRA-1985" else EU78) if a["ptype"] == "intblock" else (MFA, src_url)
    prov = [prov_entry("name", MFA, src_url), prov_entry("other_names", MFA, src_url),
            prov_entry("parties", MFA, src_url), prov_entry("signed", *dates_src),
            prov_entry("in_force", *dates_src)]
    if a["status"] == "in_force":
        if a["status_src"]:
            prov.append(prov_entry("status", *a["status_src"]))
        else:
            prov.append(prov_entry("status", MFA, src_url))
    else:
        ender = text_of(a["ended_by"])
        prov.append(prov_entry("status", MFA, ender))
        prov.append(prov_entry("ended", *(dates_src if a["ptype"] == "intblock" else (MFA, ender))))
    for key in ("supersedes", "superseded_by"):
        if a[key]:
            prov.append(prov_entry(key, MFA, text_of(a[key] if key == "superseded_by" else rid)))
    prov.append(prov_entry("notes", MFA, pdf(a["path"])))
    record["provenance"] = prov
    return ordered(record)


def enrich(rid: str, objid: str, path: str, zh: str) -> dict:
    record = yaml.safe_load((DATA / f"{rid}.yaml").read_text(encoding="utf-8"))
    names = record.get("other_names") or []
    if not any(n.get("lang") == "zh" for n in names):
        record["other_names"] = names + [{"lang": "zh", "name": zh}]
    links = record.get("links") or []
    for url, kind in ((detail(objid), "website"), (pdf(path), "treaty_text")):
        if not any(link["url"] == url for link in links):
            links.append({"url": url, "type": kind})
    record["links"] = links
    if not any(p["field"] == "other_names" and p.get("url") == detail(objid) for p in record["provenance"]):
        record["provenance"].append(prov_entry("other_names", MFA, detail(objid)))
    record["last_verified"] = TODAY
    return ordered(record)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    out = {rid: build_new(rid, a) for rid, a in A.items()}
    out.update({rid: enrich(rid, *v) for rid, v in ENRICH.items()})
    for rid, record in out.items():
        text = yaml.safe_dump(record, sort_keys=False, allow_unicode=True, width=120)
        if args.dry_run:
            print(text)
        else:
            (DATA / f"{rid}.yaml").write_text(text, encoding="utf-8")
    counts: dict[str, int] = {}
    for a in A.values():
        counts[a["status"]] = counts.get(a["status"], 0) + 1
    print(f"{len(A)} new ({counts}), {len(ENRICH)} enriched")


if __name__ == "__main__":
    main()
