# ld-json-schema-validator

Validate JSON-LD schema.org markup (e.g. from a Gatsby site) against a structure that matches how **servpro_gatsby** builds its schema. The validator checks root structure (`@context`, `@graph`), required WebSite and Organization nodes, and per-type rules for BreadcrumbList, FAQPage, Article, LocalBusiness, and other schema.org types.

Use it after a Netlify deploy preview: pass the deploy URL and a list of paths; the CLI fetches each page, extracts `<script type="application/ld+json">` blocks, merges them, and runs the validation rules.

## Quick start

```bash
uv sync
uv run validate --base-url https://deploy-preview-{{PR}}--servpro.netlify.app --config validation-config.yaml
```

## Documentation

- **[Rules](rules.md)** — Validation rules (root structure, site graph, per-type checks) aligned with servpro_gatsby schema-org builders; API generated from the codebase.
- **[CLI](cli.md)** — Command-line entry point: config loading, URL fetching, JSON-LD extraction and merge, and validation; API generated from the codebase.
- **[Validation Exceptions](validation.md)** — `ValidationError` for programmatic use; API generated from the codebase.
- **[Usage](usage.md)** — How to run the CLI and validate JSON (install, `validate` command, JSON file validation).
- **[Configuration](configuration.md)** — Config file format (`paths`, `base_url`) and examples.
- **[CI example](ci-example.md)** — Example GitHub Actions workflow for running validation after a Netlify deploy preview.
