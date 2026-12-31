"""Tests for retry behavior in summarize_violence_gore.

Covers exponential backoff retry logic for rate-limited (429) and server
error (5xx) responses from the Mistral Conversations API. All HTTP calls
are mocked; no real API requests are made.
"""

from __future__ import annotations

from unittest import mock

import pytest
import requests

from ingestion.sources.horror_movies.api.violence_gore_summary import main as vgs_main
from ingestion.sources.horror_movies.api.violence_gore_summary.main import (
    INITIAL_BACKOFF,
    MAX_RETRIES,
    summarize_violence_gore,
)


def make_mock_response(
    status_code: int = 200,
    json_data: dict | None = None,
) -> mock.Mock:
    """Build a mock requests.Response with the given status and JSON body."""
    response = mock.Mock(spec=requests.Response)
    response.status_code = status_code
    response.json.return_value = json_data or {
        "outputs": [
            {
                "type": "message.output",
                "content": [{"type": "text", "text": "summary text"}],
            }
        ]
    }
    if status_code >= 400:
        response.raise_for_status.side_effect = requests.HTTPError(
            f"{status_code} error", response=response
        )
    else:
        response.raise_for_status.return_value = None
    return response


def test_successful_request_no_retry() -> None:
    """A 200 response succeeds on the first attempt with no retries."""
    with (
        mock.patch.object(
            vgs_main.requests,
            "post",
            return_value=make_mock_response(200),
        ) as mock_post,
        mock.patch.object(vgs_main.time, "sleep") as mock_sleep,
    ):
        result = summarize_violence_gore(
            title="Test Movie",
            release_date="2000-01-01",
            api_key="test-key",
            base_url="https://api.mistral.invalid/v1",
        )

    assert result["summary"] == "summary text"
    assert mock_post.call_count == 1
    # Only the inter-request delay, no backoff sleeps
    mock_sleep.assert_called_once_with(vgs_main.REQUEST_DELAY)


def test_429_retries_with_exponential_backoff_then_succeeds() -> None:
    """A 429 response triggers retries with increasing backoff until success."""
    responses = [
        make_mock_response(429),
        make_mock_response(429),
        make_mock_response(200),
    ]
    with (
        mock.patch.object(
            vgs_main.requests, "post", side_effect=responses
        ) as mock_post,
        mock.patch.object(vgs_main.time, "sleep") as mock_sleep,
    ):
        result = summarize_violence_gore(
            title="Test Movie",
            release_date="2000-01-01",
            api_key="test-key",
            base_url="https://api.mistral.invalid/v1",
        )

    assert result["summary"] == "summary text"
    assert mock_post.call_count == 3

    # Check backoff schedule: INITIAL_BACKOFF, then INITIAL_BACKOFF * 2,
    # then the final REQUEST_DELAY after success.
    sleep_calls = [call.args[0] for call in mock_sleep.call_args_list]
    assert sleep_calls[0] == INITIAL_BACKOFF
    assert sleep_calls[1] == INITIAL_BACKOFF * vgs_main.BACKOFF_MULTIPLIER
    assert sleep_calls[2] == vgs_main.REQUEST_DELAY


def test_429_exhausts_retries_and_raises() -> None:
    """When all retries are exhausted on 429, the HTTPError is raised."""
    with (
        mock.patch.object(
            vgs_main.requests,
            "post",
            return_value=make_mock_response(429),
        ) as mock_post,
        mock.patch.object(vgs_main.time, "sleep"),
    ):
        with pytest.raises(requests.HTTPError) as exc_info:
            summarize_violence_gore(
                title="Test Movie",
                release_date="2000-01-01",
                api_key="test-key",
                base_url="https://api.mistral.invalid/v1",
            )

    assert exc_info.value.response.status_code == 429
    # Initial attempt + MAX_RETRIES retries
    assert mock_post.call_count == MAX_RETRIES + 1


def test_500_retries_then_succeeds() -> None:
    """A 500 server error is retryable and succeeds on a later attempt."""
    responses = [
        make_mock_response(500),
        make_mock_response(200),
    ]
    with (
        mock.patch.object(
            vgs_main.requests, "post", side_effect=responses
        ) as mock_post,
        mock.patch.object(vgs_main.time, "sleep"),
    ):
        result = summarize_violence_gore(
            title="Test Movie",
            release_date="2000-01-01",
            api_key="test-key",
            base_url="https://api.mistral.invalid/v1",
        )

    assert result["summary"] == "summary text"
    assert mock_post.call_count == 2


def test_503_retries_then_succeeds() -> None:
    """A 503 service unavailable error is retryable."""
    responses = [
        make_mock_response(503),
        make_mock_response(200),
    ]
    with (
        mock.patch.object(
            vgs_main.requests, "post", side_effect=responses
        ) as mock_post,
        mock.patch.object(vgs_main.time, "sleep"),
    ):
        result = summarize_violence_gore(
            title="Test Movie",
            release_date="2000-01-01",
            api_key="test-key",
            base_url="https://api.mistral.invalid/v1",
        )

    assert result["summary"] == "summary text"
    assert mock_post.call_count == 2


