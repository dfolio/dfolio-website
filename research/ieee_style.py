# scripts/ieee_style.py
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import html
import re
from typing import Iterable

import bibtexparser
from bibtexparser.middlewares import ResolveStringReferencesMiddleware


@dataclass(frozen=True)
class AuthorRule:
    family: str
    given: str
    role: str = "aut"
    end_year: int | None = None
    orcid: str | None = None


DFOLIO = AuthorRule(family="Folio", given="David", role="aut", orcid="0000-0001-9430-6091")

COAUTHORS: list[AuthorRule] = [
    AuthorRule("Ferreira", "Antoine", "aut", 2014, orcid="0000-0001-6295-3876"),
]
SUPERVISED: list[AuthorRule] = [
    AuthorRule("Belharet", "Karim", "dgs", 2014, orcid="0000-0003-0348-5157"),
    AuthorRule("Amari", "Nabil", "dgs", 2017),
    AuthorRule("Kim", "Jungsik", "dgs", 2013),
    AuthorRule("Dahmen", "Christian", "dgs", 2017),
    AuthorRule("Li", "Tao", "dgs", 2017),
    AuthorRule("Jang", "Bumjin", "dgs", 2017),
    AuthorRule("Mellal", "Lyès", "dgs", 2022, orcid="0000-0002-6330-930X"),
    AuthorRule("Sarkis", "Bruno", "dgs", 2019),
    AuthorRule("Wu", "Jiaen", "dgs", 2023),
    AuthorRule("Chen", "Ruipeng", "dgs", 2023),
    AuthorRule("Botros", "Karim", "dgs", 2030),
]


@dataclass(frozen=True)
class ParsedName:
    given: str
    family: str

    @property
    def initials(self) -> str:
        parts = re.split(r"[\s\-]+", self.given.strip())
        return " ".join(f"{p[0].upper()}." for p in parts if p)

    @property
    def ieee_display(self) -> str:
        return f"{self.initials} {self.family}".strip() if self.initials else self.family

    @property
    def full_name(self) -> str:
        return f"{self.given} {self.family}".strip() if self.given else self.family


def load_bib(bib_path: str | Path) -> list[dict[str, str]]:
    """Load and normalize BibTeX/BibLaTeX entries into plain dictionaries."""
    raw_text = Path(bib_path).read_text(encoding="utf-8")
    library = bibtexparser.parse_string(
        raw_text,
        append_middleware=[ResolveStringReferencesMiddleware()],
    )

    entries: list[dict[str, str]] = []
    for entry in library.entries:
        record = {
            "key": entry.key,
            "entrytype": entry.entry_type.lower(),
        }
        for field in entry.fields:
            record[field.key.lower()] = str(field.value).strip()
        entries.append(record)
    return entries


def parse_author_name(raw_name: str) -> ParsedName:
    """Parse 'Last, First' or 'First Last' into given and family components."""
    cleaned = re.sub(r"[{}]", "", raw_name).strip()
    if "," in cleaned:
        family, given = [part.strip() for part in cleaned.split(",", 1)]
        return ParsedName(given=given, family=family)
    tokens = cleaned.split()
    if len(tokens) <= 1:
        return ParsedName(given="", family=cleaned)
    return ParsedName(given=" ".join(tokens[:-1]), family=tokens[-1])


def split_authors(author_field: str) -> list[ParsedName]:
    """Split a BibTeX/BibLaTeX author string on ' and '."""
    if not author_field:
        return []
    return [
        parse_author_name(chunk)
        for chunk in re.split(r"\s+and\s+", author_field.strip())
        if chunk.strip()
    ]


def _orcid_for_person(person: ParsedName) -> str | None:
    if person.family.casefold() == DFOLIO.family.casefold():
        return DFOLIO.orcid
    for rule in SUPERVISED:
        if person.family.casefold() == rule.family.casefold() and person.given.casefold() == rule.given.casefold():
            return rule.orcid
    for rule in COAUTHORS:
        if person.family.casefold() == rule.family.casefold() and person.given.casefold() == rule.given.casefold():
            return rule.orcid
    return None


