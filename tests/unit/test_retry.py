"""Unit tests for sync and async request retry logic."""

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from nostradamus_ioto_sdk._base_client import make_request_with_retry
from nostradamus_ioto_sdk.async_client import make_async_request_with_retry
from nostradamus_ioto_sdk.config import RetryConfig
from nostradamus_ioto_sdk.exceptions import (
    APIConnectionError,
    APIError,
    AuthenticationError,
    RateLimitError,
    RequestTimeoutError,
    ResourceNotFoundError,
    ValidationError,
)

SYNC_SLEEP = "nostradamus_ioto_sdk._base_client.time.sleep"
ASYNC_SLEEP = "nostradamus_ioto_sdk.async_client.asyncio.sleep"


def _response(status_code: int) -> httpx.Response:
    """Build a minimal HTTP response."""
    return httpx.Response(status_code, text="body")


def _config(max_retries: int = 2) -> RetryConfig:
    """Build a retry config with deterministic backoff (0.5, 1.0, 2.0...)."""
    return RetryConfig(max_retries=max_retries, backoff_factor=0.5)


class TestSyncRetry:
    """Test make_request_with_retry."""

    def test_success_first_attempt_returns_response(self):
        """Successful request returns immediately without sleeping."""
        client = MagicMock()
        ok = _response(200)
        client.request.return_value = ok
        with patch(SYNC_SLEEP) as sleep:
            result = make_request_with_retry(
                client, "GET", "/x", _config(), MagicMock()
            )
        assert result is ok
        assert client.request.call_count == 1
        sleep.assert_not_called()

    def test_timeout_retries_then_succeeds(self):
        """Timeout is retried with backoff and logged."""
        client = MagicMock()
        ok = _response(200)
        client.request.side_effect = [httpx.ReadTimeout("slow"), ok]
        logger = MagicMock()
        with patch(SYNC_SLEEP) as sleep:
            result = make_request_with_retry(client, "GET", "/x", _config(), logger)
        assert result is ok
        sleep.assert_called_once_with(0.5)
        logger.debug.assert_called_once_with("Request timed out, retrying in 0.5s...")

    def test_timeout_exhausted_raises_chained_timeout_error(self):
        """Exhausted timeouts raise RequestTimeoutError from the httpx error."""
        client = MagicMock()
        original = httpx.ReadTimeout("slow")
        client.request.side_effect = original
        with patch(SYNC_SLEEP) as sleep:
            with pytest.raises(RequestTimeoutError) as exc_info:
                make_request_with_retry(client, "GET", "/x", _config(), MagicMock())
        assert str(exc_info.value) == "Request timed out: slow"
        assert exc_info.value.__cause__ is original
        assert client.request.call_count == 3
        assert [c.args[0] for c in sleep.call_args_list] == [0.5, 1.0]

    def test_connection_error_retries_then_succeeds(self):
        """Connection error is retried with backoff and logged."""
        client = MagicMock()
        ok = _response(200)
        client.request.side_effect = [httpx.ConnectError("refused"), ok]
        logger = MagicMock()
        with patch(SYNC_SLEEP) as sleep:
            result = make_request_with_retry(client, "GET", "/x", _config(), logger)
        assert result is ok
        sleep.assert_called_once_with(0.5)
        logger.debug.assert_called_once_with("Connection error, retrying in 0.5s...")

    def test_connection_error_exhausted_raises_chained_connection_error(self):
        """Exhausted connection errors raise APIConnectionError from httpx error."""
        client = MagicMock()
        original = httpx.ConnectError("refused")
        client.request.side_effect = original
        with patch(SYNC_SLEEP) as sleep:
            with pytest.raises(APIConnectionError) as exc_info:
                make_request_with_retry(client, "GET", "/x", _config(), MagicMock())
        assert str(exc_info.value) == "Connection error: refused"
        assert exc_info.value.__cause__ is original
        assert client.request.call_count == 3
        assert [c.args[0] for c in sleep.call_args_list] == [0.5, 1.0]

    def test_retryable_status_retries_then_succeeds(self):
        """Retryable status code is retried with backoff and logged."""
        client = MagicMock()
        ok = _response(200)
        client.request.side_effect = [_response(503), ok]
        logger = MagicMock()
        with patch(SYNC_SLEEP) as sleep:
            result = make_request_with_retry(client, "GET", "/x", _config(), logger)
        assert result is ok
        sleep.assert_called_once_with(0.5)
        logger.debug.assert_called_once_with("Retryable error 503, retrying in 0.5s...")

    def test_retryable_status_exhausted_raises_api_error(self):
        """Exhausted retryable status raises the original APIError."""
        client = MagicMock()
        client.request.return_value = _response(503)
        with patch(SYNC_SLEEP) as sleep:
            with pytest.raises(APIError) as exc_info:
                make_request_with_retry(client, "GET", "/x", _config(), MagicMock())
        assert exc_info.value.status_code == 503
        assert client.request.call_count == 3
        assert sleep.call_count == 2

    def test_non_retryable_status_raises_without_retry(self):
        """Non-retryable status (400) is raised immediately."""
        client = MagicMock()
        client.request.return_value = _response(400)
        with patch(SYNC_SLEEP) as sleep:
            with pytest.raises(APIError) as exc_info:
                make_request_with_retry(client, "GET", "/x", _config(), MagicMock())
        assert exc_info.value.status_code == 400
        assert client.request.call_count == 1
        sleep.assert_not_called()

    def test_not_found_raises_without_retry(self):
        """404 is raised immediately as ResourceNotFoundError."""
        client = MagicMock()
        client.request.return_value = _response(404)
        with patch(SYNC_SLEEP) as sleep:
            with pytest.raises(ResourceNotFoundError):
                make_request_with_retry(client, "GET", "/x", _config(), MagicMock())
        assert client.request.call_count == 1
        sleep.assert_not_called()

    @pytest.mark.parametrize(
        ("status_code", "error_type"),
        [(429, RateLimitError), (401, AuthenticationError), (422, ValidationError)],
    )
    def test_never_retried_errors_raise_immediately(self, status_code, error_type):
        """Rate limit, auth, and validation errors are never retried."""
        client = MagicMock()
        client.request.return_value = _response(status_code)
        with patch(SYNC_SLEEP) as sleep:
            with pytest.raises(error_type):
                make_request_with_retry(client, "GET", "/x", _config(), MagicMock())
        assert client.request.call_count == 1
        sleep.assert_not_called()

    def test_zero_retries_raises_on_first_failure(self):
        """With max_retries=0 the first failure is raised without sleeping."""
        client = MagicMock()
        client.request.side_effect = httpx.ReadTimeout("slow")
        with patch(SYNC_SLEEP) as sleep:
            with pytest.raises(RequestTimeoutError):
                make_request_with_retry(
                    client, "GET", "/x", _config(max_retries=0), MagicMock()
                )
        assert client.request.call_count == 1
        sleep.assert_not_called()

    def test_negative_retries_raises_max_retries_exceeded(self):
        """With no attempts the fallback APIError is raised."""
        client = MagicMock()
        with pytest.raises(APIError, match="Max retries exceeded"):
            make_request_with_retry(
                client, "GET", "/x", _config(max_retries=-1), MagicMock()
            )
        client.request.assert_not_called()


