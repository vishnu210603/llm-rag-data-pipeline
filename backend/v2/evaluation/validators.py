from decimal import Decimal, InvalidOperation

def equal(actual, expected):
    if isinstance(expected, str):
        return isinstance(actual, str) and actual.strip().casefold() == expected.casefold()
    if isinstance(actual, bool) or actual is None:
        return False
    try:
        a, b = Decimal(str(actual)), Decimal(str(expected))
        return a.is_finite() and abs(a-b) <= (Decimal('0') if isinstance(expected,int) else Decimal('0.00001'))
    except (InvalidOperation, ValueError, TypeError):
        return False

def validate_rows(rows, columns, expected):
    if len(rows) != len(expected):
        return False, 'Unexpected row count'
    remaining = list(rows)
    for target in expected:
        for i, row in enumerate(remaining):
            normalized = {str(k).lower():v for k,v in row.items()}
            if all(c in normalized and equal(normalized[c],v) for c,v in zip(columns,target)):
                remaining.pop(i)
                break
        else:
            return False, f'Missing expected row: {target}'
    return True, 'Matched expected values (order independent)'
