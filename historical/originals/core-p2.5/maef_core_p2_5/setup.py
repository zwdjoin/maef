"""Compatibility shim for installers lacking PEP 660 editable support.

All package metadata and configuration remain in pyproject.toml.
"""

from setuptools import setup

setup()
