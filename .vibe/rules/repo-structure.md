# Repo structure

Load this when adding a source, Dagster def, or dbt model so new files match the existing layout.

```text
ingestion/
  sources/
    <app>/                      # one subdir per application (currently horror_movies)
      api/                      # REST — one folder per source
        tmdb/  omdb/  violence_gore_summary/
  defs/                         # Dagster components
    <app>/                      # one subdir per application
      dbt/                      # DbtProjectComponent -> transformation/
      tmdb/  omdb/  violence_gore_summary/  # dlt load components (defs.yaml, loads.py)
      jobs.py                   # manual-trigger asset jobs
  definitions.py  components.py  env.py
  dockerfiles/  tests/

transformation/models/
  <app>/                        # one subdir per application; app dir = warehouse database
    0_sources/                  # source YAML + freshness; no SQL
    1_staging/                  # stg_{source}__{entity} — clean one source
    2_intermediate/             # int_{logical_name} — business logic, multi-source joins
    3_domain/                   # dmn_{entity} — clean business entities
    4_presentation/             # prs_{logical_name} — analysis-ready reuse layer
    5_activation/               # act_{logical_name} — reverse ETL from prs_
    6_access/                   # mart copies
    utils/

partner_api/                  # OpenAPI spec (not pipeline code)
infrastructure/motherduck/    # warehouse SQL — propose only
documentation/                # ADRs under documentation/adr/
.github/workflows/
```

## Conventions

- New REST source: `ingestion/sources/<app>/api/<name>/` plus `ingestion/defs/<app>/<name>/` (`defs.yaml`, `loads.py`) if Dagster should run it, where `<app>` is the application subdirectory (currently `horror_movies`). Mirror the existing sources under `horror_movies/`.
- New SQL schema: add a module under `ingestion/sources/sql_schema/` and wire it in `glossary.py` / runners. Do not invent a second SQL layout.
- Reverse ETL stays in `sources/database/motherduck/` (read) and `defs/partner_api/` (write).
- Do not create a top-level `pipelines/` directory.

## Integration and analyst paths
- analysis/: **fully Git-ignored personal analyst workspace**, with marimo notebooks, exploration plans, limited extracts and context candidates; not inside dbt. This workspace is not repository source or CI input.
- transformation/guides/: canonical guide.md + guide.metadata.json when present, per supplied README; validate.sh/sync.sh and any CI workflow must be inspected rather than assumed.
- Skills and rule files live in this repository under `.vibe/` (skills/, rules/), discovered by Vibe at project level; they apply only inside this repository.
- tools/dbt/: opt-in dev-only runner and tests; not a security sandbox.
- .analysis/: ignored dbt evidence; distinct from the also-ignored personal analyst workspace in analysis/.
