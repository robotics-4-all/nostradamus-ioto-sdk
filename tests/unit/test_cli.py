"""Unit tests for CLI module."""

from unittest.mock import patch

import pytest
from click.testing import CliRunner

from nostradamus_ioto_sdk.cli.main import cli
from nostradamus_ioto_sdk.exceptions import (
    AuthenticationError,
    NostradamusError,
    ResourceNotFoundError,
    ValidationError,
)
from nostradamus_ioto_sdk.models import (
    CollectionResponse,
    DataListResponse,
    OrganizationResponse,
    ProjectKeyResponse,
    ProjectResponse,
)

PID = "22345678-1234-5678-1234-567812345678"
CID = "32345678-1234-5678-1234-567812345678"
PATCH_CLIENT = "nostradamus_ioto_sdk.cli._shared.NostradamusClient"


class TestCliRoot:
    """Tests for the root CLI group and global options."""

    @pytest.fixture
    def runner(self):
        """Return a Click test runner."""
        return CliRunner()

    @pytest.fixture
    def mock_org(self):
        """Return a sample organization response."""
        return OrganizationResponse(
            organization_id="12345678-1234-5678-1234-567812345678",
            organization_name="Test Org",
            description="Test description",
            creation_date="2024-01-01T00:00:00Z",
            tags=["iot"],
        )

    def test_version(self, runner):
        """Test that --version prints the CLI version."""
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "version" in result.output.lower()

    def test_verbose(self, runner, mock_org):
        """Test that --verbose enables verbose output."""
        with patch(PATCH_CLIENT) as mock_cls:
            mock_cls.return_value.organizations.get.return_value = mock_org
            result = runner.invoke(cli, ["--verbose", "org", "get", "--api-key", "k"])
            assert result.exit_code == 0
            assert "Verbose" in result.output


class TestCliGetClient:
    """Tests for client construction from CLI configuration."""

    @pytest.fixture
    def runner(self):
        """Return a Click test runner."""
        return CliRunner()

    def test_no_api_key_exits(self, runner, monkeypatch):
        """Test that a missing API key exits with an error."""
        monkeypatch.delenv("NOSTRADAMUS_API_KEY", raising=False)
        result = runner.invoke(cli, ["org", "get"])
        assert result.exit_code == 1
        assert "No API key" in result.output


class TestCliHandleError:
    """Tests for mapping SDK errors to CLI output and exit codes."""

    @pytest.fixture
    def runner(self):
        """Return a Click test runner."""
        return CliRunner()

    @patch(PATCH_CLIENT)
    def test_authentication_error(self, mock_cls, runner):
        """Test that AuthenticationError is reported and exits 1."""
        mock_cls.return_value.organizations.get.side_effect = AuthenticationError(
            "Invalid"
        )
        result = runner.invoke(cli, ["org", "get", "--api-key", "bad"])
        assert result.exit_code == 1
        assert "Authentication Error" in result.output

    @patch(PATCH_CLIENT)
    def test_not_found_error(self, mock_cls, runner):
        """Test that ResourceNotFoundError is reported and exits 1."""
        mock_cls.return_value.projects.get.side_effect = ResourceNotFoundError(
            "Not found"
        )
        result = runner.invoke(cli, ["projects", "get", PID, "--api-key", "k"])
        assert result.exit_code == 1
        assert "Not Found" in result.output

    @patch(PATCH_CLIENT)
    def test_validation_error(self, mock_cls, runner):
        """Test that ValidationError is reported and exits 1."""
        mock_cls.return_value.projects.create.side_effect = ValidationError("Bad input")
        result = runner.invoke(
            cli, ["projects", "create", "--name", "x", "--api-key", "k"]
        )
        assert result.exit_code == 1
        assert "Validation Error" in result.output

    @patch(PATCH_CLIENT)
    def test_generic_nostradamus_error(self, mock_cls, runner):
        """Test that NostradamusError is reported and exits 1."""
        mock_cls.return_value.organizations.get.side_effect = NostradamusError(
            "Something"
        )
        result = runner.invoke(cli, ["org", "get", "--api-key", "k"])
        assert result.exit_code == 1
        assert "API Error" in result.output

    @patch(PATCH_CLIENT)
    def test_unexpected_error(self, mock_cls, runner):
        """Test that unexpected exceptions are reported and exit 1."""
        mock_cls.return_value.organizations.get.side_effect = RuntimeError("Unexpected")
        result = runner.invoke(cli, ["org", "get", "--api-key", "k"])
        assert result.exit_code == 1
        assert "Error" in result.output


