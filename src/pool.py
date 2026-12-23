"""One long-lived process pool for optimisers that evaluate many candidates."""

from __future__ import annotations

import multiprocessing as mp
import os

from .arena import one_game


class Evaluator:
    def __init__(self, workers: int | None = None):
        self.workers = workers or max(1, (os.cpu_count() or 2) - 4)
        self.pool = mp.get_context("spawn").Pool(self.workers, maxtasksperchild=4000)
        self.cut_off = 0  # games of the last call stopped at the decision limit (scored as draws)

    def scores(self, groups: list[list[tuple]]) -> tuple[list[float], int]:
        """Mean score of each group of games (jobs as taken by ``arena.one_game``), and errors.

        Errors are crashes, illegal moves and time-outs. A game that simply never ends is not
        one of them; it is counted in ``cut_off``.
        """
        jobs = [j for g in groups for j in g]
        chunk = max(1, len(jobs) // (self.workers * 20))
        rows = self.pool.map(one_game, jobs, chunksize=chunk)
        out, i, errors = [], 0, 0
        self.cut_off = sum(r["error"] == "truncated" for r in rows)
        for g in groups:
            part = rows[i:i + len(g)]
            i += len(g)
            out.append(sum(r["score"] for r in part) / len(part))
            errors += sum(r["error"] not in ("", "truncated") for r in part)
        return out, errors

    def close(self) -> None:
        self.pool.close()
        self.pool.join()
