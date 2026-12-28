from nox import Session, session


def install_locked(sess: Session) -> None:
    """Install the project and its dev dependencies at the versions pinned in uv.lock.

    Fails if uv.lock is out of date with pyproject.toml.

    Args:
        sess: nox session to install into
    """
    sess.run_install(
        "uv",
        "sync",
        "--locked",
        f"--python={sess.virtualenv.location}",
        env={"UV_PROJECT_ENVIRONMENT": sess.virtualenv.location},
    )


@session(python=["3.10", "3.11", "3.12", "3.13", "3.14"], venv_backend="uv")
def tests(sess):
    # install runtime + dev deps
    install_locked(sess)
    sess.run("pytest", "--cov=secretsanta", "--cov-report", "xml", "--cov-report", "term-missing")


@session(venv_backend="uv")
def lint(sess):
    install_locked(sess)
    sess.run("ruff", "check")
    sess.run("ruff", "format", "--check")


@session(venv_backend="uv", default=False)
def lint_critical(sess):
    install_locked(sess)
    # stop the build if there are Python syntax errors or undefined names
    sess.run(
        "ruff",
        "check",
        ".",
        "--select=E9,F63,F7,F82",
        "--statistics",
    )


@session(venv_backend="uv", default=False)
def lint_style(sess):
    install_locked(sess)
    sess.run("ruff", "check", "--exit-zero", "--statistics")


@session(venv_backend="uv")
def typecheck(sess):
    install_locked(sess)
    sess.run("mypy", "--strict", ".")


@session(venv_backend="uv")
def docs(sess):
    install_locked(sess)
    sess.run("sphinx-build", "docs/source", "docs/build/html")


@session(venv_backend="uv")
def doctest(sess):
    install_locked(sess)
    sess.run("sphinx-build", "-b", "doctest", "docs/source", "docs/build/doctest")