class TestCliOrganization:
    """Tests for the ``org`` command group."""

    @pytest.fixture
    def runner(self):
        """Return a Click test runner."""
        return CliRunner()

    @pytest.fixture
    def mock_org(self):
        """Return a sample organization response."""
        return OrganizationResponse(
            organization_id="12345678-1234-5678-1234-567812345678",
            organization_name="Test Org",
            description="Test description",
            creation_date="2024-01-01T00:00:00Z",
            tags=["iot"],
        )

    @patch(PATCH_CLIENT)
    def test_org_get_table(self, mock_cls, runner, mock_org):
        """Test org get with table output."""
        mock_cls.return_value.organizations.get.return_value = mock_org
        result = runner.invoke(cli, ["org", "get", "--api-key", "k"])
        assert result.exit_code == 0
        assert "Test Org" in result.output

    @patch(PATCH_CLIENT)
    def test_org_get_json(self, mock_cls, runner, mock_org):
        """Test org get with JSON output."""
        mock_cls.return_value.organizations.get.return_value = mock_org
        result = runner.invoke(cli, ["org", "get", "--api-key", "k", "-f", "json"])
        assert result.exit_code == 0
        assert "Test Org" in result.output

    @patch(PATCH_CLIENT)
    def test_org_get_compact(self, mock_cls, runner, mock_org):
        """Test org get with compact output."""
        mock_cls.return_value.organizations.get.return_value = mock_org
        result = runner.invoke(cli, ["org", "get", "--api-key", "k", "-f", "compact"])
        assert result.exit_code == 0
        assert "Test Org" in result.output

    @patch(PATCH_CLIENT)
    def test_org_update_with_description(self, mock_cls, runner, mock_org):
        """Test org update with a new description."""
        mock_cls.return_value.organizations.update.return_value = mock_org
        result = runner.invoke(
            cli, ["org", "update", "--api-key", "k", "-d", "New desc"]
        )
        assert result.exit_code == 0
        assert "Updated" in result.output

    @patch(PATCH_CLIENT)
    def test_org_update_no_params(self, _mock_cls, runner):
        """Test org update with no fields reports no updates."""
        result = runner.invoke(cli, ["org", "update", "--api-key", "k"])
        assert result.exit_code == 0
        assert "No updates" in result.output