def format_author_seo(person: ParsedName, pub_year: int | None) -> str:
    """Render an author with Schema.org SEO attributes, ORCID link, and role rules."""
    label = html.escape(person.ieee_display)
    full = html.escape(person.full_name)
    classes: list[str] = ["bib-author"]

    if person.family.casefold() == DFOLIO.family.casefold():
        classes.append("bib-me")
    else:
        for rule in SUPERVISED:
            if person.family.casefold() == rule.family.casefold() and person.given.casefold() == rule.given.casefold():
                active = (
                    pub_year is None
                    or rule.end_year is None
                    or pub_year <= rule.end_year
                )
                if active:
                    classes.append("bib-supervised")
                break
          
        for rule in COAUTHORS:
            if person.family.casefold() == rule.family.casefold() and person.given.casefold() == rule.given.casefold():
                classes.append("bib-coauthor")
                break

    orcid_id = _orcid_for_person(person)
    name_html = (
        f'<span itemprop="givenName">{html.escape(person.given)}</span> '
        f'<span itemprop="familyName">{html.escape(person.family)}</span>'
        f'<span class="sr-only visually-hidden">{label}</span>'
    )
    if orcid_id:
        orcid_esc = html.escape(orcid_id)
        name_html = (
            f'<a href="https://orcid.org/{orcid_esc}" itemprop="sameAs" '
            f'rel="noopener noreferrer">{name_html}</a>'
        )

    class_attr = " ".join(classes)
    return (
        f'<span class="{class_attr}" itemprop="author" itemscope '
        f'itemtype="https://schema.org/Person">'
        f'<meta itemprop="name" content="{full}" />'
        f"{name_html}"
        f"</span>"
    )


def _year_sort_key(entry: dict[str, str]) -> int:
    date_val = entry.get("date") or entry.get("year") or ""
    match = re.search(r"\d{4}", date_val)
    return -int(match.group(0)) if match else -9999


def filter_and_sort(
    entries: Iterable[dict[str, str]],
    *,
    entrytype: str | None = None,
    entrysubtype: str | None = None,
    exclude_subtype: str | None = None,
) -> list[dict[str, str]]:
    """Filter entries by type/subtype and sort newest-first (ydnt-style)."""
    filtered: list[dict[str, str]] = []
    for item in entries:
        if item["entrytype"] in {"set", "xdata"}:
            continue
        if entrytype and item["entrytype"] != entrytype.lower():
            continue
        sub = item.get("entrysubtype", "")
        if entrysubtype and sub != entrysubtype:
            continue
        if exclude_subtype and sub == exclude_subtype:
            continue
        filtered.append(item)

    filtered.sort(
        key=lambda e: (
            e.get("presort") or e.get("sortkey") or "mm",
            _year_sort_key(e),
            (e.get("author") or e.get("editor") or "").lower(),
            (e.get("title") or "").lower(),
        )
    )
    return filtered


def _format_ieee_authors(people: list[ParsedName], pub_year: int | None) -> str:
    rendered = [format_author_seo(p, pub_year) for p in people]
    if not rendered:
        return ""
    if len(rendered) == 1:
        return rendered[0]
    if len(rendered) == 2:
        return f"{rendered[0]} and {rendered[1]}"
    return f"{', '.join(rendered[:-1])}, and {rendered[-1]}"


def _format_pages(pages: str) -> str:
    normalized = re.sub(r"--+", "–", pages.strip())
    if not normalized:
        return ""
    prefix = "p." if "–" not in normalized and "-" not in normalized else "pp."
    return f"{prefix} {normalized}"


