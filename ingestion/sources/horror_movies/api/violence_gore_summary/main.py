"""
dlt source for detailed violence/gore content notes via the Mistral Chat Completions API.

For each attempted movie in ID-ordered rotating batches, sends a chat completion
request to the Mistral Chat Completions API (``/v1/chat/completions``) and asks
for a detailed violence and gore content note based on the model's training
knowledge, covering what violence/gore appears, how graphic and severe it is,
and how frequently it occurs. The assistant message is stored as the summary.
Severity and frequency classification is deliberately left to downstream
warehouse modeling; the prompt requests detailed descriptive text (no rating
labels) for the downstream decision model to classify from.

No web search is performed — the model relies on its training data. For films
the model does not know about, a separate web-search pipeline can be built.
``scraped_at`` marks the snapshot.

Rotation
--------
Each run attempts **at most** ``BATCH_SIZE`` (25) catalogue records — one
Mistral chat completion per attempted record — selecting records after the
last attempted id from persistent dlt resource state. The first run starts
at the lowest id; consecutive runs process subsequent batches and the final
batch may contain fewer than 25 records. Caught ``requests.RequestException``
failures are logged and still count as attempts, so persistent API failures
cannot stall the rotation; unexpected exceptions during resource iteration
propagate before ``advance_rotation`` is called. Once every catalogue record has been
attempted the rotation is complete: later runs yield no rows and make no
Mistral requests until the rotation state is explicitly reset (there is no
automatic wrap-around). See ``ingestion/README.md`` for the operator reset
procedure and the catalogue-change and replace-disposition interactions.

Rate limiting
-------------
Requests are spaced ``REQUEST_DELAY`` (1.0s) apart with a per-attempt
timeout of ``REQUEST_TIMEOUT`` (60s). Rate-limited (429) and server error
(5xx) responses are retried up to ``MAX_RETRIES`` (3) times with exponential
backoff starting at ``INITIAL_BACKOFF`` (2s), doubling each attempt, capped
at ``MAX_BACKOFF`` (30s). Non-retryable 4xx errors raise immediately.
Per-attempt timing is logged at INFO level; retry warnings include elapsed
time and backoff duration.

Secrets
-------
Resolved from environment variables (loaded via ``.env``):

    SOURCES__MISTRAL__API_KEY
"""

# dlt config section: resolves [sources.mistral] config and
# SOURCES__MISTRAL__* env keys independently of the source rename.
__source_name__ = "mistral"

import logging
import time
from datetime import datetime, timezone
from typing import Iterator, TypedDict

import dlt
import requests

from ingestion.sources.horror_movies.api.omdb.main import (
    MovieCatalogueRecord,
    read_movie_catalogue,
)

REQUEST_DELAY = 1.0  # Delay between API requests to avoid rate limiting
REQUEST_TIMEOUT = 60  # Per-attempt HTTP timeout in seconds
DEFAULT_MODEL = "mistral-5-flash"
CHAT_COMPLETIONS_PATH = "/chat/completions"
BATCH_SIZE = (
    100  # Maximum catalogue records attempted per run (reduced for rate limits)
)
ROTATION_STATE_KEY = "rotation"

# Retry configuration for rate-limited (429) and server error (5xx) responses
MAX_RETRIES = 3  # Maximum retry attempts per request
INITIAL_BACKOFF = 2.0  # Initial backoff in seconds before first retry
MAX_BACKOFF = 30.0  # Maximum backoff cap in seconds
BACKOFF_MULTIPLIER = 2.0  # Exponential backoff multiplier
RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})

logger = logging.getLogger(__name__)


class Citation(TypedDict):
    """One citation. Always empty list — no web search is performed."""

    title: str | None
    url: str


class ParsedSummary(TypedDict):
    """Result of a Mistral chat completion request."""

    summary: str
    citations: list[Citation]  # Always empty — no web search


class SummaryResult(TypedDict):
    """One yielded ``violence_gore_summary`` row (ingestion schema)."""

    title: str
    release_date: str
    tmdb_id: int
    model: str
    summary: str
    citations: list[Citation]
    scraped_at: datetime


class RotationState(TypedDict, total=False):
    """Persistent rotation progress kept in the dlt resource state.

    ``last_attempted_id`` is the highest catalogue id attempted so far
    (absent before the first attempt); ``complete`` is set once every
    catalogue record visible to a run has been attempted.
    """

    last_attempted_id: int
    complete: bool


INSTRUCTIONS = (
    "You are a film content analyst. Answer with detailed, factual content "
    "notes based on your knowledge of the film. When you cannot find "
    "pertinent information about a movie, say so plainly instead of guessing."
)

