"""Error taxonomy. Each class has one handling rule (see docs/DRY_RUN.md)."""


class DfxError(Exception):
    """Base class."""


class ConfigError(DfxError):
    """Invalid or missing configuration. Fail before any work starts."""


class SourceError(DfxError):
    """The data source rejected a request or stayed unreachable after all retries."""


class BudgetExhausted(DfxError):
    """The spending limit or the OpenAlex budget is used up. Stop cleanly; everything fetched so far is kept."""


class DataContractError(DfxError):
    """A record violates the data contract. Fail immediately."""


class ProtocolError(DfxError):
    """An evaluation step the protocol does not allow yet, e.g. scoring confirmation origins before the model
    freeze (Part A, A7). Fail before any model is fitted."""


class LeakageError(DfxError):
    """A record dated after the cut-off was read. Fail immediately; never catch."""
