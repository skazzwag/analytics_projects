"""dlt loads for the OMDb box-office source."""

import os

import dlt

from ingestion.sources.horror_movies.api.omdb.main import box_office_source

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

box_office_load_source = box_office_source()
box_office_pipeline = dlt.pipeline(
    pipeline_name="box_office",
    dataset_name="dlt_raw",
    destination=_DESTINATIONS[os.getenv("PIPELINE_DESTINATION") == "motherduck"],
    progress="log",
)
