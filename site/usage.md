# Usage

## Install

```bash
uv sync
```

For building docs: `uv sync --extra docs`.

## Validate URLs (CLI)

```bash
uv run validate --base-url <BASE_URL> [--config <CONFIG_FILE>]
```

- **--base-url**: Base URL (e.g. deploy preview). Required unless set in config.
- **--config**: YAML config path (default: `validation-config.yaml`).

The CLI fetches each `base_url + path`, extracts and merges JSON-LD, then runs validation. See [main()](cli.md#src.cli.main) and [validate_url](cli.md#src.cli.validate_url) in the CLI docs.

## Validate a JSON file

```bash
uv run python -m src.rules payload.json
# or
cat payload.json | uv run python -m src.rules
```

Uses [validate_ld_json_schema](rules.md#src.rules.ValidationRules.validate_ld_json_schema) under the hood. Exits 0 if valid, 1 on errors.

## Config file

See [Configuration](configuration.md). Config is loaded by [load_config](cli.md#src.cli.load_config).
