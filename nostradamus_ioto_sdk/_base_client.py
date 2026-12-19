"""Base client functionality for Nostradamus IoTO SDK."""

import time
from typing import Any

import httpx

from ._http import should_retry
from .config import RetryConfig
from .exceptions import (
    APIConnectionError,
    APIError,
    AuthenticationError,
    RateLimitError,
    RequestTimeoutError,
    ResourceNotFoundError,
    ValidationError,
)


def handle_response(response: httpx.Response) -> httpx.Response:
    """Handle HTTP response and raise appropriate exceptions.

    Args:
        response: HTTP response object

    Returns:
        Response if successful

    Raises:
        AuthenticationError: For 401/403 errors
        ResourceNotFoundError: For 404 errors
        ValidationError: For 422 errors
        RateLimitError: For 429 errors
        APIError: For other error responses
    """
    if response.status_code < 400:
        return response

    # Handle specific status codes
    if response.status_code in (401, 403):
        raise AuthenticationError(
            f"Authentication failed: {response.text}",
            status_code=response.status_code,
            response=response,
        )

    if response.status_code == 404:
        raise ResourceNotFoundError(
            f"Resource not found: {response.text}", response=response
        )

    if response.status_code == 422:
        try:
            error_data = response.json()
            errors = error_data.get("detail", [])
        except Exception:
            errors = []
        raise ValidationError(
            f"Validation error: {response.text}", errors=errors, response=response
        )

    if response.status_code == 429:
        retry_after = response.headers.get("Retry-After")
        retry_after_int = int(retry_after) if retry_after else None
        raise RateLimitError(
            "Rate limit exceeded", retry_after=retry_after_int, response=response
        )

    # Generic API error
    raise APIError(
        f"API error: {response.text}",
        status_code=response.status_code,
        response=response,
    )


def plan_retry(
    err: httpx.RequestError | APIError,
    attempt: int,
    retry_config: RetryConfig,
    logger: Any,
) -> tuple[Exception, float | None]:
    """Decide whether a failed request attempt should be retried.

    Shared by the sync and async retry loops. Converts httpx transport errors
    into SDK exceptions and applies the retry policy.

    Args:
        err: Exception caught from the request attempt
        attempt: Current attempt number (0-based)
        retry_config: Retry configuration
        logger: Logger instance (receives a debug message when retrying)

    Returns:
        Tuple of ``(error, delay)``. When ``delay`` is not None the caller should
        sleep for that many seconds and retry, remembering ``error`` as the last
        exception. When ``delay`` is None the caller must stop retrying: if
        ``error`` is ``err`` it should be re-raised as-is, otherwise ``error``
        should be raised ``from err``.
    """
    error: Exception
    if isinstance(err, httpx.TimeoutException):
        error = RequestTimeoutError(f"Request timed out: {err}")
        reason = "Request timed out"
    elif isinstance(err, httpx.RequestError):
        error = APIConnectionError(f"Connection error: {err}")
        reason = "Connection error"
    elif isinstance(err, (RateLimitError, ValidationError)):
        # Don't retry these (AuthenticationError is not an APIError, so the
        # retry loops never catch it and it propagates untouched)
        return err, None
    elif err.status_code and should_retry(err.status_code, retry_config):
        error = err
        reason = f"Retryable error {err.status_code}"
    else:
        return err, None

    if attempt >= retry_config.max_retries:
        return error, None

    delay = retry_config.get_backoff_delay(attempt)
    logger.debug(f"{reason}, retrying in {delay}s...")
    return error, delay


def make_request_with_retry(
    client: httpx.Client,
    method: str,
    url: str,
    retry_config: RetryConfig,
    logger: Any,
    **kwargs: Any,
) -> httpx.Response:
    """Make HTTP request with retry logic.

    Args:
        client: HTTP client
        method: HTTP method
        url: Request URL
        retry_config: Retry configuration
        logger: Logger instance
        **kwargs: Additional request arguments

    Returns:
        HTTP response

    Raises:
        Various exceptions based on response
    """
    last_exception: Exception | None = None

    for attempt in range(retry_config.max_retries + 1):
        try:
            logger.log_request(method, url, kwargs.get("headers"), kwargs.get("json"))
            start_time = time.time()

            response = client.request(method, url, **kwargs)

            duration = time.time() - start_time
            logger.log_response(response.status_code, None, duration)

            # Handle response (raises on error)
            return handle_response(response)

        except (httpx.RequestError, APIError) as err:
            last_exception, delay = plan_retry(err, attempt, retry_config, logger)
            if delay is None:
                if last_exception is err:
                    raise
                raise last_exception from err
            time.sleep(delay)

    # Should not reach here, but just in case
    if last_exception:
        raise last_exception
    raise APIError("Max retries exceeded")
