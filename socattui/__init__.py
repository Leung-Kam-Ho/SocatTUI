"""SocatTUI - TUI tool for configuring socat USB relay/bridging."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("socattui")
except PackageNotFoundError:
    __version__ = "0.0.0+dev"
