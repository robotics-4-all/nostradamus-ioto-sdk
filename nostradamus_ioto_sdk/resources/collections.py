"""Collections resource for the Nostradamus IoTO SDK."""

import builtins
import re
from typing import TYPE_CHECKING, Any
from uuid import UUID

from ..exceptions import APIError
from ..models.collection import (
    CollectionCreateRequest,
    CollectionResponse,
    CollectionUpdateRequest,
)
from ._base import BaseResource

if TYPE_CHECKING:
    pass


_UUID_RE = re.compile(
    r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.IGNORECASE
)


def _extract_collection_id(response_data: dict[str, Any]) -> str:
    """Extract the new collection ID from a create-collection response.

    Raises:
        APIError: If no collection ID can be found in the response.
    """
    collection_id = (
        response_data.get("collection_id")
        or response_data.get("id")
        or response_data.get("collectionId")
    )

    # If no direct ID field, try to extract from message: "...with ID <uuid>"
    if not collection_id and "message" in response_data:
        match = _UUID_RE.search(response_data["message"])
        if match:
            collection_id = match.group(0)

    if not collection_id:
        raise APIError(
            f"Create response missing collection ID. Response: {response_data}"
        )
    return collection_id


class CollectionsResource(BaseResource):
    """Collection management operations."""

    def list(self, project_id: str | UUID) -> list[CollectionResponse]:
        """List all collections in a project."""
        project_id_str = self.validate_uuid(project_id)
        response = self.client.request(
            "GET", self.build_path("projects", project_id_str, "collections")
        )
        return self.parse_list_response(response.json(), CollectionResponse)

    async def alist(self, project_id: str | UUID) -> builtins.list[CollectionResponse]:
        """List all collections in a project (async)."""
        project_id_str = self.validate_uuid(project_id)
        response = await self.client.request(
            "GET", self.build_path("projects", project_id_str, "collections")
        )
        return self.parse_list_response(response.json(), CollectionResponse)

    def get(
        self,
        project_id: str | UUID,
        collection_id: str | UUID,
    ) -> CollectionResponse:
        """Get collection by ID."""
        project_id_str = self.validate_uuid(project_id)
        collection_id_str = self.validate_uuid(collection_id)
        response = self.client.request(
            "GET",
            self.build_path(
                "projects", project_id_str, "collections", collection_id_str
            ),
        )
        return self.parse_response(response.json(), CollectionResponse)

    async def aget(
        self,
        project_id: str | UUID,
        collection_id: str | UUID,
    ) -> CollectionResponse:
        """Get collection by ID (async)."""
        project_id_str = self.validate_uuid(project_id)
        collection_id_str = self.validate_uuid(collection_id)
        response = await self.client.request(
            "GET",
            self.build_path(
                "projects", project_id_str, "collections", collection_id_str
            ),
        )
        return self.parse_response(response.json(), CollectionResponse)

    def create(
        self,
        project_id: str | UUID,
        name: str,
        description: str,
        collection_schema: dict[str, Any],
        tags: builtins.list[str] | None = None,
    ) -> CollectionResponse:
        """Create a new collection."""
        project_id_str = self.validate_uuid(project_id)
        request_data = CollectionCreateRequest(
            name=name,
            description=description,
            tags=tags or [],
            collection_schema=collection_schema,
        )
        response = self.client.request(
            "POST",
            self.build_path("projects", project_id_str, "collections"),
            json=request_data.model_dump(),
        )

        # Parse the response - could be the full object or just an ID
        response_data = response.json()

        # Check if the response is already a full CollectionResponse
        if "collection_name" in response_data:
            # API returned full object
            return self.parse_response(response_data, CollectionResponse)

        collection_id = _extract_collection_id(response_data)

        # Fetch full collection details
        return self.get(project_id, collection_id)

    async def acreate(
        self,
        project_id: str | UUID,
        name: str,
        description: str,
        collection_schema: dict[str, Any],
        tags: builtins.list[str] | None = None,
    ) -> CollectionResponse:
        """Create a new collection (async)."""
        project_id_str = self.validate_uuid(project_id)
        request_data = CollectionCreateRequest(
            name=name,
            description=description,
            tags=tags or [],
            collection_schema=collection_schema,
        )
        response = await self.client.request(
            "POST",
            self.build_path("projects", project_id_str, "collections"),
            json=request_data.model_dump(),
        )

        # Parse the response - could be the full object or just an ID
        response_data = response.json()

        # Check if the response is already a full CollectionResponse
        if "collection_name" in response_data:
            # API returned full object
            return self.parse_response(response_data, CollectionResponse)

        collection_id = _extract_collection_id(response_data)

        # Fetch full collection details
        return await self.aget(project_id, collection_id)

    def update(
        self,
        project_id: str | UUID,
        collection_id: str | UUID,
        description: str | None = None,
        tags: builtins.list[str] | None = None,
    ) -> CollectionResponse:
        """Update collection."""
        project_id_str = self.validate_uuid(project_id)
        collection_id_str = self.validate_uuid(collection_id)
        request_data = CollectionUpdateRequest(description=description, tags=tags)
        self.client.request(
            "PUT",
            self.build_path(
                "projects", project_id_str, "collections", collection_id_str
            ),
            json=request_data.model_dump(exclude_none=True),
        )
        # The API returns {"message": ...}, not the updated object —
        # refetch so callers get the CollectionResponse this method promises.
        return self.get(project_id_str, collection_id_str)

    async def aupdate(
        self,
        project_id: str | UUID,
        collection_id: str | UUID,
        description: str | None = None,
        tags: builtins.list[str] | None = None,
    ) -> CollectionResponse:
        """Update collection (async)."""
        project_id_str = self.validate_uuid(project_id)
        collection_id_str = self.validate_uuid(collection_id)
        request_data = CollectionUpdateRequest(description=description, tags=tags)
        await self.client.request(
            "PUT",
            self.build_path(
                "projects", project_id_str, "collections", collection_id_str
            ),
            json=request_data.model_dump(exclude_none=True),
        )
        # The API returns {"message": ...}, not the updated object —
        # refetch so callers get the CollectionResponse this method promises.
        return await self.aget(project_id_str, collection_id_str)

    def delete(
        self,
        project_id: str | UUID,
        collection_id: str | UUID,
    ) -> None:
        """Delete collection."""
        project_id_str = self.validate_uuid(project_id)
        collection_id_str = self.validate_uuid(collection_id)
        self.client.request(
            "DELETE",
            self.build_path(
                "projects", project_id_str, "collections", collection_id_str
            ),
        )

    async def adelete(
        self,
        project_id: str | UUID,
        collection_id: str | UUID,
    ) -> None:
        """Delete collection (async)."""
        project_id_str = self.validate_uuid(project_id)
        collection_id_str = self.validate_uuid(collection_id)
        await self.client.request(
            "DELETE",
            self.build_path(
                "projects", project_id_str, "collections", collection_id_str
            ),
        )
