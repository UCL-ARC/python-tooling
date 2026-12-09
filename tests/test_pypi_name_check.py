"""Checks the PyPI package-name-availability pre-generation hook."""

import importlib.util
import pathlib
import typing
from types import ModuleType

import pytest


@pytest.fixture
def hook() -> ModuleType:
    """Import hooks/pre_gen_project.py directly, bypassing cookiecutter."""
    hook_path = pathlib.Path(__file__).parent.parent / "hooks" / "pre_gen_project.py"
    spec = importlib.util.spec_from_file_location("pre_gen_project", hook_path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_is_name_taken_true_when_pypi_returns_200(
    hook: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A 200 response from PyPI means the name is already registered."""

    class FakeResponse:
        status = 200

        def __enter__(self) -> typing.Self:
            return self

        def __exit__(self, *args: object) -> None:
            return None

    monkeypatch.setattr(
        hook.urllib.request,
        "urlopen",
        lambda *a, **k: FakeResponse(),  # noqa: ARG005
    )
    assert hook.is_name_taken_on_pypi("requests") is True


def test_is_name_taken_false_on_404(
    hook: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A 404 response from PyPI means the name looks available."""

    def raise_404(*_args: object, **_kwargs: object) -> None:
        raise hook.urllib.error.HTTPError(
            url="x",
            code=404,
            msg="Not Found",
            hdrs=None,
            fp=None,  # type: ignore[arg-type]
        )

    monkeypatch.setattr(hook.urllib.request, "urlopen", raise_404)
    assert hook.is_name_taken_on_pypi("some-definitely-free-name") is False


def test_is_name_taken_none_when_unreachable(
    hook: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Network failures must not raise.

    The check is advisory only, so if PyPI cannot be reached (no internet,
    DNS failure, timeout, ...) the function reports "unknown" rather than
    raising, so project generation is never blocked.
    """

    def raise_url_error(*_args: object, **_kwargs: object) -> None:
        msg = "simulated network failure"
        raise hook.urllib.error.URLError(msg)

    monkeypatch.setattr(hook.urllib.request, "urlopen", raise_url_error)
    assert hook.is_name_taken_on_pypi("whatever") is None


def test_main_warns_but_always_succeeds_when_name_taken(
    hook: ModuleType, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """main() prints a warning for a taken name but never fails generation."""
    monkeypatch.setattr(hook, "is_name_taken_on_pypi", lambda *_a, **_k: True)
    assert hook.main("requests") == hook.EXIT_SUCCESS
    assert "already exists on PyPI" in capsys.readouterr().out


def test_main_silent_when_name_available(
    hook: ModuleType, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """main() prints nothing when the name is available."""
    monkeypatch.setattr(hook, "is_name_taken_on_pypi", lambda *_a, **_k: False)
    assert hook.main("some-free-name") == hook.EXIT_SUCCESS
    assert capsys.readouterr().out == ""


def test_main_notes_unknown_status_when_unreachable(
    hook: ModuleType, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """main() tells the user the check was skipped when PyPI can't be reached."""
    monkeypatch.setattr(hook, "is_name_taken_on_pypi", lambda *_a, **_k: None)
    assert hook.main("whatever") == hook.EXIT_SUCCESS
    assert "Could not check PyPI" in capsys.readouterr().out


def test_cookiecutter_warns_for_a_known_taken_name(
    hook: ModuleType,
    default_config_with: typing.Callable,
    generate_package: typing.Callable,
) -> None:
    """
    End-to-end: generating a project named after a popular PyPI package warns.

    This exercises the real hook as cookiecutter runs it (including the
    Jinja substitution of ``{{ cookiecutter.project_slug }}``), using the
    well-established ``requests`` distribution name as one guaranteed to
    be taken.

    This is skipped, rather than failed, if PyPI cannot be reached from
    this environment: the hook explicitly supports PyPI being
    unavailable (see the unit tests above, which cover that path without
    a real network call), and a CI runner without network access should
    not see this as a broken build.
    """
    if hook.is_name_taken_on_pypi("requests") is None:
        pytest.skip("PyPI is not reachable from this environment")

    config = default_config_with(
        initialise_git_repository="False", project_slug="requests"
    )
    result, _test_project_dir = generate_package(config=config)

    assert result.returncode == 0, result.stderr
    assert "already exists on PyPI" in result.stdout