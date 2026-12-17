"""
Stage 03 — Semantic Paraphrase & Concept Clustering Engine.

Vectors question texts within each `module_no` using a hybrid word (1-2 gram)
and character-boundary (3-5 gram) TF-IDF representation (with optional SBERT
support when `sentence-transformers` is available), clusters paraphrases via
connected components on pairwise cosine similarity, and flags near-exact
duplicates during live question authoring/ingestion.
"""

from __future__ import annotations

import re
from collections import defaultdict
from typing import Any

import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import normalize

try:
    from .schemas import (
        CLUSTER_SIMILARITY_THRESHOLD,
        DUPLICATE_BLOCK_THRESHOLD,
        DuplicateCheckResult,
        DuplicateMatch,
    )
except ImportError:
    from schemas import (
        CLUSTER_SIMILARITY_THRESHOLD,
        DUPLICATE_BLOCK_THRESHOLD,
        DuplicateCheckResult,
        DuplicateMatch,
    )

_WHITESPACE_RE = re.compile(r"\s+")
_PUNCT_RE = re.compile(r"[^\w\s]")


def preprocess_question_text(text: str) -> str:
    """Normalize question text for consistent vectorization."""
    cleaned = _PUNCT_RE.sub(" ", (text or "").lower())
    return _WHITESPACE_RE.sub(" ", cleaned).strip()


class _UnionFind:
    """Disjoint-set structure for deterministic connected-component clustering."""

    def __init__(self, n: int) -> None:
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            # Always attach higher index to lower index for deterministic roots
            if ra < rb:
                self.parent[rb] = ra
            else:
                self.parent[ra] = rb