class TestCliProjects:
    """Tests for the ``projects`` command group."""

    @pytest.fixture
    def runner(self):
        """Return a Click test runner."""
        return CliRunner()

    @pytest.fixture
    def mock_project(self):
        """Return a sample project response."""
        return ProjectResponse(
            organization_id="12345678-1234-5678-1234-567812345678",
            project_id="22345678-1234-5678-1234-567812345678",
            organization_name="Test Org",
            project_name="Test Project",
            description="Test description",
            tags=["iot"],
            creation_date="2024-01-01T00:00:00Z",
        )

    @patch(PATCH_CLIENT)
    def test_projects_list_table(self, mock_cls, runner, mock_project):
        """Test projects list with table output."""
        mock_cls.return_value.projects.list.return_value = [mock_project]
        result = runner.invoke(cli, ["projects", "list", "--api-key", "k"])
        assert result.exit_code == 0
        assert "Test Project" in result.output

    @patch(PATCH_CLIENT)
    def test_projects_list_json(self, mock_cls, runner, mock_project):
        """Test projects list with JSON output."""
        mock_cls.return_value.projects.list.return_value = [mock_project]
        result = runner.invoke(
            cli, ["projects", "list", "--api-key", "k", "-f", "json"]
        )
        assert result.exit_code == 0
        assert "Test Project" in result.output

    @patch(PATCH_CLIENT)
    def test_projects_list_compact(self, mock_cls, runner, mock_project):
        """Test projects list with compact output."""
        mock_cls.return_value.projects.list.return_value = [mock_project]
        result = runner.invoke(
            cli, ["projects", "list", "--api-key", "k", "-f", "compact"]
        )
        assert result.exit_code == 0
        assert "Test Project" in result.output

    @patch(PATCH_CLIENT)
    def test_projects_list_empty(self, mock_cls, runner):
        """Test projects list with no projects."""
        mock_cls.return_value.projects.list.return_value = []
        result = runner.invoke(cli, ["projects", "list", "--api-key", "k"])
        assert result.exit_code == 0
        assert "No projects found" in result.output

    @patch(PATCH_CLIENT)
    def test_projects_list_with_limit(self, mock_cls, runner, mock_project):
        """Test projects list honours --limit."""
        mock_cls.return_value.projects.list.return_value = [mock_project, mock_project]
        result = runner.invoke(cli, ["projects", "list", "--api-key", "k", "-n", "1"])
        assert result.exit_code == 0

    @patch(PATCH_CLIENT)
    def test_projects_get_table(self, mock_cls, runner, mock_project):
        """Test projects get with table output."""
        mock_cls.return_value.projects.get.return_value = mock_project
        result = runner.invoke(cli, ["projects", "get", PID, "--api-key", "k"])
        assert result.exit_code == 0
        assert "Test Project" in result.output

    @patch(PATCH_CLIENT)
    def test_projects_get_json(self, mock_cls, runner, mock_project):
        """Test projects get with JSON output."""
        mock_cls.return_value.projects.get.return_value = mock_project
        result = runner.invoke(
            cli, ["projects", "get", PID, "--api-key", "k", "-f", "json"]
        )
        assert result.exit_code == 0

    @patch(PATCH_CLIENT)
    def test_projects_get_compact(self, mock_cls, runner, mock_project):
        """Test projects get with compact output."""
        mock_cls.return_value.projects.get.return_value = mock_project
        result = runner.invoke(
            cli, ["projects", "get", PID, "--api-key", "k", "-f", "compact"]
        )
        assert result.exit_code == 0
        assert "Test Project" in result.output

    @patch(PATCH_CLIENT)
    def test_projects_create(self, mock_cls, runner, mock_project):
        """Test projects create."""
        mock_cls.return_value.projects.create.return_value = mock_project
        result = runner.invoke(
            cli, ["projects", "create", "--name", "P", "--api-key", "k"]
        )
        assert result.exit_code == 0
        assert "created" in result.output.lower()

    @patch(PATCH_CLIENT)
    def test_projects_update_with_description(self, mock_cls, runner, mock_project):
        """Test projects update with a new description."""
        mock_cls.return_value.projects.update.return_value = mock_project
        result = runner.invoke(
            cli, ["projects", "update", PID, "--api-key", "k", "-d", "New"]
        )
        assert result.exit_code == 0
        assert "Updated" in result.output

    @patch(PATCH_CLIENT)
    def test_projects_update_no_params(self, _mock_cls, runner):
        """Test projects update with no fields reports no updates."""
        result = runner.invoke(cli, ["projects", "update", PID, "--api-key", "k"])
        assert result.exit_code == 0
        assert "No updates" in result.output

    @patch(PATCH_CLIENT)
    def test_projects_delete_confirmed(self, mock_cls, runner):
        """Test projects delete with -y skips the prompt."""
        mock_cls.return_value.projects.delete.return_value = None
        result = runner.invoke(cli, ["projects", "delete", PID, "--api-key", "k", "-y"])
        assert result.exit_code == 0
        assert "Deleted" in result.output

    @patch(PATCH_CLIENT)
    def test_projects_delete_cancelled(self, _mock_cls, runner):
        """Test projects delete is cancelled when declined."""
        result = runner.invoke(
            cli, ["projects", "delete", PID, "--api-key", "k"], input="n\n"
        )
        assert result.exit_code == 0
        assert "Cancelled" in result.output


