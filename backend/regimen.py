"""Literal instruction fragments; no inferred doses or clinical equivalence."""
import re
from decimal import Decimal

DOSE = re.compile(r'\b(?:take|use|inject|inhale|apply)\s+((?:\d+(?:\.\d+)?|one|two|three|four|half)\s+(?:tablets?|capsules?|mL|puffs?|drops?|units?))\b', re.I)
DURATION = re.compile(r'\b(?:for\s+\d+\s+(?:days?|weeks?|months?)|until\s+[^|.;]+)', re.I)
COMPLEX = re.compile(r'\b(?:then|taper|reduce|decrease|increase|alternate|alternating|every other|except|hold|stop|discontinue|as needed|prn|when|if|with|before|after|maximum|up to|not exceed)\b', re.I)

def instruction_fragments(text):
    dose = DOSE.search(text or '')
    duration = DURATION.search(text or '')
    return {'dose_raw': dose[1] if dose else None, 'duration_raw': duration[0] if duration else None,
            'regimen_raw': text.strip() if text and COMPLEX.search(text) else None}

def normalized_dose(value):
    match = re.fullmatch(r'\s*(\d+(?:\.\d+)?|one|two|three|four|half)\s+(tablets?|capsules?|ml|puffs?|drops?|units?)\s*', value or '', re.I)
    if not match:
        return None, None
    numbers = {'one':'1', 'two':'2', 'three':'3', 'four':'4', 'half':'0.5'}
    quantity = Decimal(numbers.get(match[1].lower(), match[1]))
    if quantity <= 0:
        return None, None
    unit = match[2].lower()
    if unit != 'ml':
        unit = unit.removesuffix('s')
    return format(quantity.normalize(), 'f'), unit

def normalized_duration(value):
    match = re.fullmatch(r'for\s+(\d+)\s+(days?|weeks?)', (value or '').strip(), re.I)
    if not match or int(match[1]) <= 0:
        return None
    return str(int(match[1]) * (7 if match[2].lower().startswith('week') else 1)) + ' days'

def normalized_concentration(value):
    match = re.fullmatch(r'\s*(\d+(?:\.\d+)?)\s*(mcg|mg|g)\s*/\s*(\d+(?:\.\d+)?)?\s*ml\s*', value or '', re.I)
    if not match:
        return None
    numerator, denominator = Decimal(match[1]), Decimal(match[3] or '1')
    if numerator <= 0 or denominator <= 0:
        return None
    # Decimal division may round recurring ratios; never use this display value
    # as an equality key. Concentration reconciliation remains uncertain.
    scale = {'mcg':Decimal('.001'), 'mg':Decimal('1'), 'g':Decimal('1000')}[match[2].lower()]
    return f'{format((numerator * scale).normalize(), "f")} mg / {format(denominator.normalize(), "f")} mL'
