"""Molecule-level exact-match metrics with explicit candidate accounting.

The public CASMI metric is MRR@25 on normalized molecular identities.  This
module deliberately does not infer undocumented server behavior for malformed
or duplicate submitted predictions: callers can inspect those slots, while
their original rank positions remain intact.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
import math
from typing import TypeAlias

import numpy as np

from .normalization import NormalizationError, normalize_identity, validate_scored_identity


MAX_RANK = 25
DEFAULT_HIT_KS = (1, 5, 10, 25)
IdentityInput: TypeAlias = Iterable[str | None] | str | None


class EvaluationInputError(ValueError):
    """Evaluation inputs do not represent one unambiguous molecule cohort."""


class IdentityLeakageError(EvaluationInputError):
    """An identity occurs in an asset from which it was required to be absent."""


@dataclass(frozen=True)
class QueryScore:
    """One molecule's exact-match result, scored only over submitted slots."""

    query_id: str
    answer_identity: str
    ranked_identities: tuple[str | None, ...]
    answer_rank: int | None
    reciprocal_rank: float
    invalid_prediction_positions: tuple[int, ...] = ()
    missing_prediction: bool = False

    def hit_at(self, rank: int) -> bool:
        if rank <= 0:
            raise EvaluationInputError("Hit@k requires k > 0.")
        return self.answer_rank is not None and self.answer_rank <= rank


@dataclass(frozen=True)
class AggregateMetrics:
    """Cohort metrics where every ``QueryScore`` represents one molecule."""

    n_molecules: int
    mrr_at_25: float
    hit_at: dict[int, float]
    n_missing_predictions: int
    n_invalid_prediction_slots: int

    def as_dict(self) -> dict[str, float | int]:
        result: dict[str, float | int] = {
            "n_molecules": self.n_molecules,
            "mrr_at_25": self.mrr_at_25,
            "n_missing_predictions": self.n_missing_predictions,
            "n_invalid_prediction_slots": self.n_invalid_prediction_slots,
        }
        result.update({f"hit_at_{rank}": value for rank, value in self.hit_at.items()})
        return result


@dataclass(frozen=True)
class CandidateCoverage:
    """Exact-answer membership of a candidate pool for a fixed query cohort."""

    n_molecules: int
    n_candidate_entries: int
    n_unique_candidates: int
    n_answers_present: int
    coverage: float


@dataclass(frozen=True)
class CoverageRankingDecomposition:
    """The identity ``MRR = coverage * conditional MRR`` for a fixed shortlist."""

    n_molecules: int
    n_survived: int
    coverage: float
    conditional_mrr_at_25: float | None
    overall_mrr_at_25: float


@dataclass(frozen=True)
class PairedBootstrapResult:
    """Molecule-resampled uncertainty for comparison minus baseline MRR."""

    n_molecules: int
    observed_delta: float
    ci_low: float
    ci_high: float
    n_improved: int
    n_worsened: int
    n_tied: int
    n_resamples: int
    confidence: float
    seed: int


def _as_slots(predictions: IdentityInput, max_rank: int) -> tuple[tuple[object, ...], bool]:
    if (
        isinstance(max_rank, bool) or not isinstance(max_rank, int) or not 1 <= max_rank <= MAX_RANK
    ):
        raise EvaluationInputError(f"max_rank must be an integer between 1 and {MAX_RANK}.")
    if predictions is None:
        return (), True
    if isinstance(predictions, str):
        return (predictions,), False
    try:
        slots = tuple(predictions)
    except TypeError as exc:
        raise EvaluationInputError("predictions must be an iterable, string, or None.") from exc
    return slots[:max_rank], not slots


def _validate_query_id(query_id: object) -> str:
    if not isinstance(query_id, str) or not query_id:
        raise EvaluationInputError("query_id must be a nonempty string.")
    return query_id


