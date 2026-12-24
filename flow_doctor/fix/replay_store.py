"""Replay store: tracks prior rejected fixes to avoid repeating mistakes."""

from __future__ import annotations

from typing import List

from flow_doctor.storage.base import StorageBackend


class ReplayStore:
    """Queries storage for prior fix rejections to inform new attempts."""

    def __init__(self, storage: StorageBackend) -> None:
        self._storage = storage

    def get_rejections(self, diagnosis_id: str) -> List[str]:
        """Get rejection reasons for prior fix attempts on this diagnosis.

        Returns:
            List of rejection reason strings.
        """
        attempts = self._storage.get_fix_attempts_for_diagnosis(diagnosis_id)
        return [
            a.rejection_reason
            for a in attempts
            if a.rejection_reason
        ]
