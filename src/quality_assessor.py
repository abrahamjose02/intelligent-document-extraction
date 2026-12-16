from src.schemas import TextQualityMetrics,TextQualityAssessment,TextQualityPolicy


def calculate_text_quality(
    text: str
) -> TextQualityMetrics:

    character_count = len(text.strip())

    non_whitespace_count = 0
    alphanumeric_count = 0
    replacement_count = 0
    printable_count = 0

    for char in text:
        if char.isspace():
            continue

        non_whitespace_count += 1

        if char.isalnum():
            alphanumeric_count += 1

        if char == "\uFFFD":
            replacement_count += 1

        if char.isprintable():
            printable_count += 1


    alphanumeric_ratio = (
        alphanumeric_count/non_whitespace_count
        if non_whitespace_count else 0.0
    )

    replacement_character_ratio = (
        replacement_count/non_whitespace_count
        if non_whitespace_count else 0.0
    )

    printable_character_ratio = (
        printable_count/non_whitespace_count
        if non_whitespace_count else 0.0
    )

    return TextQualityMetrics(
        character_count=character_count,
        alphanumeric_ratio=alphanumeric_ratio,
        replacement_character_ratio=replacement_character_ratio,
        printable_character_ratio=printable_character_ratio
    )

def evaluate_text_quality(
    metrics: TextQualityMetrics,
    policy: TextQualityPolicy
) -> TextQualityAssessment:

    reasons: list[str] = []

    if metrics.character_count < policy.min_character_count:
        reasons.append(
            "Character count is below the minimum threshold"
        )

    if metrics.alphanumeric_ratio < policy.min_alphanumeric_ratio:
        reasons.append(
            "Alphanumeric ratio is below the minimum threshold"
        )

    if metrics.replacement_character_ratio > policy.max_replacement_character_ratio:
        reasons.append(
            "Replacement character ratio exceeds the maximum threshold"
        )

    if metrics.printable_character_ratio < policy.min_printable_character_ratio:
        reasons.append(
            "Printable character ratio is below the minimum threshold"
        )

    return TextQualityAssessment(
        acceptable=not reasons,
        metrics=metrics,
        reasons=reasons
    )


def assess_text_quality(
    text:str,
    policy:TextQualityPolicy
) -> TextQualityAssessment:
    metrics = calculate_text_quality(text)

    return evaluate_text_quality(metrics,policy)