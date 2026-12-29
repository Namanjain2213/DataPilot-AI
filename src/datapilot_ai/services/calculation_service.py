
from decimal import Decimal, ROUND_HALF_UP


SUPPORTED_OPERATIONS = {
    "percentage",
    "growth_rate",
    "average",
    "difference",
    "ratio",
    "sum",
}


def calculate_business_metric(
    operation: str,
    values: list[float]
) -> dict:

    operation = operation.strip().lower()

    if operation not in SUPPORTED_OPERATIONS:
        raise ValueError(
            f"Unsupported operation: {operation}"
        )

    if not values:
        raise ValueError(
            "At least one numerical value is required."
        )

    numbers = [
        Decimal(str(value))
        for value in values
    ]

    if not all(number.is_finite() for number in numbers):
        raise ValueError(
            "All values must be finite numbers."
        )

    if operation in {
        "percentage",
        "growth_rate",
        "difference",
        "ratio"
    }:

        if len(numbers) != 2:
            raise ValueError(
                f"{operation} requires exactly two values."
            )

    if operation == "percentage":

        part, total = numbers

        if total == 0:
            raise ValueError(
                "Total cannot be zero."
            )

        result = (part / total) * 100
        unit = "percent"

    elif operation == "growth_rate":

        previous, current = numbers

        if previous <= 0:
            raise ValueError(
                "Previous value must be positive."
            )

        result = (
            (current - previous) / previous
        ) * 100

        unit = "percent"

    elif operation == "average":

        result = sum(numbers) / len(numbers)
        unit = "number"

    elif operation == "difference":

        first, second = numbers

        result = first - second
        unit = "number"

    elif operation == "ratio":

        numerator, denominator = numbers

        if denominator == 0:
            raise ValueError(
                "Denominator cannot be zero."
            )

        result = numerator / denominator
        unit = "ratio"

    elif operation == "sum":

        result = sum(numbers)
        unit = "number"

    rounded_result = result.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    return {
        "operation": operation,
        "input_values": values,
        "result": float(rounded_result),
        "unit": unit
    }


if __name__ == "__main__":

    test_cases = [
        ("percentage", [240350, 311150]),
        ("growth_rate", [92850, 218300]),
        ("growth_rate", [2, 7]),
        ("ratio", [311150, 9]),
        ("average", [92850, 218300]),
        ("difference", [218300, 92850]),
        ("sum", [121550, 84000]),
    ]

    print("\n========== CALCULATION SERVICE ==========")

    for operation, values in test_cases:

        result = calculate_business_metric(
            operation,
            values
        )

        print(f"\nOperation: {operation}")
        print(f"Input: {values}")
        print(f"Result: {result['result']}")
        print(f"Unit: {result['unit']}")
