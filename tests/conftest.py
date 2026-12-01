"""Fixtures for the cookiecutter template tests."""

import os
import pathlib
import subprocess
import typing
import venv

import pytest


@pytest.fixture(scope="function")  # noqa: PT003
def temp_venv(tmp_path: pathlib.Path) -> pathlib.Path:
    """Create a temporary isolated virtual environment for tests."""
    environment = tmp_path / "venv"
    venv.create(environment, with_pip=True)
    # Handle Windows environments as an exception that uses Scripts
    # instead of bin
    return environment / ("Scripts" if os.name == "nt" else "bin")


@pytest.fixture(scope="function")  # noqa: PT003
def default_config() -> dict[str, str]:
    """
    Get the minimal default configuration for cutting a cookie in tests.

    This is used if `generate_package` is called without arguments.
    """
    return {
        "github_owner": "test-user",
        "project_short_description": "description",
        "project_name": "Cookiecutter Test",
        "project_slug": "cookiecutter-test",
    }


@pytest.fixture(scope="function")  # noqa: PT003
def default_config_with(default_config: dict[str, str]) -> typing.Callable:
    """Extend or modify the default configuration with one additional value."""

    def _wrapped_with(**kwargs: str) -> dict[str, str]:
        return default_config | kwargs

    return _wrapped_with


def _generate_package(
    config: dict[str, str], path: pathlib.Path
) -> tuple[subprocess.CompletedProcess[str], pathlib.Path]:
    """
    Generate a project from the cookiecutter template.

    Parameters
    ----------
    config
        A dictionary with values for the cookiecutter template,
        as defined in the cookiecutter.json
    path
        Directory to create package in.

    Returns
    -------
    subprocess.CompletedProcess, pathlib.Path
        The result of the cookiecutter command and the path to the generated package.

    """
    args = [f"{key}={val}" for key, val in config.items()]
    cmd = ["cookiecutter", ".", "--no-input", "--output-dir", f"{path}"]
    return subprocess.run(  # noqa: S603
        cmd + args,
        check=False,
        shell=False,
        capture_output=True,
        text=True,
    ), path / config["project_slug"]


@pytest.fixture
def generate_package(
    default_config: dict[str, str], tmp_path: pathlib.Path
) -> typing.Callable:
    """Generate project from cookiecutter template."""

    def _wrapped_with_tmp_path(
        config: dict[str, str] = default_config,
    ) -> tuple[subprocess.CompletedProcess, pathlib.Path]:
        return _generate_package(config, tmp_path)

    return _wrapped_with_tmp_path
