"""Pre project generation hook."""

import sys
import urllib.error
import urllib.request
from http import HTTPStatus

EXIT_SUCCESS = 0
_PYPI_JSON_URL = "https://pypi.org/pypi/{distribution_name}/json"
_TIMEOUT_SECONDS = 3.0


def is_name_taken_on_pypi(
    distribution_name: str,
    timeout: float = _TIMEOUT_SECONDS,
) -> bool | None:
    """
    Check whether a distribution name is already registered on PyPI.

    Args:
        distribution_name: The PyPI distribution name to look up (this is
            the published package name, i.e. the ``name`` field in
            ``pyproject.toml``, which comes from ``project_slug`` for
            this template, not the importable ``package_name``).
        timeout: How long to wait for a response, in seconds.

    Returns:
        True if a project with this name exists on PyPI, False if the
        name looks available, or None if this could not be determined
        (for example, there is no internet connection).

    """
    url = _PYPI_JSON_URL.format(distribution_name=distribution_name)
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:  # noqa: S310
            return response.status == HTTPStatus.OK
    except urllib.error.HTTPError as error:
        if error.code == HTTPStatus.NOT_FOUND:
            return False
        return None
    except (urllib.error.URLError, TimeoutError, OSError):
        return None


def main(distribution_name: str) -> int:
    """
    Warn if the chosen distribution name is already taken on PyPI.

    Args:
        distribution_name: The PyPI distribution name chosen for the new
            project (``project_slug`` for this template).

    Returns:
        Always exit success: this check is advisory only and must never
        block project generation, since PyPI may be unreachable, or the
        name may be intentionally reused (for example, regenerating an
        existing project).

    """
    taken = is_name_taken_on_pypi(distribution_name)
    if taken:
        print(
            f"\nWarning: a package named '{distribution_name}' already "
            f"exists on PyPI (https://pypi.org/project/{distribution_name}/)."
            "\nYou can still continue, but you may want to choose a "
            "different project_slug before publishing.\n",
        )
    elif taken is None:
        print(
            f"\nCould not check PyPI for '{distribution_name}' (no "
            "internet connection?). Skipping the package name "
            "availability check.\n",
        )
    return EXIT_SUCCESS


if __name__ == "__main__":
    sys.exit(main("{{ cookiecutter.project_slug }}"))