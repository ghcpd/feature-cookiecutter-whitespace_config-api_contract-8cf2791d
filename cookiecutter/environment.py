"""Jinja2 environment and extensions loading."""

from __future__ import annotations

import logging
from typing import Any

from jinja2 import Environment, StrictUndefined

from cookiecutter.exceptions import UnknownExtension

logger = logging.getLogger(__name__)

DEFAULT_EXTENSIONS = [
    'cookiecutter.extensions.JsonifyExtension',
    'cookiecutter.extensions.RandomStringExtension',
    'cookiecutter.extensions.SlugifyExtension',
    'cookiecutter.extensions.TimeExtension',
    'cookiecutter.extensions.UUIDExtension',
]


class ExtensionLoaderMixin:
    """Mixin providing sane loading of extensions specified in a given context.

    The context is being extracted from the keyword arguments before calling
    the next parent class in line of the child.
    """

    def __init__(self, *, context: dict[str, Any] | None = None, **kwargs: Any) -> None:
        """Initialize the Jinja2 Environment object while loading extensions.

        Does the following:

        1. Establishes default_extensions (currently just a Time feature)
        2. Reads extensions set in the cookiecutter.json _extensions key.
        3. Reads _disable_extensions to filter out unwanted default extensions.
        4. Deduplicates extension list while preserving order.
        5. Attempts to load the extensions. Provides useful error if fails.
        """
        context = context or {}

        user_extensions = self._read_extensions(context)
        disabled = self._get_disabled_extensions(context)

        # Combine defaults with user extensions and filter disabled ones
        all_extensions = DEFAULT_EXTENSIONS + user_extensions
        extensions = [ext for ext in all_extensions if ext not in disabled]

        # Deduplicate while preserving order
        seen: set[str] = set()
        unique_extensions: list[str] = []
        for ext in extensions:
            if ext not in seen:
                seen.add(ext)
                unique_extensions.append(ext)

        try:
            super().__init__(extensions=unique_extensions, **kwargs)  # type: ignore[call-arg]
        except ImportError as err:
            msg = f'Unable to load extension: {err}'
            raise UnknownExtension(msg) from err

    def _read_extensions(self, context: dict[str, Any]) -> list[str]:
        """Return list of extensions as str to be passed on to the Jinja2 env.

        If context does not contain the relevant info, return an empty
        list instead.
        """
        try:
            extensions = context['cookiecutter']['_extensions']
        except KeyError:
            return []
        else:
            return [str(ext) for ext in extensions]

    def _get_disabled_extensions(self, context: dict[str, Any]) -> set[str]:
        """Return set of extension names that should be disabled.

        Users can specify extensions to disable via the ``_disable_extensions``
        key in their cookiecutter.json context. This allows selectively removing
        default extensions that aren't needed for a particular template.
        """
        try:
            disabled = context['cookiecutter']['_disable_extensions']
        except KeyError:
            return set()
        else:
            return {str(ext) for ext in disabled}


class StrictEnvironment(ExtensionLoaderMixin, Environment):
    """Create strict Jinja2 environment.

    Jinja2 environment will raise error on undefined variable in template-
    rendering context.

    Supports configurable whitespace handling via context keys:

    - ``_trim_blocks``: If True, the first newline after a block tag is removed.
    - ``_lstrip_blocks``: If True, leading whitespace (including spaces and tabs)
      from the start of a line to a block tag is stripped.

    These can be set in ``cookiecutter.json`` to control how Jinja2 handles
    whitespace around block tags in templates.
    """

    def __init__(self, **kwargs: Any) -> None:
        """Set the standard Cookiecutter StrictEnvironment.

        Also loading extensions defined in cookiecutter.json's _extensions key.
        Reads context to apply template-level whitespace configuration.
        """
        # Extract context to read template-level Jinja2 configuration.
        # Remove from kwargs since it's not a Jinja2 Environment parameter.
        context = kwargs.pop('context', None) or {}
        cookiecutter_ctx = context.get('cookiecutter', {})

        # Apply whitespace configuration from context as defaults
        if '_trim_blocks' in cookiecutter_ctx:
            kwargs.setdefault('trim_blocks', cookiecutter_ctx['_trim_blocks'])
        if '_lstrip_blocks' in cookiecutter_ctx:
            kwargs.setdefault('lstrip_blocks', cookiecutter_ctx['_lstrip_blocks'])

        super().__init__(undefined=StrictUndefined, context=context, **kwargs)