SUMMARY_PROMPT_TEMPLATE = """\
Summarize the violence and gore content of the movie '{title}' released on \
{release_date} based on your knowledge of the film. Match the film title \
and date in case there is more than one movie with the same title. If you \
cannot find any pertinent information on the movie then state that you are \
unable to find it.

Answer with a detailed violence/gore content note (a few sentences per \
point) describing factually and in prose: what violence and gore appears \
in the movie (the specific types of violent or gory scenes); how graphic \
and severe it is (amount of blood and injury detail, psychological \
intensity, how disturbing the content is); and how frequently it occurs \
(isolated scenes versus recurring throughout the film, and whether the \
violence is central to the plot or incidental). Do not assign rating \
labels or scores; describe the content factually in prose so downstream \
classification can assess severity and frequency from the description.
"""


def summarize_violence_gore(
    title: str,
    release_date: str,
    api_key: str,
    base_url: str,
    model: str = DEFAULT_MODEL,
    max_retries: int = MAX_RETRIES,
) -> ParsedSummary:
    """
    Request a detailed violence/gore content note for one movie from Mistral.

    Sends a chat completion request to the Mistral Chat Completions API
    (``/v1/chat/completions``) with a system instruction and user prompt.
    No web search is performed — the model relies on its training data.

    Retries with exponential backoff on rate-limited (429) and server
    error (5xx) responses. Non-retryable errors (4xx other than 429)
    raise immediately.

    Parameters
    ----------
    title : str
        The title of the movie to analyze.
    release_date : str
        The release date of the movie in YYYY-MM-DD format.
    api_key : str
        Mistral API key sent as a bearer token.
    base_url : str
        Mistral API base URL (e.g. ``https://api.mistral.ai/v1``).
    model : str, optional
        Mistral model name. Default is ``mistral-5-flash``.
    max_retries : int, optional
        Maximum retry attempts for retryable errors. Default is
        ``MAX_RETRIES`` (3).

    Returns
    -------
    ParsedSummary
        Keys ``summary`` (text of the assistant message) and ``citations``
        (always an empty list — no web search is performed).

    Raises
    ------
    ValueError
        If the API key is missing or the response has no assistant
        message.
    requests.HTTPError
        If the API returns a non-retryable error status code, or if
        all retry attempts are exhausted for a retryable error.
    """
    if not api_key:
        raise ValueError("SOURCES__MISTRAL__API_KEY environment variable is not set")

    logger.info(
        "Mistral request config: model=%s, base_url=%s, max_retries=%d",
        model,
        base_url,
        max_retries,
    )

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": INSTRUCTIONS},
            {
                "role": "user",
                "content": SUMMARY_PROMPT_TEMPLATE.format(
                    title=title, release_date=release_date
                ),
            },
        ],
    }
    logger.debug("Mistral payload for %s: %s", title, payload)
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    last_error: requests.HTTPError | None = None
    for attempt in range(max_retries + 1):
        attempt_start = time.monotonic()
        try:
            response = requests.post(
                f"{base_url}{CHAT_COMPLETIONS_PATH}",
                json=payload,
                headers=headers,
                timeout=REQUEST_TIMEOUT,
            )
            response.raise_for_status()
            attempt_elapsed = time.monotonic() - attempt_start
            logger.info(
                "Mistral request for %s succeeded on attempt %d/%d in %.1fs",
                title,
                attempt + 1,
                max_retries + 1,
                attempt_elapsed,
            )
            break
        except requests.HTTPError as error:
            attempt_elapsed = time.monotonic() - attempt_start
            status_code = (
                error.response.status_code if error.response is not None else None
            )
            if status_code not in RETRYABLE_STATUS_CODES or attempt == max_retries:
                logger.error(
                    "Mistral request for %s failed with status %s on attempt %d/%d "
                    "after %.1fs — not retrying",
                    title,
                    status_code,
                    attempt + 1,
                    max_retries + 1,
                    attempt_elapsed,
                )
                raise
            last_error = error
            backoff = min(INITIAL_BACKOFF * (BACKOFF_MULTIPLIER**attempt), MAX_BACKOFF)
            logger.warning(
                "Mistral request for %s failed with status %s on attempt %d/%d "
                "after %.1fs. Retrying in %.1f seconds...",
                title,
                status_code,
                attempt + 1,
                max_retries + 1,
                attempt_elapsed,
                backoff,
            )
            time.sleep(backoff)
    else:
        # Should not reach here due to break/raise above, but satisfy linters
        if last_error is not None:
            raise last_error

    time.sleep(REQUEST_DELAY)

    data = response.json()
    choices = data.get("choices", [])
    if not choices:
        logger.error(
            "Mistral response for %s has no 'choices'. Full response: %s",
            title,
            data,
        )
        raise ValueError("Unexpected API response structure: no 'choices' entry")
    message = choices[0].get("message", {})
    content = message.get("content")

    # Content is either a plain string or a list of typed chunks.
    # ``text`` chunks carry the summary; ``thinking`` chunks (model
    # reasoning) and everything else are ignored.
    if isinstance(content, list):
        text_parts = [
            chunk.get("text", "") for chunk in content if chunk.get("type") == "text"
        ]
        content = "".join(text_parts)
    elif content is None:
        content = ""

    logger.info(
        "Mistral response for %s: content_length=%d, finish_reason=%s",
        title,
        len(content),
        choices[0].get("finish_reason", "unknown"),
    )

    return {"summary": content, "citations": []}


