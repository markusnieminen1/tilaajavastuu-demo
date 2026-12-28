"""Contractor's Liability Act 1233/2006 from Finlex open data (consolidated, free of copyright: Copyright Act 9 §)."""

import re
import xml.etree.ElementTree as ET
from pathlib import Path

SOURCE = "Tilaajavastuulaki 1233/2006"
SOURCE_URL = "https://www.finlex.fi/fi/lainsaadanto/2006/1233"
# The version is the latest amendment, here 729/2025.
XML_URL = (
    "https://opendata.finlex.fi/finlex/avoindata/v1/akn/fi/act/statute-consolidated"
    "/2006/1233/fin@20250729"
)
XML_PATH = Path(__file__).parent / "data" / "1233-2006.xml"

AKN = "{http://docs.oasis-open.org/legaldocml/ns/akn/3.0}"
AMENDMENT_MARK = re.compile(r"\(\d+\.\d+\.\d{4}/\d+\)")


def chunks() -> list[dict]:
    act = ET.parse(XML_PATH).getroot()
    drop_amendment_marks(act)
    version = act.find(f".//{AKN}FRBRversionNumber").get("value")
    # Sections of the body only: amending Acts' entry-into-force provisions are not sections.
    sections = act.iterfind(f".//{AKN}body//{AKN}section")
    return [chunk for section in sections for chunk in section_chunks(section, version)]


def drop_amendment_marks(act: ET.Element) -> None:
    """Finlex's "(10.8.2012/469)" after a provision is an editor's note, not law text."""
    for ref in act.iter(f"{AKN}ref"):
        if AMENDMENT_MARK.fullmatch(ref.text or ""):
            ref.text = ""


def section_chunks(section: ET.Element, version: str) -> list[dict]:
    number = clean(section.find(f"{AKN}num"))
    title = section.find(f"{AKN}heading")
    heading = number if title is None else f"{number} {clean(title)}"
    metadata = {
        "source": SOURCE,
        "section": number,
        "source_url": SOURCE_URL,
        "type": "laki",
        "language": "fi",
        "version": version,
    }
    if title is not None:
        metadata["title"] = clean(title)
    subsections = section.findall(f"{AKN}subsection")
    if len(subsections) < 2:
        # A repealed section has its note directly in the section, with no subsection.
        body = [child for child in section if child.tag not in (f"{AKN}num", f"{AKN}heading")]
        return [chunk(heading, body, metadata)]
    return [
        chunk(heading, [subsection], metadata | {"subsection": f"{position} mom."})
        for position, subsection in enumerate(subsections, start=1)
    ]


def chunk(heading: str, elements: list[ET.Element], metadata: dict) -> dict:
    body = [line for element in elements for line in lines(element)]
    return {"content": "\n".join([heading, *body]), "metadata": metadata}


def lines(element: ET.Element) -> list[str]:
    """One line per paragraph of text, list items starting with their number."""
    if element.tag == f"{AKN}p":
        return [clean(element)]
    number = element.find(f"{AKN}num")
    inner = [line for child in element if child is not number for line in lines(child)]
    if number is not None:
        inner[0] = f"{clean(number)} {inner[0]}"
    return inner


def clean(element: ET.Element) -> str:
    return " ".join("".join(element.itertext()).split())
