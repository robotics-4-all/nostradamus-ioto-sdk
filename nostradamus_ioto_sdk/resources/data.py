"""Data resource for the Nostradamus IoTO SDK."""

from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from ..exceptions import ValidationError
from ..models.common import DataListResponse, DeleteDataResponse
from ..models.enums import StatOperation
from ._base import BaseResource

if TYPE_CHECKING:
    pass


class DataResource(BaseResource):
    """Data operations for collections."""

    def send(
        self,
        project_id: str | UUID,
        collection_id: str | UUID,
        data: dict[str, Any] | list[dict[str, Any]],
    ) -> None:
        """Send data to collection."""
        project_id_str = self.validate_uuid(project_id)
        collection_id_str = self.validate_uuid(collection_id)
        self.client.request(
            "POST",
            self.build_path(
                "projects",
                project_id_str,
                "collections",
                collection_id_str,
                "send_data",
            ),
            json=data,
        )

    async def asend(
        self,
        project_id: str | UUID,
        collection_id: str | UUID,
        data: dict[str, Any] | list[dict[str, Any]],
    ) -> None:
        """Send data to collection (async)."""
        project_id_str = self.validate_uuid(project_id)
        collection_id_str = self.validate_uuid(collection_id)
        await self.client.request(
            "POST",
            self.build_path(
                "projects",
                project_id_str,
                "collections",
                collection_id_str,
                "send_data",
            ),
            json=data,
        )

    # pylint: disable-next=too-many-arguments,too-many-positional-arguments
    def get(
        self,
        project_id: str | UUID,
        collection_id: str | UUID,
        attributes: list[str] | None = None,
        filters: list[dict[str, Any]] | None = None,
        order_by: str | None = None,
        limit: int | None = None,
        nested: bool = False,
    ) -> DataListResponse:
        """Query data from collection."""
        import json

        project_id_str = self.validate_uuid(project_id)
        collection_id_str = self.validate_uuid(collection_id)

        params: dict[str, Any] = {}
        if attributes:
            params["attributes"] = attributes
        if filters:
            # Filters must be JSON-encoded as string
            params["filters"] = json.dumps(filters)
        if order_by:
            params["order_by"] = order_by
        if limit:
            params["limit"] = limit
        # Always sent: the API defaults to nested=true
        params["nested"] = nested

        response = self.client.request(
            "GET",
            self.build_path(
                "projects", project_id_str, "collections", collection_id_str, "get_data"
            ),
            params=params,
        )
        return self.parse_response(response.json(), DataListResponse)

    # pylint: disable-next=too-many-arguments,too-many-positional-arguments
    async def aget(
        self,
        project_id: str | UUID,
        collection_id: str | UUID,
        attributes: list[str] | None = None,
        filters: list[dict[str, Any]] | None = None,
        order_by: str | None = None,
        limit: int | None = None,
        nested: bool = False,
    ) -> DataListResponse:
        """Query data from collection (async)."""
        import json

        project_id_str = self.validate_uuid(project_id)
        collection_id_str = self.validate_uuid(collection_id)

        params: dict[str, Any] = {}
        if attributes:
            params["attributes"] = attributes
        if filters:
            # Filters must be JSON-encoded as string
            params["filters"] = json.dumps(filters)
        if order_by:
            params["order_by"] = order_by
        if limit:
            params["limit"] = limit
        # Always sent: the API defaults to nested=true
        params["nested"] = nested

        response = await self.client.request(
            "GET",
            self.build_path(
                "projects", project_id_str, "collections", collection_id_str, "get_data"
            ),
            params=params,
        )
        return self.parse_response(response.json(), DataListResponse)

    # pylint: disable-next=too-many-arguments,too-many-positional-arguments
    def statistics(
        self,
        project_id: str | UUID,
        collection_id: str | UUID,
        stat: str | StatOperation,
        attribute: str,
        group_by: str | None = None,
        interval: str | None = None,
        limit: int | None = None,
    ) -> dict[str, Any]:
        """Get statistics/aggregations."""
        project_id_str = self.validate_uuid(project_id)
        collection_id_str = self.validate_uuid(collection_id)

        params: dict[str, Any] = {
            "stat": stat.value if isinstance(stat, StatOperation) else stat,
            "attribute": attribute,
        }
        if group_by:
            params["group_by"] = group_by
        if interval:
            params["interval"] = interval
        if limit:
            params["limit"] = limit

        response = self.client.request(
            "GET",
            self.build_path(
                "projects",
                project_id_str,
                "collections",
                collection_id_str,
                "statistics",
            ),
            params=params,
        )
        return response.json()

    # pylint: disable-next=too-many-arguments,too-many-positional-arguments
    async def astatistics(
        self,
        project_id: str | UUID,
        collection_id: str | UUID,
        stat: str | StatOperation,
        attribute: str,
        group_by: str | None = None,
        interval: str | None = None,
        limit: int | None = None,
    ) -> dict[str, Any]:
        """Get statistics/aggregations (async)."""
        project_id_str = self.validate_uuid(project_id)
        collection_id_str = self.validate_uuid(collection_id)

        params: dict[str, Any] = {
            "stat": stat.value if isinstance(stat, StatOperation) else stat,
            "attribute": attribute,
        }
        if group_by:
            params["group_by"] = group_by
        if interval:
            params["interval"] = interval
        if limit:
            params["limit"] = limit

        response = await self.client.request(
            "GET",
            self.build_path(
                "projects",
                project_id_str,
                "collections",
                collection_id_str,
                "statistics",
            ),
            params=params,
        )
        return response.json()

    def delete(
        self,
        project_id: str | UUID,
        collection_id: str | UUID,
        key: str | None = None,
        timestamp_from: str | datetime | None = None,
        timestamp_to: str | datetime | None = None,
    ) -> DeleteDataResponse:
        """Delete data from collection based on criteria.

        Args:
            project_id: Project UUID
            collection_id: Collection UUID
            key: Specific data key to delete (optional)
            timestamp_from: Start of timestamp range in ISO 8601 format (optional)
            timestamp_to: End of timestamp range in ISO 8601 format (optional)

        Returns:
            Response containing deletion confirmation message

        Note:
            At least one parameter (key, timestamp_from, or timestamp_to) must be provided.
            Can delete by key, timestamp range, or both.
        """
        project_id_str = self.validate_uuid(project_id)
        collection_id_str = self.validate_uuid(collection_id)

        delete_request: dict[str, Any] = {}
        if key:
            delete_request["key"] = key
        if timestamp_from:
            delete_request["timestamp_from"] = (
                timestamp_from.isoformat()
                if isinstance(timestamp_from, datetime)
                else timestamp_from
            )
        if timestamp_to:
            delete_request["timestamp_to"] = (
                timestamp_to.isoformat()
                if isinstance(timestamp_to, datetime)
                else timestamp_to
            )

        if not delete_request:
            raise ValidationError(
                "At least one parameter (key, timestamp_from, or timestamp_to) must be provided"
            )

        response = self.client.request(
            "DELETE",
            self.build_path(
                "projects",
                project_id_str,
                "collections",
                collection_id_str,
                "delete_data",
            ),
            json=delete_request,
        )
        return self.parse_response(response.json(), DeleteDataResponse)

    async def adelete(
        self,
        project_id: str | UUID,
        collection_id: str | UUID,
        key: str | None = None,
        timestamp_from: str | datetime | None = None,
        timestamp_to: str | datetime | None = None,
    ) -> DeleteDataResponse:
        """Delete data from collection based on criteria (async).

        Args:
            project_id: Project UUID
            collection_id: Collection UUID
            key: Specific data key to delete (optional)
            timestamp_from: Start of timestamp range in ISO 8601 format (optional)
            timestamp_to: End of timestamp range in ISO 8601 format (optional)

        Returns:
            Response containing deletion confirmation message

        Note:
            At least one parameter (key, timestamp_from, or timestamp_to) must be provided.
            Can delete by key, timestamp range, or both.
        """
        project_id_str = self.validate_uuid(project_id)
        collection_id_str = self.validate_uuid(collection_id)

        delete_request: dict[str, Any] = {}
        if key:
            delete_request["key"] = key
        if timestamp_from:
            delete_request["timestamp_from"] = (
                timestamp_from.isoformat()
                if isinstance(timestamp_from, datetime)
                else timestamp_from
            )
        if timestamp_to:
            delete_request["timestamp_to"] = (
                timestamp_to.isoformat()
                if isinstance(timestamp_to, datetime)
                else timestamp_to
            )

        if not delete_request:
            raise ValidationError(
                "At least one parameter (key, timestamp_from, or timestamp_to) must be provided"
            )

        response = await self.client.request(
            "DELETE",
            self.build_path(
                "projects",
                project_id_str,
                "collections",
                collection_id_str,
                "delete_data",
            ),
            json=delete_request,
        )
        return self.parse_response(response.json(), DeleteDataResponse)
