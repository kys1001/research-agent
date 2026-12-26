"""Verify included evidence against live DOI and public abstract sources.

Requires Python 3.10+, requests, lxml, and pypdf. Run from any directory.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from io import BytesIO
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import parse_qsl, quote, urlencode, urldefrag, urljoin, urlsplit

from lxml import html
from pypdf import PdfReader
from pypdf.errors import PdfReadError
import requests


DATA = Path(__file__).resolve().parents[1] / "data"
TITLE_META = {"citation_title", "dc.title", "dc.title.alternative", "dc.title.alternative.en"}
DATE_META = {"citation_publication_date", "citation_online_date", "citation_date",
             "dc.date.issued", "prism.publicationdate", "article:published_time"}
ABSTRACT_HEADINGS = {"abstract", "초록", "국문초록", "영문초록", "국문 초록", "영문 초록"}


def normalize(text):
    return " ".join(unicodedata.normalize("NFC", text).replace("\u00ad", "").split())


def title_key(text):
    return "".join(char for char in normalize(text).casefold() if char.isalnum())


def node_text(node):
    return normalize("".join(node.xpath(
        ".//text()[not(ancestor::script or ancestor::style or ancestor::svg)]"
    )))


def trace_url(url):
    parts = urlsplit(url)
    parameters = parse_qsl(parts.query)
    if any(name.lower() in {"key", "token"} for name, _ in parameters):
        query = urlencode([(name, value) for name, value in parameters
                           if name.lower() not in {"key", "token"}])
        return parts._replace(query=query).geturl()
    return url


def get(url):
    for attempt in range(2):
        try:
            response = requests.get(
                url, timeout=(7, 18),
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                                      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"},
            )
        except requests.RequestException as exc:
            if attempt == 1:
                return None, {"url": trace_url(url), "error": type(exc).__name__}
        else:
            if response.status_code not in {429, 502, 503, 504} or attempt == 1:
                return response, {
                    "url": trace_url(url),
                    "status": response.status_code,
                    "final_url": trace_url(response.url),
                    "redirects": [
                        {"url": trace_url(step.url), "status": step.status_code,
                         "location": trace_url(step.headers["Location"]) if "Location" in step.headers else None}
                        for step in response.history
                    ],
                }


def open_doi(url):
    response, trace = get(url)
    trace["resolved"] = bool(trace.get("redirects")) or trace.get("status") == 200
    for _ in range(3):
        if response is None or response.status_code != 200 or "text/html" not in response.headers.get("Content-Type", ""):
            break
        page = html.fromstring(response.content)
        refresh = page.xpath(
            "//meta[translate(@http-equiv,'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz')='refresh']/@content"
        )
        target = re.search(r"(?i);\s*url\s*=\s*(.+)", refresh[0]) if refresh else None
        if not target:
            break
        destination = urljoin(response.url, target[1].strip().strip("'\x22"))
        if urlsplit(destination).scheme != "https":
            break
        response, transition = get(destination)
        trace.setdefault("meta_refreshes", []).append(transition)
    trace["article_request_status"] = response.status_code if response is not None else None
    trace["article_url"] = trace_url(response.url) if response is not None else None
    return response, trace


def page_source(response, kind, doi):
    source = {"url": trace_url(response.url), "kind": kind, "titles": [], "years": {},
              "abstracts": [], "has_doi": False}
    if response.content.startswith(b"%PDF-"):
        reader = PdfReader(BytesIO(response.content))
        front = "\n".join(page.extract_text() or "" for page in reader.pages[:2])
        match = re.search(
            r"(?ims)^\s*abstract\b[ :]*\n?(.*?)(?=^\s*(?:key\s*words?|article history|"
            r"(?:1\.?\s*)?introduction)\b)", front
        )
        if match:
            abstract = re.sub(r"(?<=\w)-[ \t]*\n(?=\w)", "-", match[1])
            source["abstracts"].append(("PDF Abstract", normalize(abstract)))
        source["has_doi"] = doi.casefold() in front.casefold()
        return source
    page = html.fromstring(response.content)
    for tag in page.xpath("//meta[@content]"):
        name = (tag.get("name") or tag.get("property") or "").lower()
        value = normalize(tag.get("content"))
        if name in {"citation_doi", "dc.identifier", "dc.identifier.doi", "prism.doi"}:
            source["has_doi"] |= value.casefold().removeprefix("https://doi.org/") == doi.casefold()
        if name in TITLE_META:
            source["titles"].append(value)
        if name in DATE_META:
            year = re.search(r"\b(?:19|20)\d{2}\b", value)
            if year:
                source["years"].setdefault(name, []).append(int(year[0]))
        if name in {"citation_abstract", "dc.description.abstract", "dcterms.abstract"}:
            source["abstracts"].append((name, value))
    source["titles"].extend(node_text(node) for node in page.xpath("//article//h1 | //main//h1"))
    if not source["has_doi"]:
        doi_pattern = re.escape(doi) + r"(?![\w./])"
        source["has_doi"] = bool(re.search(doi_pattern, node_text(page), re.I))
    for node in page.xpath("//*[@id or @class]"):
        identifiers = ((node.get("id") or "") + " " + (node.get("class") or "")).lower()
        names = set(identifiers.split())
        if names & {"abstract", "abstractsection", "c-article-section__content--abstract",
                    "abstract-content", "abstractcontent", "abstractinfull", "abstract-in-full"}:
            add_abstract(source, node, "HTML Abstract")
    for heading in page.xpath("//h2 | //h3 | //h4 | //h5 | //dt | //th | //strong | //b"):
        if node_text(heading).casefold().strip(": ") not in ABSTRACT_HEADINGS:
            continue
        following = heading.getnext()
        if following is None:
            following = heading.getparent().getnext()
        if following is not None and following.tag in {"p", "div", "dd", "td", "section"}:
            add_abstract(source, following, "HTML Abstract")
    return source


def add_abstract(source, node, label):
    if node.xpath(".//h1 | .//h2[not(normalize-space()='Abstract')]"):
        return
    paragraphs = node.xpath(".//p")
    value = normalize(" ".join(node_text(p) for p in paragraphs)) if paragraphs else node_text(node)
    if len(value) >= 100:
        source["abstracts"].append((label, value))


def crossref_source(response, doi):
    item = response.json()["message"]
    if item["DOI"].casefold() != doi.casefold():
        raise ValueError("Crossref DOI mismatch")
    years = {}
    for field in ("published", "published-online", "published-print", "issued"):
        parts = item.get(field, {}).get("date-parts", [[]])[0]
        if parts:
            years[field] = [parts[0]]
    abstracts = []
    if item.get("abstract"):
        element = html.fromstring(item["abstract"])
        paragraphs = [node for node in element.iter() if node.tag.rsplit(":", 1)[-1] == "p"]
        value = normalize(" ".join(node_text(node) for node in paragraphs)) if paragraphs else node_text(element)
        abstracts.append(("Crossref abstract", value))
    return {"url": response.url, "kind": "Crossref", "titles": item.get("title", []),
            "years": years, "abstracts": abstracts}


def openalex_source(response, doi):
    item = response.json()
    if (item.get("doi") or "").casefold() != "https://doi.org/" + doi.casefold():
        raise ValueError("OpenAlex DOI mismatch")
    positions = sorted(
        (position, token)
        for token, indices in (item.get("abstract_inverted_index") or {}).items()
        for position in indices
    )
    abstracts = []
    if positions and all(position == index for index, (position, _) in enumerate(positions)):
        abstract = normalize(" ".join(token for _, token in positions))
        abstracts.append(("OpenAlex abstract_inverted_index", abstract))
    return {
        "url": response.url, "kind": "OpenAlex", "titles": [item["title"]],
        "years": {"publication_year": [item["publication_year"]]}, "abstracts": abstracts,
    }


def verify(entry):
    doi = entry["doi"]
    doi_url = "https://doi.org/" + quote(doi, safe="/")
    crossref_url = "https://api.crossref.org/works/" + quote(doi, safe="/")
    public_url = urldefrag(entry["public_url"]).url
    openalex_url = "https://api.openalex.org/works/" + doi_url
    urls = dict.fromkeys([doi_url, crossref_url, public_url, openalex_url])
    sources, attempts = [], []
    quotes = [normalize(quote_text) for result in entry.get("results", [])
              for quote_text in result.get("abstract_quotes", [])]
    for url in urls:
        if url == openalex_url and quotes:
            available = [abstract for source in sources for _, abstract in source["abstracts"]]
            if all(quote_text and any(quote_text in abstract for abstract in available)
                   for quote_text in quotes):
                if any(entry["year"] in years and title_key(entry["title"]) in
                       {title_key(title) for title in source["titles"]}
                       for source in sources for years in source["years"].values()):
                    continue
        response, trace = open_doi(url) if url == doi_url else get(url)
        attempts.append(trace)
        if response is None or response.status_code != 200:
            continue
        try:
            if url == crossref_url:
                sources.append(crossref_source(response, doi))
            elif url == openalex_url:
                sources.append(openalex_source(response, doi))
            else:
                kind = "DOI 도착 페이지" if url == doi_url else "공개 출처"
                source = page_source(response, kind, doi)
                if source["has_doi"] or any(title_key(entry["title"]) == title_key(title)
                                            for title in source["titles"]):
                    sources.append(source)
        except (ValueError, KeyError, IndexError, html.etree.Error, OSError, PdfReadError) as exc:
            trace["parse_error"] = type(exc).__name__
    doi_trace = attempts[0]
    doi_trace["landing_opened"] = any(source["kind"] == "DOI 도착 페이지" for source in sources)
    access_reason = None
    if not doi_trace["landing_opened"]:
        final_request = (doi_trace.get("meta_refreshes") or [doi_trace])[-1]
        failed = doi_trace["article_request_status"] or final_request.get("error")
        if failed == 200:
            access_reason = "DOI 도착 페이지가 해당 논문으로 확인되지 않음"
        elif doi_trace["resolved"]:
            access_reason = f"DOI가 리디렉션됐으나 논문 페이지를 열지 못함 ({failed})"
        else:
            access_reason = f"DOI 링크 열기 확인 실패 ({failed})"

    reasons, unverified, abstract_checks = [], [], []
    publications = [
        {"url": source["url"], "kind": source["kind"],
         "titles": list(dict.fromkeys(source["titles"])), "years": source["years"]}
        for source in sources if source["titles"] or source["years"]
    ]
    matching_title = [
        {"url": record["url"], "title": candidate}
        for record in publications for candidate in record["titles"]
        if title_key(entry["title"]) == title_key(candidate)
    ]
    titled_publications = [record for record in publications if any(
        title_key(entry["title"]) == title_key(candidate) for candidate in record["titles"]
    )]
    matching_year = [
        {"url": record["url"], "field": field}
        for record in titled_publications
        for field, years in record["years"].items() if entry["year"] in years
    ]
    if not matching_title:
        if any(record["titles"] for record in publications):
            reasons.append("기록된 제목이 해당 DOI의 공개 서지 제목과 다름")
        else:
            unverified.append("대조할 공개 서지 제목을 찾지 못함")
    if not matching_year:
        if any(record["years"] for record in titled_publications):
            reasons.append("기록된 연도가 해당 논문의 출판연도 및 온라인 선출판 연도와 다름")
        else:
            unverified.append("제목이 일치하는 서지의 출판연도를 찾지 못함")

    abstracts = [
        (source["url"], label, abstract)
        for source in sources for label, abstract in source["abstracts"]
    ]
    for result_index, result in enumerate(entry.get("results", [])):
        quotes = result.get("abstract_quotes", [])
        if not quotes:
            unverified.append(f"결과 {result_index + 1}에 대조할 근거 문구가 없음")
        for quote_index, evidence in enumerate(quotes):
            matches = [
                {"url": url, "section": label}
                for url, label, abstract in abstracts
                if normalize(evidence) and normalize(evidence) in abstract
            ]
            matches = list({(match["url"], match["section"]): match for match in matches}.values())
            abstract_checks.append({
                "pointer": f"/results/{result_index}/abstract_quotes/{quote_index}",
                "measure": result["measure"],
                "status": "일치" if matches else ("불일치" if abstracts else "찾지 못함"),
                "matches": matches,
            })
    if not abstract_checks:
        unverified.append("초록에 대조할 근거 문구가 없음")
    elif not abstracts:
        unverified.append("대조할 공개 초록을 찾지 못함")
    elif missing := sum(check["status"] != "일치" for check in abstract_checks):
        reasons.append(f"근거 문구 {missing}개가 확인한 초록의 연속 문자열과 일치하지 않음")
    return {
        "doi": doi, "title": entry["title"], "year": entry["year"],
        "status": "제외" if reasons else (None if unverified else "통과"),
        "reasons": reasons, "unverified": unverified,
        "access": "자동 확인" if doi_trace["landing_opened"] else "사람이 확인",
        "access_reason": access_reason,
        "abstract_urls": list(dict.fromkeys(url for url, _, _ in abstracts)),
        "doi_check": doi_trace,
        "title_check": {"matched": bool(matching_title), "matches": matching_title},
        "year_check": {"matched": bool(matching_year), "matches": matching_year},
        "bibliography": publications,
        "abstract_sources": [{"url": url, "section": label} for url, label in
                             dict.fromkeys((url, label) for url, label, _ in abstracts)],
        "abstract_checks": abstract_checks,
        "source_attempts": attempts[1:],
    }


def main():
    with (DATA / "evidence.json").open(encoding="utf-8-sig") as stream:
        entries = [entry for entry in json.load(stream) if entry["decision"] == "포함"]
    if not entries:
        raise SystemExit("data/evidence.json에 포함 판정 논문이 없습니다.")
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(verify, entries))
    unresolved = [row for row in results if row["status"] is None or not row["abstract_urls"]]
    if unresolved:
        details = "\n".join(f'{row["doi"]} {" / ".join(row["unverified"])}' for row in unresolved)
        raise SystemExit(f"판정 또는 초록 출처 확인이 끝나지 않아 기존 결과를 유지합니다.\n{details}")
    counts = {status: sum(row["status"] == status for row in results) for status in ("통과", "제외")}
    output = {
        "checked_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "criteria": {
            "doi": "doi.org GET의 HTTP·HTML 리디렉션을 따라가 최종 페이지에서 해당 논문의 DOI나 제목을 확인",
            "title": "대소문자, 공백 및 구두점을 제외한 문자의 일치",
            "year": "동일 제목의 출판연도 또는 온라인 선출판 연도와 일치",
            "abstract": "공백과 줄바꿈, 유니코드 정규 형식, 소프트 하이픈만 정리하여 연속 문자열 대조",
            "decision": "제목, 연도, 모든 근거 문구가 일치하면 통과. 불일치가 확인되면 제외하고 이유를 기록",
            "access": "자동으로 해당 논문 페이지를 확인하면 자동 확인. 자동 접속 실패 또는 다른 페이지 도착 시 사람이 확인과 초록 확인 URL을 기록",
        },
        "summary": {"대상": len(results), **counts},
        "papers": results,
    }
    temporary = DATA / "verification.json.tmp"
    temporary.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(DATA / "verification.json")
    for result in results:
        print(result["status"], result["access"], result["doi"], " / ".join(result["reasons"]))
    print(json.dumps(output["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()