def format_ieee_list(entries: list[dict[str, str]]) -> str:
    """Render entries following IEEE CSL ordering and punctuation across entry types."""
    lines: list[str] = []
    for idx, item in enumerate(entries, start=1):
        key = re.sub(r"[^_a-zA-Z0-9-]", "", item["key"])
        entrytype = item.get("entrytype", "").lower()
        subtype = item.get("entrysubtype", "").upper()
        pub_year = -_year_sort_key(item)
        year_str = str(pub_year) if pub_year > 0 else ""

        people_raw = item.get("author") or item.get("editor") or ""
        people = split_authors(people_raw)
        authors_html = _format_ieee_authors(people, pub_year)
        if not item.get("author") and item.get("editor"):
            authors_html = f"{authors_html}, {'eds.' if len(people) > 1 else 'ed.'}"

        title = re.sub(r"[{}]", "", item.get("title", "")).strip()
        journal = re.sub(
            r"[{}]", "", item.get("journaltitle") or item.get("journal") or ""
        ).strip()
        booktitle = re.sub(
            r"[{}]",
            "",
            item.get("booktitle") or item.get("eventtitle") or "",
        ).strip()
        publisher = re.sub(
            r"[{}]",
            "",
            item.get("publisher") or item.get("institution") or item.get("school") or "",
        ).strip()
        location = re.sub(
            r"[{}]", "", item.get("location") or item.get("address") or ""
        ).strip()
        vol = f"vol. {item['volume']}" if item.get("volume") else ""
        num = f"no. {item['number']}" if item.get("number") else ""
        pages = _format_pages(item.get("pages", ""))
        doi = item.get("doi", "").strip()
        hal = item.get("hal_id", "").strip()
        url = item.get("url", "").strip()
        howpublished = re.sub(r"[{}]", "", item.get("howpublished", "")).strip()

        parts: list[str] = [
            f'<span class="bib-prefix"><a id="bib-{key}"></a>[{idx}]</span>'
        ]
        if authors_html:
            parts.append(f'<span class="bib-authors">{authors_html},</span>')

        if entrytype in {"article", "inproceedings", "conference", "incollection", "inbook"}:
            if title:
                parts.append(f'<span class="bib-title">"{title},"</span>')
            if entrytype == "article":
                if journal:
                    parts.append(f'<span class="bib-journal">{html.escape(journal)}</span>')
                details = [x for x in (vol, num, pages, year_str) if x]
                if details:
                    parts.append(f'<span class="bib-meta">{", ".join(details)}.</span>')
            else:
                if booktitle:
                    parts.append(
                        f'in <span class="bib-booktitle">{html.escape(booktitle)}</span>'
                    )
                details = [
                    x
                    for x in (
                        f"{location}: {publisher}" if location and publisher else (location or publisher),
                        pages,
                        year_str,
                    )
                    if x
                ]
                if details:
                    parts.append(f'<span class="bib-meta">{", ".join(details)}.</span>')

        elif entrytype in {"thesis", "mastersthesis", "phdthesis"}:
            thesis_kind = (
                "Ph.D. dissertation"
                if entrytype == "phdthesis" or "phd" in item.get("type", "").lower()
                else "M.S. thesis"
                if entrytype == "mastersthesis"
                else (re.sub(r"[{}]", "", item.get("type", "")).strip() or "Thesis")
            )
            if title:
                parts.append(f'<span class="bib-title">"{title},"</span>')
            details = [
                x
                for x in (
                    html.escape(thesis_kind),
                    html.escape(publisher) if publisher else "",
                    html.escape(location) if location else "",
                    year_str,
                )
                if x
            ]
            if details:
                parts.append(f'<span class="bib-meta">{", ".join(details)}.</span>')

        else:
            if title:
                parts.append(f'<span class="bib-booktitle">{html.escape(title)}.</span>')
            venue_or_pub = journal or booktitle or publisher
            if venue_or_pub:
                parts.append(f'<span class="bib-journal">{html.escape(venue_or_pub)}</span>')
            details = [
                x
                for x in (
                    f"{location}: {publisher}" if location and publisher and venue_or_pub != publisher else "",
                    vol,
                    num,
                    pages,
                    year_str,
                )
                if x
            ]
            if details:
                parts.append(f'<span class="bib-meta">{", ".join(details)}.</span>')

        if subtype in {"INV", "COM"} and not booktitle and not journal:
            comm_label = "Invited communication" if subtype == "INV" else "Oral communication"
            parts.append(f'<span class="bib-meta">{comm_label}.</span>')

        if howpublished:
            parts.append(f'<span class="bib-meta">{html.escape(howpublished)}.</span>')

        links: list[str] = []
        if doi:
            links.append(
                f'<span class="bib-doi">doi: <a href="https://doi.org/{html.escape(doi)}" '
                f'rel="noopener noreferrer">{html.escape(doi)}</a></span>'
            )
        if hal:
            links.append(
                f'<span class="bib-hal">HAL: <a href="https://hal.archives-ouvertes.fr/{html.escape(hal)}" '
                f'rel="noopener noreferrer">{html.escape(hal)}</a></span>'
            )
        if url and not doi and not hal:
            links.append(
                f'<span class="bib-url">[Online]. Available: <a href="{html.escape(url)}" '
                f'rel="noopener noreferrer">{html.escape(url)}</a></span>'
            )
        if links:
            parts.append(" ".join(links))

        lines.append(f'<div class="csl-entry" id="cite-{key}">{" ".join(parts)}</div>\n')

    return "\n".join(lines)
  