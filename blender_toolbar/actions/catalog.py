"""Discover registered operators and expose portable parameter metadata to UI."""

import bpy

from ..core.layout import operator_allowed

_catalog = ()
_parameters = {}


def refresh_catalog():
    """Inspect RNA on request, rather than importing or enabling optional add-ons."""
    global _catalog
    _parameters.clear()
    entries = []
    for namespace in dir(bpy.ops):
        if namespace.startswith('_'):
            continue
        module = getattr(bpy.ops, namespace)
        for name in dir(module):
            identifier = f'{namespace}.{name}'
            if not operator_allowed(identifier):
                continue
            try:
                rna = getattr(module, name).get_rna_type()
            except (AttributeError, KeyError, RuntimeError):
                continue
            entries.append((identifier, rna.name))
    _catalog = tuple(sorted(entries))


def search_operators(_self, _context, text):
    """Search by friendly label or exact operator identifier."""
    query = text.casefold().split()
    return [entry for entry in _catalog if all(word in ' '.join(entry).casefold() for word in query)][:200]


def clear():
    """Drop cached operator names when the add-on is disabled."""
    global _catalog
    _catalog = ()
    _parameters.clear()


def search_parameters(identifier, text):
    """Expose only RNA properties representable by portable JSON values."""
    if not operator_allowed(identifier):
        return []
    if identifier not in _parameters:
        try:
            namespace, name = identifier.split('.')
            rna = getattr(getattr(bpy.ops, namespace), name).get_rna_type()
        except (AttributeError, KeyError, RuntimeError):
            return []
        _parameters[identifier] = tuple((prop.identifier, f'{prop.name} ({prop.type.lower()})')
                                       for prop in rna.properties if not prop.is_readonly
                                       and prop.type in {'BOOLEAN', 'INT', 'FLOAT', 'STRING', 'ENUM'})
    query = text.casefold()
    return [item for item in _parameters[identifier] if query in ' '.join(item).casefold()]
