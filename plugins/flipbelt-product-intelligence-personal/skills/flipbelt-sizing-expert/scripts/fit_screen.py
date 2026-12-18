"""Locate published evidence only. The caller verifies the live connector origin."""
import json
import sys


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"product", "guide", "section_id"}:
        raise ValueError("Supply two current Knowledge page envelopes and a section id")
    identity = ("schema_version", "release_id", "source_commit")
    product, guide = data["product"], data["guide"]
    for envelope, kind in ((product, "product"), (guide, "size_guide")):
        if not isinstance(envelope, dict) or not all(
            isinstance(envelope.get(key), str) and envelope[key].strip() for key in identity
        ):
            raise ValueError("Missing release identity")
        page = envelope.get("data")
        if not isinstance(page, dict) or page.get("pageType") != kind or not page.get("pageId"):
            raise ValueError("Wrong page type or missing identifier")
        if page.get("knowledgeStatus") != "published" or page.get("publishStatus") != "ready":
            raise ValueError("Unpublished page")
    if any(product[k] != guide[k] for k in identity):
        raise ValueError("Mixed releases")
    left, right = product["data"], guide["data"]
    if not left.get("season") or left["season"] != right.get("season"):
        raise ValueError("Missing or mixed season")
    if not left.get("title") or left["title"] != (right.get("metadata") or {}).get("product_name"):
        raise ValueError("Confirm matching product before this check")
    sections = right.get("sections")
    if not isinstance(sections, list) or not isinstance(data["section_id"], str) or not data["section_id"].strip():
        raise ValueError("Missing section")
    matches = [s for s in sections if isinstance(s, dict) and s.get("sectionId") == data["section_id"]]
    if len(matches) != 1 or matches[0].get("knowledgeStatus") != "published":
        raise ValueError("Missing, ambiguous or unconfirmed section")
    section = matches[0]
    if section.get("pageId") != right["pageId"] or not str(section.get("markdown") or "").strip():
        raise ValueError("Empty section or wrong parent")
    return {"scope": "evidence_only", "release_id": guide["release_id"],
            "page_id": right["pageId"], "section_id": section["sectionId"],
            "content_version": right.get("contentVersion")}


if __name__ == "__main__":
    try:
        print(json.dumps(calculate(json.load(sys.stdin))))
    except (ValueError, TypeError, AttributeError) as exc:
        sys.exit("Invalid evidence: " + str(exc))
