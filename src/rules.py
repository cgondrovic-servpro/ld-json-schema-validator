"""Validation rules for JSON-LD schema.org markup.

This module implements checks that align with how servpro_gatsby builds
schema.org JSON-LD: root @context and @graph, required WebSite and Organization
nodes, and per-type rules for BreadcrumbList, FAQPage, Article, LocalBusiness, etc.
"""
from typing import List, Dict, Any, Optional

import json
import re
import sys


class ValidationRules:
    """Collection of validation rules for JSON-LD and JSON Schema.

    Public methods include generic schema checks (required_fields, string_format),
    JSON-LD structure checks (root_structure, site_graph, per_type_rules),
    and the main entry point validate_ld_json_schema.
    """

    @staticmethod
    def required_fields(data: Dict[str, Any], schema: Dict[str, Any]) -> List[Dict[str, str]]:
        """Validate that all required fields from the schema are present in data.

        Args:
            data: The JSON object to validate.
            schema: A JSON Schema fragment with a "required" key (list of field names).

        Returns:
            List of error dicts with "field", "error", "severity" (critical).
        """
        errors = []
        required = schema.get("required", [])

        for field in required:
            if field not in data:
                errors.append({
                    "field": field,
                    "error": f"Missing required field: {field}",
                    "severity": "critical"
                })

        return errors

    @staticmethod
    def string_format(data: Dict[str, Any], schema: Dict[str, Any]) -> List[Dict[str, str]]:
        """Validate string format constraints (email, url, date-time) from schema.

        Uses schema "properties" and each property's "format" to run regex checks
        on the corresponding value in data.

        Args:
            data: The JSON object to validate.
            schema: A JSON Schema fragment with "properties" (format key per property).

        Returns:
            List of error dicts with "field", "error", "severity" (warning).
        """
        errors = []
        validators = {
            "email": r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$",
            "url": r"^https?://(?:www\.)?[a-zA-Z0-9-]+\.[a-zA-Z]{2,}",
            "date-time": r"^\d{4}-[01]\d-[0123]\dT\d{2}:\d{2}:\d{2}(?:\.[0-9]{3})?(?:Z|[+-][0-9]{2}:[0-9]{2})$",
        }
        properties = schema.get("properties", {})
        for field, prop in properties.items():
            format_ = prop.get("format") if isinstance(prop, dict) else None
            if not format_ or format_ not in validators:
                continue
            value = data.get(field)
            if value is None:
                continue
            if not isinstance(value, str):
                errors.append({
                    "field": field,
                    "error": f"Expected string for {field}",
                    "severity": "warning",
                })
                continue
            pattern = re.compile(validators[format_])
            if not pattern.match(value):
                errors.append({
                    "field": field,
                    "error": f"Invalid {format_} format for {field}",
                    "severity": "warning",
                })
        return errors

    # --- JSON-LD structure rules (match servpro_gatsby merge-graph.ts) ---

    SCHEMA_ORG_CONTEXT = "https://schema.org"
    """Expected value for @context (schema.org)."""

    @staticmethod
    def root_structure(data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Validate root JSON-LD structure: @context and @graph (array).

        Expects data to have "@context" equal to schema.org and "@graph" as a list.
        Matches servpro_gatsby merge-graph.ts.

        Args:
            data: The root JSON-LD payload (must be a dict).

        Returns:
            List of error dicts with "field", "error", "severity" (critical).
        """
        errors: List[Dict[str, Any]] = []
        if "@context" not in data:
            errors.append({"field": "@context", "error": "Missing required field: @context", "severity": "critical"})
        elif data["@context"] != ValidationRules.SCHEMA_ORG_CONTEXT:
            errors.append({
                "field": "@context",
                "error": f"@context must be {ValidationRules.SCHEMA_ORG_CONTEXT!r}",
                "severity": "critical",
            })
        if "@graph" not in data:
            errors.append({"field": "@graph", "error": "Missing required field: @graph", "severity": "critical"})
        elif not isinstance(data["@graph"], list):
            errors.append({"field": "@graph", "error": "@graph must be an array", "severity": "critical"})
        return errors

    @staticmethod
    def site_graph(data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Require at least one WebSite and one Organization node in @graph.

        When data["@graph"] exists, checks for one node with @type WebSite
        (required: @id, url, name, publisher) and one with @type Organization
        (required: @id, name, url, logo, contactPoint). Matches website-organization.ts.

        Args:
            data: The root JSON-LD payload; must have "@graph" as a list.

        Returns:
            List of error dicts with "path", "error", "severity" (critical).
        """
        errors: List[Dict[str, Any]] = []
        graph = data.get("@graph")
        if not isinstance(graph, list):
            return errors  # root_structure will have already reported
        website_required = {"@id", "url", "name", "publisher"}
        org_required = {"@id", "name", "url", "logo", "contactPoint"}
        has_website = False
        has_org = False
        for i, node in enumerate(graph):
            if not isinstance(node, dict):
                continue
            type_ = node.get("@type")
            if type_ == "WebSite":
                missing = [f for f in website_required if f not in node or node[f] is None]
                if not missing:
                    has_website = True
                else:
                    errors.append({
                        "path": f"@graph[{i}]",
                        "error": f"WebSite node missing required fields: {missing}",
                        "severity": "critical",
                    })
            elif type_ == "Organization":
                missing = [f for f in org_required if f not in node or node[f] is None]
                if not missing:
                    has_org = True
                else:
                    errors.append({
                        "path": f"@graph[{i}]",
                        "error": f"Organization node missing required fields: {missing}",
                        "severity": "critical",
                    })
        if not has_website:
            errors.append({
                "path": "@graph",
                "error": "Graph must contain at least one WebSite node with @id, url, name, publisher",
                "severity": "critical",
            })
        if not has_org:
            errors.append({
                "path": "@graph",
                "error": "Graph must contain at least one Organization node with @id, name, url, logo, contactPoint",
                "severity": "critical",
            })
        return errors

    # --- Per-type rules (match servpro_gatsby schema-org builders) ---

    @staticmethod
    def _node_errors(node: Dict[str, Any], path: str, required: List[str]) -> List[Dict[str, Any]]:
        """Build error list for missing required keys on a graph node.

        Args:
            node: A single @graph node (dict).
            path: Path string for error reporting (e.g. "@graph[0]").
            required: List of required key names.

        Returns:
            List of error dicts with "path", "field", "error", "severity".
        """
        errors: List[Dict[str, Any]] = []
        for f in required:
            if f not in node or node[f] is None:
                errors.append({
                    "path": path,
                    "field": f,
                    "error": f"Missing required field: {f}",
                    "severity": "critical",
                })
        return errors

    @staticmethod
    def _validate_breadcrumb_list(node: Dict[str, Any], path: str) -> List[Dict[str, Any]]:
        """Validate a BreadcrumbList node: @id, itemListElement (array of ListItem)."""
        errors = ValidationRules._node_errors(node, path, ["@id", "itemListElement"])
        if errors:
            return errors
        items = node.get("itemListElement")
        if not isinstance(items, list):
            return errors + [{"path": path, "error": "itemListElement must be an array", "severity": "critical"}]
        for i, item in enumerate(items):
            if not isinstance(item, dict):
                continue
            for key in ("@type", "position", "name", "item"):
                if key not in item or item[key] is None:
                    errors.append({
                        "path": f"{path}.itemListElement[{i}]",
                        "error": f"ListItem missing required field: {key}",
                        "severity": "critical",
                    })
            if item.get("@type") != "ListItem":
                errors.append({
                    "path": f"{path}.itemListElement[{i}]",
                    "error": "ListItem must have @type: ListItem",
                    "severity": "critical",
                })
        return errors

    @staticmethod
    def _validate_faq_page(node: Dict[str, Any], path: str) -> List[Dict[str, Any]]:
        """Validate an FAQPage node: mainEntity (array of Question with acceptedAnswer)."""
        errors = ValidationRules._node_errors(node, path, ["mainEntity"])
        if errors:
            return errors
        main = node.get("mainEntity")
        if not isinstance(main, list):
            return errors + [{"path": path, "error": "mainEntity must be an array", "severity": "critical"}]
        for i, q in enumerate(main):
            if not isinstance(q, dict):
                continue
            if q.get("name") is None:
                errors.append({"path": f"{path}.mainEntity[{i}]", "error": "Question must have name", "severity": "critical"})
            ans = q.get("acceptedAnswer")
            if not isinstance(ans, dict) or ans.get("@type") != "Answer" or ans.get("text") is None:
                errors.append({
                    "path": f"{path}.mainEntity[{i}]",
                    "error": "Question must have acceptedAnswer with @type Answer and text",
                    "severity": "critical",
                })
        return errors

    @staticmethod
    def _validate_article_or_news(node: Dict[str, Any], path: str) -> List[Dict[str, Any]]:
        """Validate Article or NewsArticle node: @id, headline, author, publisher, mainEntityOfPage."""
        return ValidationRules._node_errors(
            node, path, ["@id", "headline", "author", "publisher", "mainEntityOfPage"]
        )

    @staticmethod
    def _validate_local_business(node: Dict[str, Any], path: str) -> List[Dict[str, Any]]:
        """Validate LocalBusiness / HomeAndConstructionBusiness: @type, name, url."""
        return ValidationRules._node_errors(node, path, ["@type", "name", "url"])

    @staticmethod
    def _validate_item_list(node: Dict[str, Any], path: str) -> List[Dict[str, Any]]:
        """Validate ItemList node: @id, itemListElement, numberOfItems."""
        return ValidationRules._node_errors(node, path, ["@id", "itemListElement", "numberOfItems"])

    @staticmethod
    def _validate_defined_term(node: Dict[str, Any], path: str) -> List[Dict[str, Any]]:
        """Validate DefinedTerm node: @id, name, description, inDefinedTermSet."""
        return ValidationRules._node_errors(node, path, ["@id", "name", "description", "inDefinedTermSet"])

    @staticmethod
    def _validate_person(node: Dict[str, Any], path: str) -> List[Dict[str, Any]]:
        """Validate Person node: @id, name, worksFor."""
        return ValidationRules._node_errors(node, path, ["@id", "name", "worksFor"])

    @staticmethod
    def _validate_service(node: Dict[str, Any], path: str) -> List[Dict[str, Any]]:
        """Validate Service node: @type, serviceType, name, url, image, provider, areaServed, availableChannel."""
        return ValidationRules._node_errors(
            node, path, ["@type", "serviceType", "name", "url", "image", "provider", "areaServed", "availableChannel"]
        )

    @staticmethod
    def per_type_rules(data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """For each node in @graph, validate required fields by @type.

        Applies type-specific validators for BreadcrumbList, FAQPage, Article,
        NewsArticle, LocalBusiness, HomeAndConstructionBusiness, ItemList,
        DefinedTerm, Person, Service. Matches servpro_gatsby schema-org builders.

        Args:
            data: The root JSON-LD payload; must have "@graph" as a list.

        Returns:
            List of error dicts with "path", "field"/"error", "severity".
        """
        errors: List[Dict[str, Any]] = []
        graph = data.get("@graph")
        if not isinstance(graph, list):
            return errors
        type_validators: Dict[str, Any] = {
            "BreadcrumbList": ValidationRules._validate_breadcrumb_list,
            "FAQPage": ValidationRules._validate_faq_page,
            "Article": ValidationRules._validate_article_or_news,
            "NewsArticle": ValidationRules._validate_article_or_news,
            "LocalBusiness": ValidationRules._validate_local_business,
            "HomeAndConstructionBusiness": ValidationRules._validate_local_business,
            "ItemList": ValidationRules._validate_item_list,
            "DefinedTerm": ValidationRules._validate_defined_term,
            "Person": ValidationRules._validate_person,
            "Service": ValidationRules._validate_service,
        }
        for i, node in enumerate(graph):
            if not isinstance(node, dict):
                continue
            type_ = node.get("@type")
            if not type_:
                continue
            validator = type_validators.get(type_)
            if validator:
                path = f"@graph[{i}]"
                errors.extend(validator(node, path))
        return errors

    # --- Entry point: run all servpro_gatsby-aligned checks ---

    @staticmethod
    def validate_ld_json_schema(data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Run all validation rules that match servpro_gatsby schema building.

        Runs root_structure, site_graph, and per_type_rules. Use this as the
        single entry point for validating a merged JSON-LD payload.

        Args:
            data: The root JSON-LD payload (dict with @context and @graph).

        Returns:
            List of error dicts; each may have "path", "field", "error", "severity".
            Empty list if valid.
        """
        errors: List[Dict[str, Any]] = []
        errors.extend(ValidationRules.root_structure(data))
        errors.extend(ValidationRules.site_graph(data))
        errors.extend(ValidationRules.per_type_rules(data))
        return errors


def _main() -> None:
    """CLI entry point: validate JSON-LD from stdin or file.

    Reads JSON from stdin or from the first positional argument (file path).
    Runs validate_ld_json_schema and prints errors to stderr. Exits 1 if
    any validation errors, 0 otherwise.
    """
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = json.load(sys.stdin)
    errors = ValidationRules.validate_ld_json_schema(data)
    if errors:
        for e in errors:
            path = e.get("path") or e.get("field") or "?"
            print(f"{path}: {e.get('error', '')} [{e.get('severity', 'critical')}]", file=sys.stderr)
        sys.exit(1)
    print("OK", file=sys.stderr)
    sys.exit(0)


if __name__ == "__main__":
    _main()