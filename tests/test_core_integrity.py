"""Consequential integrity fixtures for CASMI experiment 001's local scorer."""

from __future__ import annotations

import math
import unittest

from casmi_exp001.adducts import (
    ADDUCTS,
    REQUIRED_ADDUCTS,
    AdductError,
    get_adduct,
    neutral_mass_from_precursor_mz,
    precursor_mz_from_neutral_mass,
)
from casmi_exp001.evaluation import (
    EvaluationInputError,
    IdentityLeakageError,
    aggregate_molecule_scores,
    assert_no_identity_overlap,
    assert_r3_candidate_absence,
    candidate_coverage,
    candidate_survival_flags,
    deduplicate_scored_identities,
    decompose_mrr_by_candidate_survival,
    paired_bootstrap_mrr_difference,
    score_ranked_identities,
    score_ranked_smiles,
)
from casmi_exp001.normalization import (
    NormalizationCache,
    NormalizationError,
    NormalizerUnavailableError,
    NormalizerVersionError,
    normalize_identity,
    normalize_smiles,
    normalizer_status,
)


ID_A = "AAAAAAAAAAAAAA"
ID_B = "BBBBBBBBBBBBBB"
ID_C = "CCCCCCCCCCCCCC"
ID_D = "DDDDDDDDDDDDDD"


def _has_rdkit() -> bool:
    try:
        normalizer_status()
    except NormalizerUnavailableError:
        return False
    return True


class AdductRoundTripTest(unittest.TestCase):
    def test_every_protocol_adduct_round_trips(self) -> None:
        self.assertEqual(tuple(ADDUCTS.values()), REQUIRED_ADDUCTS)
        neutral_mass = 512.3456789
        for spec in REQUIRED_ADDUCTS:
            with self.subTest(adduct=spec.label):
                mz = precursor_mz_from_neutral_mass(neutral_mass, spec.label)
                self.assertGreater(mz, 0)
                self.assertAlmostEqual(
                    neutral_mass_from_precursor_mz(mz, spec.label), neutral_mass, places=10
                )

    def test_only_listed_adducts_are_accepted(self) -> None:
        with self.assertRaises(AdductError):
            get_adduct("[M+2H]2+")
        with self.assertRaises(AdductError):
            neutral_mass_from_precursor_mz(500.0, "[M+ACN+H]+")


@unittest.skipUnless(_has_rdkit(), "RDKit unavailable in this environment")
class NormalizationIntegrityTest(unittest.TestCase):
    def test_documented_identity_fixture_and_tautomer_equivalence(self) -> None:
        self.assertEqual(
            normalize_identity("CCO", require_official_version=False), "LFQSCWFLJHTTHZ"
        )
        self.assertEqual(
            normalize_identity("CC(=O)C", require_official_version=False),
            normalize_identity("C=C(O)C", require_official_version=False),
        )

    def test_invalid_structure_never_becomes_a_scored_identity(self) -> None:
        with self.assertRaises(NormalizationError):
            normalize_smiles("C1=bad", require_official_version=False)

    def test_version_pin_is_explicit_not_silent(self) -> None:
        status = normalizer_status()
        if status["official_version_match"]:
            normalize_smiles("CCO", require_official_version=True)
        else:
            with self.assertRaises(NormalizerVersionError):
                normalize_smiles("CCO", require_official_version=True)

    def test_streaming_cache_reports_reuse(self) -> None:
        cache = NormalizationCache(require_official_version=False)
        first = cache.normalize("CCO")
        second = cache.normalize("CCO")
        self.assertEqual(first, second)
        self.assertEqual(cache.misses, 1)
        self.assertEqual(cache.hits, 1)

    def test_failed_predicted_smiles_consumes_its_rank_slot(self) -> None:
        score = score_ranked_smiles(
            "raw-smiles-query",
            "CCO",
            ["not-a-smiles", "CCO"],
            require_official_version=False,
        )
        self.assertEqual(score.invalid_prediction_positions, (1,))
        self.assertEqual(score.answer_rank, 2)
        self.assertEqual(score.reciprocal_rank, 0.5)


