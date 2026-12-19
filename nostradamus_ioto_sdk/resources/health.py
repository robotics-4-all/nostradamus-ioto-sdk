"""Health resource for the Nostradamus IoTO SDK."""

from ..models.common import HealthResponse, ReadyResponse
from ._base import BaseResource


class HealthResource(BaseResource):
    """Health and readiness checks for the Nostradamus IoTO API."""

    def health(self) -> HealthResponse:
        """Check API liveness.

        Returns:
            The ``/health`` response.
        """
        response = self.client.request("GET", "/health")
        return self.parse_response(response.json(), HealthResponse)

    async def ahealth(self) -> HealthResponse:
        """Check API liveness (async).

        Returns:
            The ``/health`` response.
        """
        response = await self.client.request("GET", "/health")
        return self.parse_response(response.json(), HealthResponse)

    def ready(self) -> ReadyResponse:
        """Check API readiness.

        Returns:
            The ``/ready`` response.
        """
        response = self.client.request("GET", "/ready")
        return self.parse_response(response.json(), ReadyResponse)

    async def aready(self) -> ReadyResponse:
        """Check API readiness (async).

        Returns:
            The ``/ready`` response.
        """
        response = await self.client.request("GET", "/ready")
        return self.parse_response(response.json(), ReadyResponse)