def score_ranked_identities(
    query_id: object,
    answer_identity: object,
    predictions: IdentityInput,
    *,
    max_rank: int = MAX_RANK,
) -> QueryScore:
    """Score one ranked identity list without deduplicating or compacting ranks.

    Invalid prediction entries consume their original rank slot and are exposed
    in ``invalid_prediction_positions``.  This is a conservative local
    diagnostic; public scorer behavior for malformed/duplicate submissions was
    not asserted by the published evaluation text at implementation time.
    """

    query = _validate_query_id(query_id)
    answer = validate_scored_identity(answer_identity, field_name="answer_identity")
    raw_slots, missing_prediction = _as_slots(predictions, max_rank)
    normalized_slots: list[str | None] = []
    invalid_positions: list[int] = []
    answer_rank: int | None = None
    for position, candidate in enumerate(raw_slots, start=1):
        if not isinstance(candidate, str) or not _is_valid_identity(candidate):
            normalized_slots.append(None)
            invalid_positions.append(position)
            continue
        normalized_slots.append(candidate)
        if answer_rank is None and candidate == answer:
            answer_rank = position
    reciprocal_rank = 0.0 if answer_rank is None else 1.0 / answer_rank
    return QueryScore(
        query_id=query,
        answer_identity=answer,
        ranked_identities=tuple(normalized_slots),
        answer_rank=answer_rank,
        reciprocal_rank=reciprocal_rank,
        invalid_prediction_positions=tuple(invalid_positions),
        missing_prediction=missing_prediction,
    )


def _is_valid_identity(value: str) -> bool:
    try:
        validate_scored_identity(value, field_name="prediction")
    except NormalizationError:
        return False
    return True


def score_ranked_smiles(
    query_id: object,
    answer_smiles: object,
    predictions: IdentityInput,
    *,
    max_rank: int = MAX_RANK,
    require_official_version: bool = True,
) -> QueryScore:
    """Normalize SMILES then score, retaining failed predicted slots in place."""

    answer = normalize_identity(
        answer_smiles, require_official_version=require_official_version
    )
    raw_slots, missing_prediction = _as_slots(predictions, max_rank)
    identities: list[str | None] = []
    for candidate in raw_slots:
        try:
            identities.append(
                normalize_identity(
                    candidate, require_official_version=require_official_version
                )
            )
        except NormalizationError:
            identities.append(None)
    result = score_ranked_identities(query_id, answer, identities, max_rank=max_rank)
    return QueryScore(
        query_id=result.query_id,
        answer_identity=result.answer_identity,
        ranked_identities=result.ranked_identities,
        answer_rank=result.answer_rank,
        reciprocal_rank=result.reciprocal_rank,
        invalid_prediction_positions=result.invalid_prediction_positions,
        missing_prediction=missing_prediction,
    )


def deduplicate_scored_identities(identities: Iterable[str]) -> tuple[str, ...]:
    """Stable first-occurrence deduplication for a candidate pool, never ranks."""

    seen: set[str] = set()
    result: list[str] = []
    for position, identity in enumerate(identities, start=1):
        value = validate_scored_identity(identity, field_name=f"candidate[{position}]")
        if value not in seen:
            seen.add(value)
            result.append(value)
    return tuple(result)


def candidate_survival_flags(
    answer_identities: Mapping[str, str] | Iterable[tuple[str, str]],
    candidate_identities: Iterable[str],
) -> dict[str, bool]:
    """Return answer membership flags for candidate coverage/pruning accounting."""

    answers = _answer_map(answer_identities)
    candidates = set(deduplicate_scored_identities(candidate_identities))
    return {query_id: answer in candidates for query_id, answer in answers.items()}


def candidate_coverage(
    answer_identities: Mapping[str, str] | Iterable[tuple[str, str]],
    candidate_identities: Iterable[str],
) -> CandidateCoverage:
    """Summarize candidate-pool answer membership once per query molecule."""

    answers = _answer_map(answer_identities)
    raw_candidates = tuple(candidate_identities)
    unique_candidates = deduplicate_scored_identities(raw_candidates)
    present = sum(answer in set(unique_candidates) for answer in answers.values())
    return CandidateCoverage(
        n_molecules=len(answers),
        n_candidate_entries=len(raw_candidates),
        n_unique_candidates=len(unique_candidates),
        n_answers_present=present,
        coverage=present / len(answers),
    )


