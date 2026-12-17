"""Input preprocessors for architecture documentation and UML views."""

from .doc_parser import parse_architecture_doc
from .uml_parser import parse_architecture_views

__all__ = ["parse_architecture_doc", "parse_architecture_views"]
