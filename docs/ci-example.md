# CI example (consumer repo)

This page describes how a **consuming repo** (e.g. a Gatsby site deployed on Netlify) can run this validator in CI after a deploy preview is ready. No workflow or config is added to **servpro_gatsby** by this project; the example below is for any repo that wants to adopt it.

## Flow

1. On `pull_request`, your existing Netlify build runs and creates a deploy preview.
2. A GitHub Actions job waits for that Netlify deploy to succeed and obtains the deploy URL.
3. The job runs this validator with that URL and a list of paths (from a config in the consuming repo).
4. If validation fails, the check fails.

## Example workflow

Add a file in your repo at `.github/workflows/ld-json-validation.yml` (or similar):

```yaml
name: LD-JSON validation

on:
  pull_request:

jobs:
  validate-ld-json:
    runs-on: ubuntu-latest
    steps:
      - name: Install uv
        uses: astral-sh/setup-uv@v4
        with:
          version: "latest"

      - name: Checkout validator (or install from git)
        uses: actions/checkout@v4
        with:
          repository: YOUR_ORG/ld-json-schema-validtor  # or use a submodule / install from git
          path: ld-json-schema-validtor

      - name: Wait for Netlify deploy
        id: netlify
        uses: probablyup/wait-for-netlify-action@v3
        with:
          site_id: ${{ secrets.NETLIFY_SITE_ID }}
          context: deploy-preview
        env:
          NETLIFY_TOKEN: ${{ secrets.NETLIFY_TOKEN }}

      - name: Run LD-JSON validation
        run: |
          cd ld-json-schema-validtor
          uv sync
          uv run validate --base-url "${{ steps.netlify.outputs.url }}" --config ../.github/ld-json-validation-config.yaml
```

## Config in the consuming repo

Create `.github/ld-json-validation-config.yaml` (or `validation-config.yaml` in repo root) in the **consuming** repo with your paths:

```yaml
paths:
  - /
  - /about
  - /contact
```

In the workflow above, the config path is `../.github/ld-json-validation-config.yaml` relative to the validator checkout so that the path list lives in the site repo.

## Secrets

- **NETLIFY_TOKEN**: Netlify API token (e.g. from Netlify dashboard).
- **NETLIFY_SITE_ID**: Your Netlify site ID (from Site settings > General).

## Alternative: install validator from Git

If the validator is in a separate repo, you can install it from Git instead of checking it out:

```yaml
- name: Install validator and run
  run: |
    uv pip install 'ld-json-schema-validator @ git+https://github.com/YOUR_ORG/ld-json-schema-validtor.git'
    uv run validate --base-url "${{ steps.netlify.outputs.url }}" --config .github/ld-json-validation-config.yaml
```

(Adjust for your repo URL and ensure the package is installable from Git.)