def aggregate_molecule_scores(
    scores: Iterable[QueryScore], *, hit_ks: Sequence[int] = DEFAULT_HIT_KS
) -> AggregateMetrics:
    """Average MRR/Hit@k once per unique query identity, including zeros."""

    items = _score_items(scores)
    ranks = _validated_hit_ks(hit_ks)
    return AggregateMetrics(
        n_molecules=len(items),
        mrr_at_25=float(np.mean([item.reciprocal_rank for item in items])),
        hit_at={rank: sum(item.hit_at(rank) for item in items) / len(items) for rank in ranks},
        n_missing_predictions=sum(item.missing_prediction for item in items),
        n_invalid_prediction_slots=sum(len(item.invalid_prediction_positions) for item in items),
    )


def decompose_mrr_by_candidate_survival(
    scores: Iterable[QueryScore],
    survived: Mapping[str, bool] | Iterable[bool],
) -> CoverageRankingDecomposition:
    """Separate candidate survival from top-25 ranking on the same molecules."""

    items = _score_items(scores)
    flags = _survival_flags(items, survived)
    for item in items:
        if not flags[item.query_id] and item.answer_rank is not None:
            raise IdentityLeakageError(
                f"{item.query_id!r} ranks its answer at {item.answer_rank} although the "
                "answer was marked absent from the candidate shortlist."
            )
    survived_items = [item for item in items if flags[item.query_id]]
    conditional = (
        float(np.mean([item.reciprocal_rank for item in survived_items]))
        if survived_items
        else None
    )
    overall = float(np.mean([item.reciprocal_rank for item in items]))
    return CoverageRankingDecomposition(
        n_molecules=len(items),
        n_survived=len(survived_items),
        coverage=len(survived_items) / len(items),
        conditional_mrr_at_25=conditional,
        overall_mrr_at_25=overall,
    )


def identity_overlap(left: Iterable[str], right: Iterable[str]) -> frozenset[str]:
    """Return exact normalized-identity overlap after validating both assets."""

    return frozenset(deduplicate_scored_identities(left)) & frozenset(
        deduplicate_scored_identities(right)
    )


def assert_no_identity_overlap(
    protected_identities: Iterable[str],
    excluded_asset_identities: Iterable[str],
    *,
    protected_name: str = "protected identities",
    excluded_asset_name: str = "excluded asset",
    max_examples: int = 10,
) -> None:
    """Fail if an exclusion asset contains any protected scored identity."""

    overlap = identity_overlap(protected_identities, excluded_asset_identities)
    if overlap:
        examples = ", ".join(sorted(overlap)[:max_examples])
        raise IdentityLeakageError(
            f"{protected_name} overlap {excluded_asset_name}: {len(overlap)} identities "
            f"(examples: {examples})."
        )


def assert_r3_candidate_absence(
    query_identities: Iterable[str], candidate_identities: Iterable[str]
) -> None:
    """Assert R3's deliberate intervention: all query answers are absent."""

    assert_no_identity_overlap(
        query_identities,
        candidate_identities,
        protected_name="R3 query identities",
        excluded_asset_name="R3 candidate pool",
    )


def paired_bootstrap_mrr_difference(
    baseline: Mapping[str, float] | Iterable[QueryScore],
    comparison: Mapping[str, float] | Iterable[QueryScore],
    *,
    n_resamples: int = 2_000,
    confidence: float = 0.95,
    seed: int = 20_260_916,
    batch_size: int = 256,
) -> PairedBootstrapResult:
    """Bootstrap comparison-minus-baseline MRR by shared molecule identities."""

    if n_resamples <= 0:
        raise EvaluationInputError("n_resamples must be positive.")
    if not 0 < confidence < 1:
        raise EvaluationInputError("confidence must be between zero and one.")
    if batch_size <= 0:
        raise EvaluationInputError("batch_size must be positive.")
    baseline_values = _metric_map(baseline, name="baseline")
    comparison_values = _metric_map(comparison, name="comparison")
    if baseline_values.keys() != comparison_values.keys():
        only_baseline = sorted(baseline_values.keys() - comparison_values.keys())[:5]
        only_comparison = sorted(comparison_values.keys() - baseline_values.keys())[:5]
        raise EvaluationInputError(
            "Paired bootstrap cohorts differ; "
            f"only baseline={only_baseline}, only comparison={only_comparison}."
        )
    query_ids = sorted(baseline_values)
    if not query_ids:
        raise EvaluationInputError("Paired bootstrap requires at least one molecule.")
    delta = np.asarray(
        [comparison_values[query_id] - baseline_values[query_id] for query_id in query_ids],
        dtype=np.float64,
    )
    generator = np.random.default_rng(seed)
    samples = np.empty(n_resamples, dtype=np.float64)
    for start in range(0, n_resamples, batch_size):
        stop = min(start + batch_size, n_resamples)
        indexes = generator.integers(0, len(delta), size=(stop - start, len(delta)))
        samples[start:stop] = np.mean(delta[indexes], axis=1)
    alpha = (1.0 - confidence) / 2.0
    ci_low, ci_high = np.quantile(samples, (alpha, 1.0 - alpha))
    return PairedBootstrapResult(
        n_molecules=len(delta),
        observed_delta=float(np.mean(delta)),
        ci_low=float(ci_low),
        ci_high=float(ci_high),
        n_improved=int(np.sum(delta > 0)),
        n_worsened=int(np.sum(delta < 0)),
        n_tied=int(np.sum(delta == 0)),
        n_resamples=n_resamples,
        confidence=confidence,
        seed=seed,
    )


