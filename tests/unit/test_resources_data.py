"""Unit tests for data resource requests."""

from unittest.mock import AsyncMock, Mock

import pytest

from nostradamus_ioto_sdk.models.enums import StatOperation
from nostradamus_ioto_sdk.resources.data import DataResource

PROJ_ID = "550e8400-e29b-41d4-a716-446655440000"
COLL_ID = "660e8400-e29b-41d4-a716-446655440001"


def _mock_response():
    """Return a mock response with an empty JSON list."""
    response = Mock()
    response.json.return_value = []
    return response


def test_statistics_serializes_stat_operation_value():
    """Test statistics sends the enum value as a plain string."""
    client = Mock()
    client.request.return_value = _mock_response()

    DataResource(client).statistics(
        PROJ_ID,
        COLL_ID,
        StatOperation.AVG,
        "air_temperature_c",
    )

    stat = client.request.call_args.kwargs["params"]["stat"]
    assert stat == "avg"
    assert isinstance(stat, str)
    assert not isinstance(stat, StatOperation)  # enum also equals "avg"


@pytest.mark.asyncio
async def test_astatistics_serializes_stat_operation_value():
    """Test astatistics sends the enum value as a plain string."""
    client = Mock()
    client.request = AsyncMock(return_value=_mock_response())

    await DataResource(client).astatistics(
        PROJ_ID,
        COLL_ID,
        StatOperation.AVG,
        "air_temperature_c",
    )

    stat = client.request.call_args.kwargs["params"]["stat"]
    assert stat == "avg"
    assert isinstance(stat, str)
    assert not isinstance(stat, StatOperation)  # enum also equals "avg"


@pytest.mark.parametrize("nested", [False, True])
def test_get_always_sends_nested(nested):
    """Test data get always sends the nested parameter."""
    client = Mock()
    client.request.return_value.json.return_value = {"data": [], "total_count": 0}

    DataResource(client).get(PROJ_ID, COLL_ID, nested=nested)

    assert client.request.call_args.kwargs["params"]["nested"] is nested


@pytest.mark.asyncio
@pytest.mark.parametrize("nested", [False, True])
async def test_aget_always_sends_nested(nested):
    """Test data aget always sends the nested parameter."""
    response = Mock()
    response.json.return_value = {"data": [], "total_count": 0}
    client = Mock()
    client.request = AsyncMock(return_value=response)

    await DataResource(client).aget(PROJ_ID, COLL_ID, nested=nested)

    assert client.request.call_args.kwargs["params"]["nested"] is nested
