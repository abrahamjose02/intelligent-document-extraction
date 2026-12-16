
import pytest

from src.quality_assessor import (
    calculate_text_quality,
    evaluate_text_quality,
    assess_text_quality
)

from src.schemas import (
    TextQualityMetrics,
    TextQualityPolicy
)


@pytest.mark.parametrize(
    "text, expected_count, expected_alpha, expected_replacement, expected_printable",
    [
        ("Invoice123", 10, 1.0, 0.0, 1.0),
        ("ABC@#$", 6, 0.5, 0.0, 1.0),
        ("ABC\uFFFD", 4, 0.75, 0.25, 1.0),
        ("ABC\x00", 4, 0.75, 0.0, 0.75),
        ("A B C", 5, 1.0, 0.0, 1.0),
        ("", 0, 0.0, 0.0, 0.0),
        ("   ", 0, 0.0, 0.0, 0.0),
        ("A\nB\tC", 5, 1.0, 0.0, 1.0)
    ],
    ids=[
        "alphanumeric_text",
        "symbol_heavy_text",
        "replacement_character",
        "control_character",
        "internal_whitespace",
        "empty_text",
        "whitespace_only",
        "normal_formatting"
    ]
)
def test_calculate_text_quality(
    text,
    expected_count,
    expected_alpha,
    expected_replacement,
    expected_printable
):
    result = calculate_text_quality(text)

    assert result.character_count == expected_count

    assert result.alphanumeric_ratio == pytest.approx(
        expected_alpha
    )

    assert result.replacement_character_ratio == pytest.approx(
        expected_replacement
    )

    assert result.printable_character_ratio == pytest.approx(
        expected_printable
    )


@pytest.mark.parametrize(
    "metric_overrides, expected_acceptable, expected_reasons",
    [
        (
            {},
            True,
            []
        ),
        (
            {"character_count": 49},
            False,
            ["Character count is below the minimum threshold"]
        ),
        (
            {"alphanumeric_ratio": 0.69},
            False,
            ["Alphanumeric ratio is below the minimum threshold"]
        ),
        (
            {"replacement_character_ratio": 0.02},
            False,
            ["Replacement character ratio exceeds the maximum threshold"]
        ),
        (
            {"printable_character_ratio": 0.94},
            False,
            ["Printable character ratio is below the minimum threshold"]
        ),
        (
            {
                "character_count": 10,
                "alphanumeric_ratio": 0.50,
                "replacement_character_ratio": 0.10,
                "printable_character_ratio": 0.80
            },
            False,
            [
                "Character count is below the minimum threshold",
                "Alphanumeric ratio is below the minimum threshold",
                "Replacement character ratio exceeds the maximum threshold",
                "Printable character ratio is below the minimum threshold"
            ]
        ),
        (
            {
                "character_count": 50,
                "alphanumeric_ratio": 0.70,
                "replacement_character_ratio": 0.01,
                "printable_character_ratio": 0.95
            },
            True,
            []
        )
    ],
    ids=[
        "acceptable_quality",
        "insufficient_characters",
        "low_alphanumeric_ratio",
        "high_replacement_ratio",
        "low_printable_ratio",
        "multiple_quality_failures",
        "exact_threshold_boundaries"
    ]
)
def test_evaluate_text_quality(
    metric_overrides,
    expected_acceptable,
    expected_reasons
):
    metric_values = {
        "character_count": 100,
        "alphanumeric_ratio": 0.90,
        "replacement_character_ratio": 0.0,
        "printable_character_ratio": 1.0
    }

    metric_values.update(metric_overrides)

    metrics = TextQualityMetrics(**metric_values)

    policy = TextQualityPolicy()

    result = evaluate_text_quality(metrics, policy)

    assert result.acceptable is expected_acceptable
    assert result.reasons == expected_reasons
    assert result.metrics == metrics


def test_custom_quality_policy():

    policy = TextQualityPolicy(
        min_character_count=10
    )

    result = assess_text_quality(
        "Short invoice text",
        policy
    )

    assert result.acceptable is True
    assert result.reasons == []


def test_empty_text_assessment():

    result = assess_text_quality(
        "",
        TextQualityPolicy()
    )

    assert result.acceptable is False
    assert result.metrics.character_count == 0
    assert len(result.reasons) == 3