def _answer_map(
    answers: Mapping[str, str] | Iterable[tuple[str, str]]
) -> dict[str, str]:
    pairs = answers.items() if isinstance(answers, Mapping) else answers
    result: dict[str, str] = {}
    for query_id, identity in pairs:
        query = _validate_query_id(query_id)
        if query in result:
            raise EvaluationInputError(f"Duplicate query_id {query!r} in answer identities.")
        result[query] = validate_scored_identity(identity, field_name=f"answer[{query}]")
    if not result:
        raise EvaluationInputError("Candidate coverage requires at least one query molecule.")
    return result


def _score_items(scores: Iterable[QueryScore]) -> tuple[QueryScore, ...]:
    items = tuple(scores)
    if not items:
        raise EvaluationInputError("Metrics require at least one query molecule.")
    seen: set[str] = set()
    for item in items:
        if not isinstance(item, QueryScore):
            raise EvaluationInputError("Metrics require QueryScore values.")
        _validate_query_id(item.query_id)
        validate_scored_identity(item.answer_identity, field_name="answer_identity")
        if item.query_id in seen:
            raise EvaluationInputError(
                f"Duplicate query_id {item.query_id!r}; score once per molecule."
            )
        if not math.isfinite(item.reciprocal_rank) or not 0 <= item.reciprocal_rank <= 1:
            raise EvaluationInputError(f"Invalid reciprocal rank for {item.query_id!r}.")
        seen.add(item.query_id)
    return items


def _validated_hit_ks(hit_ks: Sequence[int]) -> tuple[int, ...]:
    result = tuple(hit_ks)
    if not result or any(not isinstance(rank, int) or rank <= 0 for rank in result):
        raise EvaluationInputError("hit_ks must contain positive integer ranks.")
    if len(set(result)) != len(result):
        raise EvaluationInputError("hit_ks must not contain duplicate ranks.")
    return result


def _survival_flags(
    items: Sequence[QueryScore], survived: Mapping[str, bool] | Iterable[bool]
) -> dict[str, bool]:
    if isinstance(survived, Mapping):
        expected = {item.query_id for item in items}
        if set(survived) != expected:
            raise EvaluationInputError("Candidate-survival keys must match scored query ids exactly.")
        return {query_id: bool(value) for query_id, value in survived.items()}
    flags = tuple(survived)
    if len(flags) != len(items):
        raise EvaluationInputError("Candidate-survival sequence must align with score count.")
    return {item.query_id: bool(flag) for item, flag in zip(items, flags, strict=True)}


def _metric_map(
    values: Mapping[str, float] | Iterable[QueryScore], *, name: str
) -> dict[str, float]:
    if isinstance(values, Mapping):
        result = {str(query_id): float(value) for query_id, value in values.items()}
        if len(result) != len(values):
            raise EvaluationInputError(f"{name} contains colliding string query ids.")
    else:
        result = {item.query_id: item.reciprocal_rank for item in _score_items(values)}
    for query_id, value in result.items():
        _validate_query_id(query_id)
        if not math.isfinite(value) or not 0 <= value <= 1:
            raise EvaluationInputError(f"{name}[{query_id!r}] must be a finite MRR contribution in [0, 1].")
    return result
