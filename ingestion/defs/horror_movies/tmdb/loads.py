"""dlt loads for the TMDB catalogue source."""

import os

import dlt

from ingestion.sources.horror_movies.api.tmdb.main import tmdb_catalogue_source

# Per-app destinations: the horror_movies app ingests into its own MotherDuck
# database in cloud runs and the default local DuckDB file otherwise. The
# boolean key selects on the shared PIPELINE_DESTINATION switch. Unset or
# empty credentials fall back to dlt's config resolution (the legacy global
# DESTINATION__MOTHERDUCK__CREDENTIALS keeps working during migration).
_DESTINATIONS = {
    True: dlt.destinations.motherduck(
        credentials=os.getenv("HORROR_MOVIES__MOTHERDUCK__CREDENTIALS") or None
    ),
    False: "duckdb",
}

tmdb_catalogue_load_source = tmdb_catalogue_source()
tmdb_catalogue_pipeline = dlt.pipeline(
    pipeline_name="tmdb_catalogue",
    dataset_name="dlt_raw",
    destination=_DESTINATIONS[os.getenv("PIPELINE_DESTINATION") == "motherduck"],
    progress="log",
)