def select_rotation_batch(
    movies: list[MovieCatalogueRecord],
    last_attempted_id: int | None,
) -> list[MovieCatalogueRecord]:
    """
    Select the next rotation batch from the catalogue.

    Records whose ``id`` is greater than ``last_attempted_id`` are taken in
    catalogue order (``id`` ascending, the ``read_movie_catalogue``
    contract), capped at ``BATCH_SIZE``. ``None`` selects from the lowest
    id.

    Parameters
    ----------
    movies : list[MovieCatalogueRecord]
        Catalogue records ordered by ``id`` ascending.
    last_attempted_id : int or None
        Highest catalogue ``id`` attempted by a previous run; ``None``
        before the first attempt.

    Returns
    -------
    list[MovieCatalogueRecord]
        The next batch of at most ``BATCH_SIZE`` records; empty when every
        catalogue record has already been attempted.
    """
    return [
        movie
        for movie in movies
        if last_attempted_id is None or movie["id"] > last_attempted_id
    ][:BATCH_SIZE]


def advance_rotation(
    rotation: RotationState,
    batch: list[MovieCatalogueRecord],
    movies: list[MovieCatalogueRecord],
) -> None:
    """
    Persist rotation progress after a fully attempted batch.

    Every record in ``batch`` counts as attempted — summaries and caught
    ``requests.RequestException`` failures alike — so persistent API
    failures cannot stall the rotation. ``complete`` is set when the batch
    reached the highest catalogue id, after which later runs yield nothing
    until the state is reset.

    Parameters
    ----------
    rotation : RotationState
        Writable rotation slot of the dlt resource state (mutated).
    batch : list[MovieCatalogueRecord]
        The batch just attempted, in catalogue order; must be non-empty.
    movies : list[MovieCatalogueRecord]
        The full catalogue for this run, ordered by ``id`` ascending.
    """
    rotation["last_attempted_id"] = batch[-1]["id"]
    rotation["complete"] = batch[-1]["id"] >= movies[-1]["id"]