class TestCliCollections:
    """Tests for the ``collections`` command group."""

    @pytest.fixture
    def runner(self):
        """Return a Click test runner."""
        return CliRunner()

    @pytest.fixture
    def mock_collection(self):
        """Return a sample collection response."""
        return CollectionResponse(
            collection_name="Test Collection",
            collection_id="32345678-1234-5678-1234-567812345678",
            project_id="22345678-1234-5678-1234-567812345678",
            project_name="Test Project",
            organization_id="12345678-1234-5678-1234-567812345678",
            organization_name="Test Org",
            description="Test description",
            tags=["iot"],
            creation_date="2024-01-01T00:00:00Z",
            collection_schema={"type": "timeseries"},
        )

    @patch(PATCH_CLIENT)
    def test_collections_list_table(self, mock_cls, runner, mock_collection):
        """Test collections list with table output."""
        mock_cls.return_value.collections.list.return_value = [mock_collection]
        result = runner.invoke(
            cli, ["collections", "list", "-p", PID, "--api-key", "k"]
        )
        assert result.exit_code == 0
        assert "Test Collection" in result.output

    @patch(PATCH_CLIENT)
    def test_collections_list_json(self, mock_cls, runner, mock_collection):
        """Test collections list with JSON output."""
        mock_cls.return_value.collections.list.return_value = [mock_collection]
        result = runner.invoke(
            cli, ["collections", "list", "-p", PID, "--api-key", "k", "-f", "json"]
        )
        assert result.exit_code == 0

    @patch(PATCH_CLIENT)
    def test_collections_list_compact(self, mock_cls, runner, mock_collection):
        """Test collections list with compact output."""
        mock_cls.return_value.collections.list.return_value = [mock_collection]
        result = runner.invoke(
            cli, ["collections", "list", "-p", PID, "--api-key", "k", "-f", "compact"]
        )
        assert result.exit_code == 0
        assert "Test Collection" in result.output

    @patch(PATCH_CLIENT)
    def test_collections_list_empty(self, mock_cls, runner):
        """Test collections list with no collections."""
        mock_cls.return_value.collections.list.return_value = []
        result = runner.invoke(
            cli, ["collections", "list", "-p", PID, "--api-key", "k"]
        )
        assert result.exit_code == 0
        assert "No collections found" in result.output

    @patch(PATCH_CLIENT)
    def test_collections_list_with_limit(self, mock_cls, runner, mock_collection):
        """Test collections list honours --limit."""
        mock_cls.return_value.collections.list.return_value = [
            mock_collection,
            mock_collection,
        ]
        result = runner.invoke(
            cli, ["collections", "list", "-p", PID, "--api-key", "k", "-n", "1"]
        )
        assert result.exit_code == 0

    @patch(PATCH_CLIENT)
    def test_collections_get_table(self, mock_cls, runner, mock_collection):
        """Test collections get with table output."""
        mock_cls.return_value.collections.get.return_value = mock_collection
        result = runner.invoke(
            cli, ["collections", "get", CID, "-p", PID, "--api-key", "k"]
        )
        assert result.exit_code == 0
        assert "Test Collection" in result.output

    @patch(PATCH_CLIENT)
    def test_collections_get_json(self, mock_cls, runner, mock_collection):
        """Test collections get with JSON output."""
        mock_cls.return_value.collections.get.return_value = mock_collection
        result = runner.invoke(
            cli, ["collections", "get", CID, "-p", PID, "--api-key", "k", "-f", "json"]
        )
        assert result.exit_code == 0

    @patch(PATCH_CLIENT)
    def test_collections_get_compact(self, mock_cls, runner, mock_collection):
        """Test collections get with compact output."""
        mock_cls.return_value.collections.get.return_value = mock_collection
        result = runner.invoke(
            cli,
            ["collections", "get", CID, "-p", PID, "--api-key", "k", "-f", "compact"],
        )
        assert result.exit_code == 0
        assert "Test Collection" in result.output

    @patch(PATCH_CLIENT)
    def test_collections_create(self, mock_cls, runner, mock_collection):
        """Test collections create with a JSON schema."""
        mock_cls.return_value.collections.create.return_value = mock_collection
        result = runner.invoke(
            cli,
            [
                "collections",
                "create",
                "-p",
                PID,
                "-n",
                "C",
                "-d",
                "D",
                "-s",
                '{"type": "ts"}',
                "--api-key",
                "k",
            ],
        )
        assert result.exit_code == 0
        assert "created" in result.output.lower()

    @patch(PATCH_CLIENT)
    def test_collections_create_invalid_json(self, _mock_cls, runner):
        """Test collections create rejects invalid JSON."""
        result = runner.invoke(
            cli,
            [
                "collections",
                "create",
                "-p",
                PID,
                "-n",
                "C",
                "-d",
                "D",
                "-s",
                "not-json",
                "--api-key",
                "k",
            ],
        )
        assert result.exit_code == 1
        assert "Invalid JSON" in result.output

    @patch(PATCH_CLIENT)
    def test_collections_delete_confirmed(self, mock_cls, runner):
        """Test collections delete with -y skips the prompt."""
        mock_cls.return_value.collections.delete.return_value = None
        result = runner.invoke(
            cli, ["collections", "delete", CID, "-p", PID, "--api-key", "k", "-y"]
        )
        assert result.exit_code == 0
        assert "Deleted" in result.output

    @patch(PATCH_CLIENT)
    def test_collections_delete_cancelled(self, _mock_cls, runner):
        """Test collections delete is cancelled when declined."""
        result = runner.invoke(
            cli,
            ["collections", "delete", CID, "-p", PID, "--api-key", "k"],
            input="n\n",
        )
        assert result.exit_code == 0
        assert "Cancelled" in result.output


