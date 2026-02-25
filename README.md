# ld-json-schema-validator

Validate JSON-LD schema.org markup against a servpro_gatsby-style structure (e.g. after a Netlify deploy preview).

## Install

```bash
uv sync
```

## Usage

Validate URLs (e.g. deploy preview) with a configurable list of paths:

```bash
uv run validate --base-url https://deploy-preview-{{PR}}--servpro.netlify.app --config validation-config.yaml
```

Config file (`validation-config.yaml`): optional `base_url`, and `paths` (e.g. `["/", "/about", "/contact"]`).

## Validate JSON only

```bash
python -m src.rules < payload.json
# or
uv run python -m src.rules payload.json
```

## Docs

MkDocs is an optional dependency. Install it with the `docs` extra, then serve:

```bash
uv sync --extra docs
uv run mkdocs serve
```

Or in one step: `uv run --extra docs mkdocs serve`
