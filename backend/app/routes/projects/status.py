"""Read all project states at the same block, sharing milestone discovery across a page."""

from collections import defaultdict
from functools import cached_property

from fastapi import HTTPException

from app.routes.content.terms import read
from app.schemas.project import ProjectStatus

DISPUTED = 3
SETTLED = 4


class ProjectStatuses:
    def __init__(self, registry, settings, block):
        self.registry = registry
        self.settings = settings
        self.block = block
        self.ids = defaultdict(list)
        self.remaining = None

    def _read(self, contract, signature, outputs, *args):
        return read(contract, signature, list(args), outputs, self.settings, block=self.block)[0]

    @cached_property
    def escrow(self):
        changes = self._read(self.registry, "changeOrders()", ["address"])
        return self._read(changes, "escrow()", ["address"])

    def milestone_ids(self, project_id, count):
        # Milestone IDs are global and may be interleaved across projects.
        if self.remaining is None:
            self.remaining = self._read(self.registry, "milestoneCount()", ["uint256"])
        while self.remaining and len(self.ids[project_id]) < count:
            owner = self._read(
                self.registry,
                "getTerms(uint256)",
                ["uint256", "uint256", "uint64", "uint64", "bytes32"],
                self.remaining,
            )
            self.ids[owner].append(self.remaining)
            self.remaining -= 1
        if len(self.ids[project_id]) != count:
            raise HTTPException(502, "Incomplete project milestone data")
        return self.ids[project_id]

    def status(self, project_id, project) -> ProjectStatus:
        if not project["accepted"]:
            return "pending"
        count = project["milestone_count"]
        if not count:
            return "in_progress"
        completed = True
        for mid in self.milestone_ids(project_id, count):
            state = self._read(
                self.escrow, "escrows(uint256)", ["uint8", "uint256", "bytes32"], mid
            )
            if state == DISPUTED:
                return "disputed"
            if state != SETTLED:
                completed = False
        return "completed" if completed else "in_progress"