class TestCliData:
    """Tests for the ``data`` command group."""

    @pytest.fixture
    def runner(self):
        """Return a Click test runner."""
        return CliRunner()

    @patch(PATCH_CLIENT)
    def test_data_send(self, mock_cls, runner):
        """Test data send with a list of records."""
        mock_cls.return_value.data.send.return_value = None
        result = runner.invoke(
            cli,
            [
                "data",
                "send",
                "-p",
                PID,
                "-c",
                CID,
                "-d",
                '[{"value": 25.5}]',
                "--api-key",
                "k",
            ],
        )
        assert result.exit_code == 0
        assert "Sent" in result.output

    @patch(PATCH_CLIENT)
    def test_data_send_single_object(self, mock_cls, runner):
        """Test data send with a single JSON object."""
        mock_cls.return_value.data.send.return_value = None
        result = runner.invoke(
            cli,
            [
                "data",
                "send",
                "-p",
                PID,
                "-c",
                CID,
                "-d",
                '{"value": 25.5}',
                "--api-key",
                "k",
            ],
        )
        assert result.exit_code == 0
        assert "Sent 1 data point" in result.output

    @patch(PATCH_CLIENT)
    def test_data_send_invalid_json(self, _mock_cls, runner):
        """Test data send rejects invalid JSON."""
        result = runner.invoke(
            cli,
            [
                "data",
                "send",
                "-p",
                PID,
                "-c",
                CID,
                "-d",
                "not-json",
                "--api-key",
                "k",
            ],
        )
        assert result.exit_code == 1
        assert "Invalid JSON" in result.output

    @patch(PATCH_CLIENT)
    def test_data_get_json(self, mock_cls, runner):
        """Test data get with JSON output."""
        mock_cls.return_value.data.get.return_value = DataListResponse(
            data=[{"value": 25.5}], total_count=1
        )
        result = runner.invoke(
            cli,
            ["data", "get", "-p", PID, "-c", CID, "--api-key", "k", "-f", "json"],
        )
        assert result.exit_code == 0

    @patch(PATCH_CLIENT)
    def test_data_get_table(self, mock_cls, runner):
        """Test data get with table output."""
        mock_cls.return_value.data.get.return_value = DataListResponse(
            data=[{"value": 25.5}], total_count=1
        )
        result = runner.invoke(
            cli, ["data", "get", "-p", PID, "-c", CID, "--api-key", "k"]
        )
        assert result.exit_code == 0
        assert "Records" in result.output

    @patch(PATCH_CLIENT)
    def test_data_get_empty(self, mock_cls, runner):
        """Test data get with no records."""
        mock_cls.return_value.data.get.return_value = DataListResponse(
            data=[], total_count=0
        )
        result = runner.invoke(
            cli, ["data", "get", "-p", PID, "-c", CID, "--api-key", "k"]
        )
        assert result.exit_code == 0
        assert "Records" in result.output


