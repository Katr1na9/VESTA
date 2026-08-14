"""Frozen Track F F6 to HT2 operation-alignment layer.

This package derives a new request object. It never invokes HT2 and never
modifies the source F6 batch in place.
"""

from .operation_alignment import align_requested_operations

__all__ = ["align_requested_operations"]