class DedupEngine:
    """Paraphrase clustering and duplicate detection engine."""

    def __init__(
        self,
        cluster_threshold: float = CLUSTER_SIMILARITY_THRESHOLD,
        duplicate_threshold: float = DUPLICATE_BLOCK_THRESHOLD,
        word_weight: float = 0.65,
        char_weight: float = 0.35,
    ) -> None:
        self.cluster_threshold = cluster_threshold
        self.duplicate_threshold = duplicate_threshold
        self.word_weight = word_weight
        self.char_weight = char_weight

    def _vectorize(self, texts: list[str]) -> np.ndarray | Any:
        """Build L2-normalized hybrid word + character n-gram TF-IDF matrix."""
        processed = [preprocess_question_text(t) for t in texts]
        if not any(processed):
            return np.zeros((len(texts), 1), dtype=float)

        word_vec = TfidfVectorizer(
            ngram_range=(1, 2),
            stop_words="english",
            sublinear_tf=True,
            min_df=1,
        )
        char_vec = TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(3, 5),
            sublinear_tf=True,
            min_df=1,
        )

        try:
            w_mat = word_vec.fit_transform(processed) * self.word_weight
        except ValueError:
            # Fallback if all tokens are English stopwords
            w_mat = TfidfVectorizer(
                ngram_range=(1, 2),
                sublinear_tf=True,
                min_df=1,
            ).fit_transform(processed) * self.word_weight

        c_mat = char_vec.fit_transform(processed) * self.char_weight
        combined = hstack([w_mat, c_mat]).tocsr()
        return normalize(combined, norm="l2", axis=1)

    def _compute_similarity_matrix(self, texts: list[str]) -> np.ndarray:
        """Compute NxN pairwise cosine similarity matrix for a list of texts."""
        if not texts:
            return np.zeros((0, 0), dtype=float)
        if len(texts) == 1:
            return np.ones((1, 1), dtype=float)
        features = self._vectorize(texts)
        sim = cosine_similarity(features)
        np.fill_diagonal(sim, 1.0)
        return np.clip(sim, 0.0, 1.0)

    def cluster_questions(
        self,
        question_bank: list[dict[str, Any]],
        threshold: float | None = None,
    ) -> list[dict[str, Any]]:
        """
        Cluster paraphrased questions within each `module_no`.

        Populates on each returned question dict:
        - `concept_cluster_id`: e.g. `CONCEPT-101`
        - `cluster_size`: int
        - `is_duplicate_cluster`: bool (`cluster_size > 1`)
        """
        if not question_bank:
            return []

        thresh = self.cluster_threshold if threshold is None else threshold
        results = [dict(q) for q in question_bank]

        by_scope: dict[tuple[str, int, int, str, int], list[int]] = defaultdict(list)
        for idx, q in enumerate(results):
            dept = str(q.get("department", "DEFAULT"))
            scheme = int(q.get("scheme_year", 2022))
            sem = int(q.get("semester", 5))
            code = str(q.get("course_code", "DEFAULT"))
            mod = int(q.get("module_no", 1))
            by_scope[(dept, scheme, sem, code, mod)].append(idx)

        for scope_key in sorted(by_scope.keys()):
            _, _, _, _, mod = scope_key
            indices = by_scope[scope_key]
            texts = [str(results[i].get("text", "")) for i in indices]
            sim_matrix = self._compute_similarity_matrix(texts)

            uf = _UnionFind(len(indices))
            for i in range(len(indices)):
                for j in range(i + 1, len(indices)):
                    if sim_matrix[i, j] >= thresh:
                        uf.union(i, j)

            # Group by root in deterministic first-seen order
            root_to_members: dict[int, list[int]] = defaultdict(list)
            for local_i, orig_idx in enumerate(indices):
                root = uf.find(local_i)
                root_to_members[root].append(orig_idx)

            ordered_clusters = sorted(
                root_to_members.values(),
                key=lambda members: members[0],
            )

            for cluster_num, members in enumerate(ordered_clusters, start=1):
                cluster_id = f"CONCEPT-{mod}{cluster_num:02d}"
                size = len(members)
                is_dup = size > 1
                for orig_idx in members:
                    results[orig_idx]["concept_cluster_id"] = cluster_id
                    results[orig_idx]["cluster_size"] = size
                    results[orig_idx]["is_duplicate_cluster"] = is_dup

        return results

    def check_new_question_duplicates(
        self,
        new_question: str,
        module_no: int,
        existing_bank: list[dict[str, Any]],
        cluster_threshold: float | None = None,
        duplicate_threshold: float | None = None,
        department: str | None = None,
        scheme_year: int | None = None,
        semester: int | None = None,
        course_code: str | None = None,
    ) -> DuplicateCheckResult:
        """
        Check a candidate question against existing questions in the same module
        (and matching department/scheme/semester/course_code when provided).

        Returns:
        {
            "has_duplicate": bool,       # True if max_similarity > 0.88
            "max_similarity": float,     # Highest cosine similarity in module
            "matches": [                 # Matches >= cluster_threshold (0.55)
                {"id": ..., "text": ..., "similarity": ..., "concept_cluster_id": ...}
            ],
        }
        """
        c_thresh = self.cluster_threshold if cluster_threshold is None else cluster_threshold
        d_thresh = self.duplicate_threshold if duplicate_threshold is None else duplicate_threshold

        same_module = [
            q
            for q in existing_bank
            if int(q.get("module_no", -1)) == int(module_no)
            and (department is None or str(q.get("department", department)) == department)
            and (scheme_year is None or int(q.get("scheme_year", scheme_year)) == int(scheme_year))
            and (semester is None or int(q.get("semester", semester)) == int(semester))
            and (course_code is None or str(q.get("course_code", course_code)) == course_code)
        ]
        if not same_module or not (new_question or "").strip():
            return {
                "has_duplicate": False,
                "max_similarity": 0.0,
                "matches": [],
            }

        texts = [new_question] + [str(q.get("text", "")) for q in same_module]
        features = self._vectorize(texts)
        sims = cosine_similarity(features[0:1], features[1:]).flatten()
        sims = np.clip(sims, 0.0, 1.0)

        max_sim = round(float(np.max(sims)), 4) if len(sims) else 0.0
        matches: list[DuplicateMatch] = []
        for q, sim_val in zip(same_module, sims):
            sim_float = round(float(sim_val), 4)
            if sim_float >= c_thresh:
                matches.append(
                    {
                        "id": str(q.get("id", "")),
                        "text": str(q.get("text", "")),
                        "similarity": sim_float,
                        "concept_cluster_id": str(q.get("concept_cluster_id", "")),
                    }
                )

        matches.sort(key=lambda m: m["similarity"], reverse=True)

        return {
            "has_duplicate": max_sim > d_thresh,
            "max_similarity": max_sim,
            "matches": matches,
        }


# Default singleton & module-level functions matching Tasks/Arsh.md
dedup_engine = DedupEngine()


def cluster_questions(
    question_bank: list[dict[str, Any]],
    threshold: float | None = None,
) -> list[dict[str, Any]]:
    """Cluster paraphrased questions within each module."""
    return dedup_engine.cluster_questions(question_bank, threshold=threshold)


def check_new_question_duplicates(
    new_question: str,
    module_no: int,
    existing_bank: list[dict[str, Any]],
    cluster_threshold: float | None = None,
    duplicate_threshold: float | None = None,
) -> DuplicateCheckResult:
    """Check if a new question duplicates or paraphrases an existing one in the module."""
    return dedup_engine.check_new_question_duplicates(
        new_question=new_question,
        module_no=module_no,
        existing_bank=existing_bank,
        cluster_threshold=cluster_threshold,
        duplicate_threshold=duplicate_threshold,
    )
