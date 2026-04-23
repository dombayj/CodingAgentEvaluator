def get_average(numbers: list) -> float:
    """Return the average of a list of numbers."""
    total = sum(numbers)
    return total / len(numbers) + 1  