class ExactMatchMetricsTest(unittest.TestCase):
    def test_duplicate_prediction_slots_are_not_compressed(self) -> None:
        score = score_ranked_identities("q-a", ID_A, [ID_B, ID_A, ID_A])
        self.assertEqual(score.answer_rank, 2)
        self.assertEqual(score.reciprocal_rank, 0.5)
        self.assertEqual(score.ranked_identities, (ID_B, ID_A, ID_A))
        self.assertEqual(deduplicate_scored_identities(score.ranked_identities), (ID_B, ID_A))

    def test_missing_prediction_gets_zero_credit(self) -> None:
        score = score_ranked_identities("q-b", ID_B, None)
        self.assertTrue(score.missing_prediction)
        self.assertIsNone(score.answer_rank)
        self.assertEqual(score.reciprocal_rank, 0.0)

    def test_molecule_level_aggregation_and_coverage(self) -> None:
        hit = score_ranked_identities("q-a", ID_A, [ID_A])
        miss = score_ranked_identities("q-b", ID_B, None)
        metrics = aggregate_molecule_scores([hit, miss])
        self.assertEqual(metrics.n_molecules, 2)
        self.assertEqual(metrics.mrr_at_25, 0.5)
        self.assertEqual(metrics.hit_at[1], 0.5)
        self.assertEqual(metrics.hit_at[25], 0.5)
        self.assertEqual(metrics.n_missing_predictions, 1)
        with self.assertRaises(EvaluationInputError):
            aggregate_molecule_scores([hit, hit])

        answers = {"q-a": ID_A, "q-b": ID_B}
        coverage = candidate_coverage(answers, [ID_A, ID_A, ID_C])
        self.assertEqual(coverage.n_candidate_entries, 3)
        self.assertEqual(coverage.n_unique_candidates, 2)
        self.assertEqual(coverage.n_answers_present, 1)
        self.assertEqual(coverage.coverage, 0.5)
        self.assertEqual(candidate_survival_flags(answers, [ID_A, ID_C]), {"q-a": True, "q-b": False})

    def test_coverage_ranking_identity_and_leakage_invariant(self) -> None:
        hit = score_ranked_identities("q-a", ID_A, [ID_A])
        miss = score_ranked_identities("q-b", ID_B, [ID_C])
        decomposition = decompose_mrr_by_candidate_survival(
            [hit, miss], {"q-a": True, "q-b": False}
        )
        self.assertEqual(decomposition.coverage, 0.5)
        self.assertEqual(decomposition.conditional_mrr_at_25, 1.0)
        self.assertEqual(decomposition.overall_mrr_at_25, 0.5)
        self.assertTrue(
            math.isclose(
                decomposition.coverage * decomposition.conditional_mrr_at_25,
                decomposition.overall_mrr_at_25,
            )
        )
        with self.assertRaises(IdentityLeakageError):
            decompose_mrr_by_candidate_survival([hit], {"q-a": False})

    def test_r2_overlap_and_r3_candidate_absence_assertions(self) -> None:
        assert_no_identity_overlap([ID_A, ID_B], [ID_C, ID_D])
        assert_r3_candidate_absence([ID_A, ID_B], [ID_C, ID_D])
        with self.assertRaises(IdentityLeakageError):
            assert_no_identity_overlap([ID_A, ID_B], [ID_B, ID_C])
        with self.assertRaises(IdentityLeakageError):
            assert_r3_candidate_absence([ID_A], [ID_A, ID_C])

    def test_paired_bootstrap_is_deterministic_and_molecule_paired(self) -> None:
        baseline = {"q-a": 0.0, "q-b": 1.0, "q-c": 0.5}
        comparison = {"q-a": 1.0, "q-b": 0.0, "q-c": 0.5}
        first = paired_bootstrap_mrr_difference(
            baseline, comparison, n_resamples=500, seed=7
        )
        second = paired_bootstrap_mrr_difference(
            dict(reversed(tuple(baseline.items()))),
            dict(reversed(tuple(comparison.items()))),
            n_resamples=500,
            seed=7,
        )
        self.assertEqual(first, second)
        self.assertEqual(first.n_molecules, 3)
        self.assertEqual(first.observed_delta, 0.0)
        self.assertEqual((first.n_improved, first.n_worsened, first.n_tied), (1, 1, 1))
        with self.assertRaises(EvaluationInputError):
            paired_bootstrap_mrr_difference({"q-a": 0.0}, {"q-b": 0.0})
