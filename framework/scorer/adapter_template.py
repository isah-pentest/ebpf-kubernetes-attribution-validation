"""Template for an adapter for another sensor or sensor version. UNTESTED, not registered.

Copy this file, implement split() and get(), register the class in ADAPTERS in
attrib_scorer.py, write a contract and conformance vectors (see framework/FRAMEWORK.md,
section 8), and show that the vectors pass before using it for any claim.
"""


class TemplateAdapter:
    name = "template-not-implemented"

    def __init__(self, contract):
        self.key = contract["contracted_record_key"]
        self.lifecycle = set(contract.get("lifecycle_record_keys", []))

    def split(self, rec):
        """Return (record_key, body) for an event of interest, or None.

        record_key must equal contract['contracted_record_key'] or be one of
        contract['lifecycle_record_keys']. body is any object that get() can read.
        """
        raise NotImplementedError

    def get(self, body, dotted):
        """Return the value at the contract's path in body, or None when absent."""
        raise NotImplementedError