class TestAsyncRetry:
    """Test make_async_request_with_retry."""

    @staticmethod
    def _client(*results):
        """Build an async client whose request yields the given results."""
        client = MagicMock()
        client.request = AsyncMock(side_effect=list(results))
        return client

    async def test_success_first_attempt_returns_response(self):
        """Successful request returns immediately without sleeping."""
        ok = _response(200)
        client = self._client(ok)
        with patch(ASYNC_SLEEP, new_callable=AsyncMock) as sleep:
            result = await make_async_request_with_retry(
                client, "GET", "/x", _config(), MagicMock()
            )
        assert result is ok
        assert client.request.await_count == 1
        sleep.assert_not_called()

    async def test_timeout_retries_then_succeeds(self):
        """Timeout is retried with backoff and logged."""
        ok = _response(200)
        client = self._client(httpx.ReadTimeout("slow"), ok)
        logger = MagicMock()
        with patch(ASYNC_SLEEP, new_callable=AsyncMock) as sleep:
            result = await make_async_request_with_retry(
                client, "GET", "/x", _config(), logger
            )
        assert result is ok
        sleep.assert_awaited_once_with(0.5)
        logger.debug.assert_called_once_with("Request timed out, retrying in 0.5s...")

    async def test_timeout_exhausted_raises_chained_timeout_error(self):
        """Exhausted timeouts raise RequestTimeoutError from the httpx error."""
        original = httpx.ReadTimeout("slow")
        client = self._client(original, original, original)
        with patch(ASYNC_SLEEP, new_callable=AsyncMock) as sleep:
            with pytest.raises(RequestTimeoutError) as exc_info:
                await make_async_request_with_retry(
                    client, "GET", "/x", _config(), MagicMock()
                )
        assert str(exc_info.value) == "Request timed out: slow"
        assert exc_info.value.__cause__ is original
        assert client.request.await_count == 3
        assert [c.args[0] for c in sleep.await_args_list] == [0.5, 1.0]

    async def test_connection_error_retries_then_succeeds(self):
        """Connection error is retried with backoff and logged."""
        ok = _response(200)
        client = self._client(httpx.ConnectError("refused"), ok)
        logger = MagicMock()
        with patch(ASYNC_SLEEP, new_callable=AsyncMock) as sleep:
            result = await make_async_request_with_retry(
                client, "GET", "/x", _config(), logger
            )
        assert result is ok
        sleep.assert_awaited_once_with(0.5)
        logger.debug.assert_called_once_with("Connection error, retrying in 0.5s...")

    async def test_connection_error_exhausted_raises_chained_connection_error(self):
        """Exhausted connection errors raise APIConnectionError from httpx error."""
        original = httpx.ConnectError("refused")
        client = self._client(original, original, original)
        with patch(ASYNC_SLEEP, new_callable=AsyncMock) as sleep:
            with pytest.raises(APIConnectionError) as exc_info:
                await make_async_request_with_retry(
                    client, "GET", "/x", _config(), MagicMock()
                )
        assert str(exc_info.value) == "Connection error: refused"
        assert exc_info.value.__cause__ is original
        assert client.request.await_count == 3
        assert [c.args[0] for c in sleep.await_args_list] == [0.5, 1.0]

    async def test_retryable_status_retries_then_succeeds(self):
        """Retryable status code is retried with backoff and logged."""
        ok = _response(200)
        client = self._client(_response(503), ok)
        logger = MagicMock()
        with patch(ASYNC_SLEEP, new_callable=AsyncMock) as sleep:
            result = await make_async_request_with_retry(
                client, "GET", "/x", _config(), logger
            )
        assert result is ok
        sleep.assert_awaited_once_with(0.5)
        logger.debug.assert_called_once_with("Retryable error 503, retrying in 0.5s...")

    async def test_retryable_status_exhausted_raises_api_error(self):
        """Exhausted retryable status raises the original APIError."""
        client = self._client(_response(503), _response(503), _response(503))
        with patch(ASYNC_SLEEP, new_callable=AsyncMock) as sleep:
            with pytest.raises(APIError) as exc_info:
                await make_async_request_with_retry(
                    client, "GET", "/x", _config(), MagicMock()
                )
        assert exc_info.value.status_code == 503
        assert client.request.await_count == 3
        assert sleep.await_count == 2

    async def test_non_retryable_status_raises_without_retry(self):
        """Non-retryable status (400) is raised immediately."""
        client = self._client(_response(400))
        with patch(ASYNC_SLEEP, new_callable=AsyncMock) as sleep:
            with pytest.raises(APIError) as exc_info:
                await make_async_request_with_retry(
                    client, "GET", "/x", _config(), MagicMock()
                )
        assert exc_info.value.status_code == 400
        assert client.request.await_count == 1
        sleep.assert_not_called()

    async def test_not_found_raises_without_retry(self):
        """404 is raised immediately as ResourceNotFoundError."""
        client = self._client(_response(404))
        with patch(ASYNC_SLEEP, new_callable=AsyncMock) as sleep:
            with pytest.raises(ResourceNotFoundError):
                await make_async_request_with_retry(
                    client, "GET", "/x", _config(), MagicMock()
                )
        assert client.request.await_count == 1
        sleep.assert_not_called()

    @pytest.mark.parametrize(
        ("status_code", "error_type"),
        [(429, RateLimitError), (401, AuthenticationError), (422, ValidationError)],
    )
    async def test_never_retried_errors_raise_immediately(
        self, status_code, error_type
    ):
        """Rate limit, auth, and validation errors are never retried."""
        client = self._client(_response(status_code))
        with patch(ASYNC_SLEEP, new_callable=AsyncMock) as sleep:
            with pytest.raises(error_type):
                await make_async_request_with_retry(
                    client, "GET", "/x", _config(), MagicMock()
                )
        assert client.request.await_count == 1
        sleep.assert_not_called()

    async def test_zero_retries_raises_on_first_failure(self):
        """With max_retries=0 the first failure is raised without sleeping."""
        client = self._client(httpx.ReadTimeout("slow"))
        with patch(ASYNC_SLEEP, new_callable=AsyncMock) as sleep:
            with pytest.raises(RequestTimeoutError):
                await make_async_request_with_retry(
                    client, "GET", "/x", _config(max_retries=0), MagicMock()
                )
        assert client.request.await_count == 1
        sleep.assert_not_called()

    async def test_negative_retries_raises_max_retries_exceeded(self):
        """With no attempts the fallback APIError is raised."""
        client = self._client()
        with pytest.raises(APIError, match="Max retries exceeded"):
            await make_async_request_with_retry(
                client, "GET", "/x", _config(max_retries=-1), MagicMock()
            )
        client.request.assert_not_called()
