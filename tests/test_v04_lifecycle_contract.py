"""Synthetic V0.4 lifecycle acceptance fixture, not a MAEF/UIM runtime test."""
from dataclasses import dataclass
import unittest


class Blocked(RuntimeError):
    pass


@dataclass
class Reference:
    registry: "Registry"
    released: bool = False

    def release(self):
        if self.released:
            return
        self.registry.release_reference(self)
        self.released = True


@dataclass
class Registry:
    state: str = "ACTIVE"
    references: int = 0
    active_operations: int = 0
    pending_requests: int = 0
    pending_cancellations: int = 0
    unconsumed_completions: int = 0
    result_state: str = "KNOWN"
    resources_quiet: bool = True
    release_count: int = 0
    closed: bool = False

    def acquire(self):
        if self.state != "ACTIVE":
            raise Blocked("NOT_ACTIVE")
        self.references += 1
        return Reference(self)

    def stop(self):
        if self.state != "ACTIVE":
            raise Blocked("INVALID_STATE")
        self.state = "STOPPED"

    def unregister(self):
        if self.state != "STOPPED":
            raise Blocked("NOT_STOPPED")
        if self.references:
            raise Blocked("REFERENCES_REMAIN")
        # Reproduces the conflict: STOPPED permits release but forbids registry mutation.
        raise Blocked("REGISTRY_IMMUTABLE")

    def release_reference(self, reference):
        if self.state != "STOPPED":
            raise Blocked("RELEASE_BEFORE_STOP")
        self.references -= 1
        self.release_count += 1

    def close(self):
        if self.state != "STOPPED" or self.references:
            raise Blocked("NOT_DRAINED")
        if (self.active_operations or self.pending_requests or self.pending_cancellations
                or self.unconsumed_completions):
            raise Blocked("WORK_PENDING")
        if self.result_state != "KNOWN" or not self.resources_quiet:
            raise Blocked("UNSAFE_TO_CLOSE")
        self.closed = True

    def query(self):
        return self.state, self.references, self.closed


class SafeRegistry(Registry):
    """Target contract: STOPPED allows drain-only changes, never new references."""

    registered: bool = True

    def _require_drained(self):
        if (self.active_operations or self.pending_requests or self.pending_cancellations
                or self.unconsumed_completions):
            raise Blocked("WORK_PENDING")
        if self.result_state != "KNOWN" or not self.resources_quiet:
            raise Blocked("UNSAFE_TO_CLOSE")

    def unregister(self):
        if self.state != "STOPPED":
            raise Blocked("NOT_STOPPED")
        self._require_drained()
        if self.references:
            raise Blocked("REFERENCES_REMAIN")
        self.registered = False

    def release_reference(self, reference):
        if self.state != "STOPPED":
            raise Blocked("RELEASE_BEFORE_STOP")
        self._require_drained()
        self.references -= 1
        self.release_count += 1

    def close(self):
        if self.state != "STOPPED":
            raise Blocked("NOT_STOPPED")
        self._require_drained()
        if self.references:
            raise Blocked("REFERENCES_REMAIN")
        if self.registered:
            raise Blocked("STILL_REGISTERED")
        self.closed = True


class BaselineConflictTests(unittest.TestCase):
    def test_independent_modules_release_but_composite_cannot_unregister(self):
        registry = Registry()
        first, second = registry.acquire(), registry.acquire()
        registry.stop()
        first.release()
        second.release()
        self.assertEqual(registry.references, 0)
        with self.assertRaisesRegex(Blocked, "REGISTRY_IMMUTABLE"):
            registry.unregister()
        with self.assertRaisesRegex(Blocked, "REGISTRY_IMMUTABLE"):
            registry.unregister()
        self.assertFalse(registry.closed)


class SafeContractTests(unittest.TestCase):
    def test_stop_release_unregister_close_and_repeated_cleanup(self):
        registry = SafeRegistry()
        first, second = registry.acquire(), registry.acquire()
        before = registry.query()
        registry.stop()
        with self.assertRaisesRegex(Blocked, "NOT_ACTIVE"):
            registry.acquire()
        first.release()
        first.release()
        second.release()
        self.assertEqual((registry.references, registry.release_count), (0, 2))
        registry.unregister()
        registry.unregister()
        registry.close()
        registry.close()
        self.assertTrue(registry.closed)
        self.assertNotEqual(before, registry.query())

    def test_close_rejects_each_unsafe_condition(self):
        blocked_states = (
            ("active_operations", 1),
            ("pending_requests", 1),
            ("pending_cancellations", 1),
            ("unconsumed_completions", 1),
            ("result_state", "UNKNOWN"),
            ("resources_quiet", False),
        )
        for field, value in blocked_states:
            with self.subTest(field=field):
                registry = SafeRegistry()
                reference = registry.acquire()
                registry.stop()
                setattr(registry, field, value)
                with self.assertRaises(Blocked):
                    reference.release()
                self.assertFalse(reference.released)
                self.assertEqual((registry.references, registry.release_count), (1, 0))
                with self.assertRaises(Blocked):
                    registry.unregister()
                with self.assertRaises(Blocked):
                    registry.close()
                self.assertFalse(registry.closed)
                setattr(registry, field, True if field == "resources_quiet" else
                        "KNOWN" if field == "result_state" else 0)
                reference.release()
                self.assertEqual((registry.references, registry.release_count), (0, 1))
                registry.unregister()
                registry.close()

    def test_remaining_reference_blocks_unregister_and_close(self):
        registry = SafeRegistry()
        reference = registry.acquire()
        registry.stop()
        with self.assertRaisesRegex(Blocked, "REFERENCES_REMAIN"):
            registry.unregister()
        with self.assertRaisesRegex(Blocked, "REFERENCES_REMAIN"):
            registry.close()
        reference.release()
        registry.unregister()
        registry.close()

    def test_late_completion_blocks_until_consumed_and_resources_are_quiet(self):
        registry = SafeRegistry()
        reference = registry.acquire()
        registry.stop()
        registry.unconsumed_completions = 1
        registry.resources_quiet = False
        with self.assertRaises(Blocked):
            reference.release()
        self.assertEqual((reference.released, registry.references, registry.release_count), (False, 1, 0))
        with self.assertRaises(Blocked):
            registry.unregister()
        registry.unconsumed_completions = 0
        with self.assertRaises(Blocked):
            registry.close()
        registry.resources_quiet = True
        reference.release()
        registry.unregister()
        registry.close()

    def test_queries_do_not_mutate_lifecycle_state(self):
        registry = SafeRegistry()
        registry.acquire()
        before = registry.query()
        for _ in range(5):
            registry.query()
        self.assertEqual(registry.query(), before)


if __name__ == "__main__":
    unittest.main()
