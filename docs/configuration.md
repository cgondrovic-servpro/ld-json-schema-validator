# Configuration

Validation runs over a list of **paths** relative to a **base URL**. Base URL can be in the config or passed as `--base-url` (CLI overrides config).

## Config file format

YAML file (default: `validation-config.yaml`). Loaded by [load_config](cli.md#src.cli.load_config).

```yaml
# Optional. If omitted, pass --base-url on the command line.
base_url: https://deploy-preview-{{PR}}--servpro.netlify.app

# List of paths to validate. Each is fetched as base_url + path.
paths:
  - /
  - /about
  - /contact
```

- **base_url** (optional): Base URL of the site (e.g. deploy preview URL from Netlify).
- **paths**: List of URL path segments. Use `"/"` for the homepage.

## Example

```yaml
paths:
  - /
  - /about
  - /contact
```

With `--base-url https://deploy-preview-{{PR}}--servpro.netlify.app`, the validator fetches and validates those three URLs.