@dlt.source(name="violence_gore_summary")
def violence_gore_summary_source(
    api_key: str = dlt.secrets.value,
    base_url: str = dlt.config.value,
    model: str = DEFAULT_MODEL,
) -> dlt.sources.DltSource:
    """
    Violence/gore summary source: rotating batches of Mistral chat completions.

    Reads the movie catalogue from the pipeline destination and requests a
    detailed violence/gore content note for at most ``BATCH_SIZE`` (25) not-yet-
    attempted records per run, using persistent dlt resource state
    (``rotation`` slot: ``last_attempted_id`` and ``complete``). The first
    run starts at the lowest catalogue id; once every record has been
    attempted the rotation is complete and later runs make no Mistral
    requests until the resource state is reset (no automatic wrap-around).

    Writes to table: ``violence_gore_summary`` (append-only) with a
    ``violence_gore_summary__citations`` child table (always empty — no
    web search is performed).

    Interactions with dlt resource state and write dispositions:

    * Rotation progress is mutated only after the whole batch is attempted;
      extraction exceptions before that point leave it unchanged. dlt saves
      extract state before normalize/load, so recovery from later step
      failures and pending packages remains runtime-unverified.
    * The ``write_disposition="replace"`` shorthand (used by the
      ``violence_gore_summary_refresh_job``) resets resource state at
      extract time: every refresh run restarts the rotation at the lowest
      id instead of advancing it.
    * Catalogue changes mid-rotation: higher-id additions are picked up by
      later batches; additions with ids at or below ``last_attempted_id``
      are never attempted until a reset. An empty catalogue leaves the
      rotation untouched and never marks it complete.

    Parameters
    ----------
    api_key : str
        Mistral API key. Resolved from env var ``SOURCES__MISTRAL__API_KEY``.
    base_url : str
        Mistral API base URL. Resolved from ``.dlt/config.toml``.
    model : str, optional
        Mistral model name. Default is ``mistral-5-flash``;
        overridable via a ``model`` entry in the ``[sources.mistral]``
        config section.

    Returns
    -------
    dlt.sources.DltSource
        The ``violence_gore_summary`` source with its resource of the
        same name.
    """
    logger.info(
        "violence_gore_summary source initialized: model=%s, base_url=%s, "
        "batch_size=%d, request_delay=%.1fs, timeout=%ds, max_retries=%d",
        model,
        base_url,
        BATCH_SIZE,
        REQUEST_DELAY,
        REQUEST_TIMEOUT,
        MAX_RETRIES,
    )

    @dlt.resource(name="violence_gore_summary", write_disposition="append")
    def violence_gore_summary() -> Iterator[SummaryResult]:
        """
        Yield summary rows for the next rotation batch of catalogue movies.

        Yields
        ------
        SummaryResult
            One row per successfully summarized movie in the batch
            (at most ``BATCH_SIZE`` = 25): movie identifiers, the model name,
            summary text, citations (always empty) and the ``scraped_at``
            snapshot timestamp. Yields nothing when the rotation is complete
            or the catalogue is empty. Annotation is a hint only; dlt does
            not enforce resource return annotations.
        """
        rotation: RotationState = dlt.current.resource_state().setdefault(
            ROTATION_STATE_KEY, {}
        )
        if rotation.get("complete"):
            logger.info(
                "violence_gore_summary rotation complete: yielding no rows "
                "and making no Mistral requests (reset required to re-run)"
            )
            return

        movies = read_movie_catalogue()
        if not movies:
            logger.warning("movie_catalogue is empty; rotation progress left unchanged")
            return

        batch = select_rotation_batch(movies, rotation.get("last_attempted_id"))
        if not batch:
            # Every currently visible catalogue record was already
            # attempted (e.g. the catalogue shrank below the cursor), so
            # the rotation is exhausted. An empty catalogue cannot reach
            # this branch because it returns above.
            logger.info(
                "No unattempted catalogue records after id %s; marking "
                "violence_gore_summary rotation complete",
                rotation.get("last_attempted_id"),
            )
            rotation["complete"] = True
            return

        scraped_at = datetime.now(timezone.utc)
        batch_start = time.monotonic()
        logger.info(
            "Starting violence_gore_summary batch of %d films (ids %d–%d)",
            len(batch),
            batch[0]["id"],
            batch[-1]["id"],
        )

        for index, movie in enumerate(batch, start=1):
            title = movie.get("title") or movie.get("original_title", "")
            release_date = movie.get("release_date", "")
            film_start = time.monotonic()
            logger.info(
                "[%d/%d] Processing %s (id=%d)",
                index,
                len(batch),
                title,
                movie.get("id"),
            )
            try:
                result = summarize_violence_gore(
                    title=title,
                    release_date=release_date,
                    api_key=api_key,
                    base_url=base_url,
                    model=model,
                )
            except requests.RequestException as error:
                # Logged but still counted as an attempt by
                # advance_rotation below, so persistent failures cannot
                # stall the rotation.
                film_elapsed = time.monotonic() - film_start
                logger.error(
                    "[%d/%d] FAILED %s after %.1fs: %s",
                    index,
                    len(batch),
                    title,
                    film_elapsed,
                    error,
                )
                continue

            film_elapsed = time.monotonic() - film_start
            logger.info(
                "[%d/%d] OK %s in %.1fs",
                index,
                len(batch),
                title,
                film_elapsed,
            )

            yield {
                "title": title,
                "release_date": release_date,
                "tmdb_id": movie.get("id"),
                "model": model,
                "summary": result["summary"],
                "citations": result["citations"],
                "scraped_at": scraped_at,
            }

        batch_elapsed = time.monotonic() - batch_start
        logger.info(
            "Finished violence_gore_summary batch of %d films in %.1fs (%.1fs avg/film)",
            len(batch),
            batch_elapsed,
            batch_elapsed / len(batch),
        )

        # Reached only when the whole batch was attempted without an
        # unexpected exception. Post-extract recovery is dlt runtime behavior
        # not covered by these tests.
        advance_rotation(rotation, batch, movies)

    return violence_gore_summary
