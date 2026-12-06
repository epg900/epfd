"""Jinja2 environment used by Django's Jinja2 template backend."""
from django.conf import settings
from jinja2 import Environment, Undefined


def url_for(name, **params):
    """Tiny stand-in for Starlette's ``url_for`` so templates written for the
    FastAPI version (``url_for('static', path='style.css')``) keep working."""
    if name == "static":
        rel = params.get("path") or params.get("filename") or ""
        return settings.STATIC_URL + str(rel).lstrip("/")
    raise ValueError(f"url_for() only supports 'static' (got {name!r})")


def environment(**options):
    # Django switches to DebugUndefined when DEBUG=True, which prints unknown
    # variables literally (e.g. "{{ request['website'] }}"). The original
    # template relies on unknown values rendering as an empty string (that is
    # how Starlette/Jinja2 behaves), so always use the plain Undefined.
    options["undefined"] = Undefined
    env = Environment(**options)
    env.globals.update(url_for=url_for)
    return env