def test_non_retryable_400_raises_immediately() -> None:
    """A 400 bad request is not retryable and raises on the first attempt."""
    with (
        mock.patch.object(
            vgs_main.requests,
            "post",
            return_value=make_mock_response(400),
        ) as mock_post,
        mock.patch.object(vgs_main.time, "sleep") as mock_sleep,
    ):
        with pytest.raises(requests.HTTPError) as exc_info:
            summarize_violence_gore(
                title="Test Movie",
                release_date="2000-01-01",
                api_key="test-key",
                base_url="https://api.mistral.invalid/v1",
            )

    assert exc_info.value.response.status_code == 400
    assert mock_post.call_count == 1
    mock_sleep.assert_not_called()


def test_non_retryable_401_raises_immediately() -> None:
    """A 401 unauthorized is not retryable and raises immediately."""
    with (
        mock.patch.object(
            vgs_main.requests,
            "post",
            return_value=make_mock_response(401),
        ) as mock_post,
        mock.patch.object(vgs_main.time, "sleep") as mock_sleep,
    ):
        with pytest.raises(requests.HTTPError) as exc_info:
            summarize_violence_gore(
                title="Test Movie",
                release_date="2000-01-01",
                api_key="test-key",
                base_url="https://api.mistral.invalid/v1",
            )

    assert exc_info.value.response.status_code == 401
    assert mock_post.call_count == 1
    mock_sleep.assert_not_called()


def test_non_retryable_404_raises_immediately() -> None:
    """A 404 not found is not retryable and raises immediately."""
    with (
        mock.patch.object(
            vgs_main.requests,
            "post",
            return_value=make_mock_response(404),
        ) as mock_post,
        mock.patch.object(vgs_main.time, "sleep") as mock_sleep,
    ):
        with pytest.raises(requests.HTTPError) as exc_info:
            summarize_violence_gore(
                title="Test Movie",
                release_date="2000-01-01",
                api_key="test-key",
                base_url="https://api.mistral.invalid/v1",
            )

    assert exc_info.value.response.status_code == 404
    assert mock_post.call_count == 1
    mock_sleep.assert_not_called()


def test_connection_error_not_retried() -> None:
    """A connection error (non-HTTP) propagates without retry."""
    with (
        mock.patch.object(
            vgs_main.requests,
            "post",
            side_effect=requests.ConnectionError("connection refused"),
        ) as mock_post,
        mock.patch.object(vgs_main.time, "sleep") as mock_sleep,
    ):
        with pytest.raises(requests.ConnectionError):
            summarize_violence_gore(
                title="Test Movie",
                release_date="2000-01-01",
                api_key="test-key",
                base_url="https://api.mistral.invalid/v1",
            )

    assert mock_post.call_count == 1
    mock_sleep.assert_not_called()


def test_timeout_not_retried() -> None:
    """A read timeout (non-HTTP) propagates without retry."""
    with (
        mock.patch.object(
            vgs_main.requests,
            "post",
            side_effect=requests.ReadTimeout("read timed out"),
        ) as mock_post,
        mock.patch.object(vgs_main.time, "sleep") as mock_sleep,
    ):
        with pytest.raises(requests.ReadTimeout):
            summarize_violence_gore(
                title="Test Movie",
                release_date="2000-01-01",
                api_key="test-key",
                base_url="https://api.mistral.invalid/v1",
            )

    assert mock_post.call_count == 1
    mock_sleep.assert_not_called()


def test_backoff_capped_at_max() -> None:
    """Backoff duration never exceeds MAX_BACKOFF."""
    responses = [make_mock_response(429) for _ in range(MAX_RETRIES)] + [
        make_mock_response(200)
    ]
    with (
        mock.patch.object(
            vgs_main.requests, "post", side_effect=responses
        ) as mock_post,
        mock.patch.object(vgs_main.time, "sleep") as mock_sleep,
    ):
        summarize_violence_gore(
            title="Test Movie",
            release_date="2000-01-01",
            api_key="test-key",
            base_url="https://api.mistral.invalid/v1",
        )

    sleep_calls = [call.args[0] for call in mock_sleep.call_args_list]
    backoff_sleeps = sleep_calls[:-1]  # Exclude final REQUEST_DELAY
    for backoff in backoff_sleeps:
        assert backoff <= vgs_main.MAX_BACKOFF


def test_missing_api_key_raises_value_error() -> None:
    """A missing API key raises ValueError before any HTTP request."""
    with (
        mock.patch.object(vgs_main.requests, "post") as mock_post,
        pytest.raises(ValueError, match="API_KEY"),
    ):
        summarize_violence_gore(
            title="Test Movie",
            release_date="2000-01-01",
            api_key="",
            base_url="https://api.mistral.invalid/v1",
        )

    mock_post.assert_not_called()
