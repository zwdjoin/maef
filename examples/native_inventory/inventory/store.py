"""Atomic JSON inventory storage for a local Unix filesystem.

All readers and writers flock the parent directory inode, never a user data name.
Files in one directory serialize cooperatively; different directories are independent.
This is cooperative local concurrency, not a hostile-filesystem security boundary.
"""
from __future__ import annotations

from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import re
import tempfile

from .shared import InventoryError

_LIMIT = 1_000_000_000
_SKU = re.compile(r"[A-Za-z0-9_-]{1,40}", re.ASCII)


def _invalid(message: str) -> InventoryError:
    return InventoryError("INVALID_INPUT", message, 400)


def _sku(value):
    if not isinstance(value, str) or _SKU.fullmatch(value) is None:
        raise _invalid("sku must contain 1 to 40 ASCII letters, digits, underscores or hyphens")
    return value


def _quantity(value):
    if type(value) is not int or not 0 <= value <= _LIMIT:
        raise _invalid("quantity must be an integer between 0 and 1000000000")
    return value


def _name(value):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= 120:
        raise _invalid("name must contain 1 to 120 characters after trimming")
    value = value.strip()
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise _invalid("name must be valid UTF-8 text") from exc
    return value


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


class InventoryStore:
    def __init__(self, path):
        try:
            candidate = Path(path)
            try:
                # Strict resolution rejects symlink loops consistently, including
                # Python 3.13 where non-strict resolve may leave a loop unresolved.
                self.path = candidate.resolve(strict=True)
            except FileNotFoundError:
                # A missing target is a valid new inventory; keep the existing
                # non-strict normalization behavior for that case only.
                self.path = candidate.resolve(strict=False)
        except (TypeError, ValueError, OSError, RuntimeError) as exc:
            raise _invalid("data path must be a valid local file path") from exc

    @contextmanager
    def _locked(self):
        try:
            directory_fd = os.open(self.path.parent, os.O_RDONLY)
            try:
                fcntl.flock(directory_fd, fcntl.LOCK_EX)
                try:
                    yield
                finally:
                    fcntl.flock(directory_fd, fcntl.LOCK_UN)
            finally:
                os.close(directory_fd)
        except OSError as exc:
            raise InventoryError("STORAGE_ERROR", "Unable to access inventory storage", 500) from exc

    def _load(self):
        try:
            text = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return {}
        except UnicodeError as exc:
            raise InventoryError("STORAGE_ERROR", "Inventory storage is corrupt", 500) from exc
        try:
            obj = json.loads(text, object_pairs_hook=_unique_object)
            if (not isinstance(obj, dict) or set(obj) != {"version", "items"}
                    or type(obj["version"]) is not int or obj["version"] != 1
                    or not isinstance(obj["items"], dict)):
                raise ValueError("invalid document")
            for key, item in obj["items"].items():
                if not isinstance(item, dict) or set(item) != {"sku", "name", "quantity"}:
                    raise ValueError("invalid item")
                if _sku(key) != _sku(item["sku"]) or _name(item["name"]) != item["name"]:
                    raise ValueError("invalid item identity or name")
                _quantity(item["quantity"])
            return obj["items"]
        except (ValueError, TypeError, KeyError, RecursionError, InventoryError) as exc:
            raise InventoryError("STORAGE_ERROR", "Inventory storage is corrupt", 500) from exc

    def _save(self, items):
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.path.parent,
                                             prefix=".inventory-", delete=False) as out:
                temporary = Path(out.name)
                json.dump({"version": 1, "items": items}, out, ensure_ascii=False, sort_keys=True)
                out.write("\n")
                out.flush()
                os.fsync(out.fileno())
            os.replace(temporary, self.path)
            temporary = None
        finally:
            if temporary is not None:
                try:
                    temporary.unlink()
                except OSError:
                    pass

    def list_items(self):
        with self._locked():
            items = self._load()
            return [dict(items[key]) for key in sorted(items)]

    def create_item(self, sku, name, quantity):
        sku, name, quantity = _sku(sku), _name(name), _quantity(quantity)
        with self._locked():
            items = self._load()
            if sku in items:
                raise InventoryError("DUPLICATE_SKU", "An item with this sku already exists", 409)
            item = {"sku": sku, "name": name, "quantity": quantity}
            items[sku] = item
            self._save(items)
            return dict(item)

    def adjust_stock(self, sku, delta):
        sku = _sku(sku)
        if type(delta) is not int or delta == 0:
            raise _invalid("delta must be a nonzero integer")
        with self._locked():
            items = self._load()
            if sku not in items:
                raise InventoryError("NOT_FOUND", "No item with this sku exists", 404)
            quantity = items[sku]["quantity"] + delta
            if quantity < 0:
                raise InventoryError("INSUFFICIENT_STOCK", "Adjustment would make stock negative", 409)
            _quantity(quantity)
            item = {**items[sku], "quantity": quantity}
            items[sku] = item
            self._save(items)
            return dict(item)
