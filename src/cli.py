"""CLI for validating JSON-LD at live URLs.

This module provides the entry point for the ``validate`` command (see pyproject.scripts).
It loads a YAML config (paths, optional base_url), fetches each base_url + path,
extracts and merges JSON-LD from HTML, and runs ValidationRules.validate_ld_json_schema.

Usage: ``validate --base-url <url> [--config <path>]``
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import urljoin

import httpx
import yaml

from .rules import ValidationRules


def load_config(path: str | Path) -> Dict[str, Any]:
    """Load validation config from a YAML file.

    Expects a top-level "paths" list (URL paths to validate) and optional "base_url".
    Other keys are ignored.

    Args:
        path: Path to the YAML config file.

    Returns:
        Config dict (e.g. {"paths": ["/", "/about"], "base_url": "..."}).

    Raises:
        SystemExit: If the file content is not a YAML object.
    """
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    if not isinstance(data, dict):
        raise SystemExit("Config must be a YAML object.")
    return data


def extract_ld_json_scripts(html: str) -> List[Dict[str, Any]]:
    """Extract all application/ld+json script contents from HTML as parsed JSON.

    Args:
        html: Full HTML document string.

    Returns:
        List of parsed JSON objects (one per script block). Invalid JSON is skipped.
    """
    pattern = re.compile(
        r'<script[^>]*type\s*=\s*["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        re.DOTALL | re.IGNORECASE,
    )
    results = []
    for match in pattern.finditer(html):
        raw = match.group(1).strip()
        if not raw:
            continue
        try:
            results.append(json.loads(raw))
        except json.JSONDecodeError:
            continue
    return results


def merge_ld_json_payloads(payloads: List[Dict[str, Any]]) -> Dict[str, Any] | None:
    """Merge multiple JSON-LD payloads into one for validation.

    If any payload has @graph, all graphs are concatenated and the first @context
    is used. Single-node payloads (with @context or @type) are appended as graph nodes.
    A single payload is returned as-is.

    Args:
        payloads: List of JSON-LD objects (from extract_ld_json_scripts).

    Returns:
        Single merged payload with @context and @graph, or None if payloads is empty.
    """
    if not payloads:
        return None
    if len(payloads) == 1:
        return payloads[0]
    graphs: List[Any] = []
    context = None
    for p in payloads:
        if not isinstance(p, dict):
            continue
        if "@graph" in p and isinstance(p["@graph"], list):
            graphs.extend(p["@graph"])
            if context is None and "@context" in p:
                context = p["@context"]
        elif "@context" in p or "@type" in p:
            # Single node
            graphs.append(p)
            if context is None and "@context" in p:
                context = p["@context"]
    if not graphs:
        return payloads[0]
    return {"@context": context or "https://schema.org", "@graph": graphs}


def fetch_and_parse_ld_json(url: str) -> Dict[str, Any] | None:
    """Fetch a URL, extract all ld+json scripts, merge and return one payload.

    Args:
        url: Full URL to fetch (e.g. deploy preview page).

    Returns:
        Merged JSON-LD payload, or None on HTTP error or if no valid JSON-LD found.
    """
    try:
        resp = httpx.get(url, follow_redirects=True, timeout=30.0)
        resp.raise_for_status()
    except httpx.HTTPError as e:
        return None
    payloads = extract_ld_json_scripts(resp.text)
    return merge_ld_json_payloads(payloads)


def validate_url(base_url: str, path: str) -> List[Dict[str, Any]]:
    """Validate JSON-LD at the given base URL + path.

    Fetches the page, merges all ld+json blocks, runs validate_ld_json_schema,
    and adds "url" to each error dict.

    Args:
        base_url: Base URL (e.g. https://deploy-preview-{{PR}}--servpro.netlify.app).
        path: Path segment (e.g. "/" or "/about").

    Returns:
        List of error dicts; each includes "url", and optionally "path", "field", "error", "severity".
        One synthetic error if fetch or parse fails.
    """
    url = urljoin(base_url.rstrip("/") + "/", path.lstrip("/") or ".")
    payload = fetch_and_parse_ld_json(url)
    if payload is None:
        return [{"url": url, "error": "No valid JSON-LD found or fetch failed", "severity": "critical"}]
    errors = ValidationRules.validate_ld_json_schema(payload)
    for e in errors:
        e["url"] = url
    return errors


def main() -> None:
    """Parse CLI args, load config, validate each path, and exit with appropriate code.

    Requires --base-url (or base_url in config). Uses --config for paths and optional base_url.
    Exits 2 if base_url is missing; 1 if any validation errors; 0 on success.
    """
    parser = argparse.ArgumentParser(description="Validate JSON-LD at deploy URL paths")
    parser.add_argument("--base-url", type=str, help="Base URL (e.g. deploy preview)")
    parser.add_argument("--config", type=str, default="validation-config.yaml", help="Path to YAML config")
    args = parser.parse_args()

    config_path = Path(args.config)
    if config_path.exists():
        config = load_config(config_path)
    else:
        config = {}

    base_url = args.base_url or config.get("base_url")
    if not base_url:
        print("Error: --base-url required or set base_url in config", file=sys.stderr)
        sys.exit(2)

    paths: List[str] = config.get("paths") or ["/"]
    if not isinstance(paths, list):
        paths = ["/"]

    all_errors: List[Dict[str, Any]] = []
    for path in paths:
        all_errors.extend(validate_url(base_url, path))

    if all_errors:
        for e in all_errors:
            url = e.get("url", "?")
            err = e.get("error", "")
            path_key = e.get("path") or e.get("field") or ""
            severity = e.get("severity", "critical")
            if path_key:
                print(f"{url} {path_key}: {err} [{severity}]", file=sys.stderr)
            else:
                print(f"{url}: {err} [{severity}]", file=sys.stderr)
        sys.exit(1)
    print("OK", file=sys.stderr)
    sys.exit(0)