class TestCliKeys:
    """Tests for the ``keys`` command group."""

    @pytest.fixture
    def runner(self):
        """Return a Click test runner."""
        return CliRunner()

    @pytest.fixture
    def mock_key(self):
        """Return a sample project key response."""
        return ProjectKeyResponse(
            api_key="test-api-key-12345",
            project_id="22345678-1234-5678-1234-567812345678",
            key_type="read",
            created_at="2024-01-01T00:00:00Z",
        )

    @patch(PATCH_CLIENT)
    def test_keys_list_table(self, mock_cls, runner, mock_key):
        """Test keys list with table output."""
        mock_cls.return_value.project_keys.list.return_value = [mock_key]
        result = runner.invoke(cli, ["keys", "list", "-p", PID, "--api-key", "k"])
        assert result.exit_code == 0
        assert "test-api-key" in result.output

    @patch(PATCH_CLIENT)
    def test_keys_list_json(self, mock_cls, runner, mock_key):
        """Test keys list with JSON output."""
        mock_cls.return_value.project_keys.list.return_value = [mock_key]
        result = runner.invoke(
            cli, ["keys", "list", "-p", PID, "--api-key", "k", "-f", "json"]
        )
        assert result.exit_code == 0

    @patch(PATCH_CLIENT)
    def test_keys_list_compact(self, mock_cls, runner, mock_key):
        """Test keys list with compact output."""
        mock_cls.return_value.project_keys.list.return_value = [mock_key]
        result = runner.invoke(
            cli, ["keys", "list", "-p", PID, "--api-key", "k", "-f", "compact"]
        )
        assert result.exit_code == 0
        assert "read" in result.output

    @patch(PATCH_CLIENT)
    def test_keys_list_empty(self, mock_cls, runner):
        """Test keys list with no keys."""
        mock_cls.return_value.project_keys.list.return_value = []
        result = runner.invoke(cli, ["keys", "list", "-p", PID, "--api-key", "k"])
        assert result.exit_code == 0
        assert "No API keys found" in result.output

    @patch(PATCH_CLIENT)
    def test_keys_create(self, mock_cls, runner, mock_key):
        """Test keys create."""
        mock_cls.return_value.project_keys.create.return_value = mock_key
        result = runner.invoke(
            cli, ["keys", "create", "-p", PID, "-t", "read", "--api-key", "k"]
        )
        assert result.exit_code == 0
        assert "created" in result.output.lower()

    @patch(PATCH_CLIENT)
    def test_keys_delete_confirmed(self, mock_cls, runner):
        """Test keys delete with -y skips the prompt."""
        mock_cls.return_value.project_keys.delete.return_value = None
        result = runner.invoke(
            cli,
            ["keys", "delete", "key-to-del", "-p", PID, "--api-key", "k", "-y"],
        )
        assert result.exit_code == 0
        assert "Deleted" in result.output

    @patch(PATCH_CLIENT)
    def test_keys_delete_cancelled(self, _mock_cls, runner):
        """Test keys delete is cancelled when declined."""
        result = runner.invoke(
            cli,
            ["keys", "delete", "key-to-del", "-p", PID, "--api-key", "k"],
            input="n\n",
        )
        assert result.exit_code == 0
        assert "Cancelled" in result.output
