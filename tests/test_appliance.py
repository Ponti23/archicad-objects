"""Check AU Appliance schedule cases with AC20 after building."""

from family_probe import check_family


CASES = (
    ({'elementType': 'Cooktop gas 600'}, 'CT-G6|600|Gas'),
    ({'elementType': 'Cooktop gas 900'}, 'CT-G9|900|Gas'),
    ({'elementType': 'Cooktop induction 600'}, 'CT-I6|600|Electric'),
    ({'elementType': 'Cooktop induction 900'}, 'CT-I9|900|Electric'),
    ({'elementType': 'Oven under-bench'}, 'OV-U|600|Electric'),
    ({'elementType': 'Oven wall'}, 'OV-W|600|Electric'),
    ({'elementType': 'Rangehood'}, 'RH|900|Electric'),
    ({'elementType': 'Dishwasher'}, 'DW|600|Electric'),
    ({'elementType': 'Fridge space'}, 'FR|900|'),
    ({'elementType': 'Washer front load'}, 'WM-F|600|Electric'),
    ({'elementType': 'Washer top load'}, 'WM-T|600|Electric'),
    ({'elementType': 'Dryer front load'}, 'DR-F|600|Electric'),
    ({'elementType': 'Dryer top load'}, 'DR-T|600|Electric'),
    ({'elementType': 'Washer and dryer stacked'}, 'WD|600|Electric'),
    ({'elementType': 'Microwave'}, 'MW|600|Electric'),
    ({'elementType': 'Fridge space', 'sizeMode': 'Custom', 'A': 1.02}, 'FR|1020|'),
)


if __name__ == "__main__":
    check_family('AU Appliance', CASES, '_code, "|", str(_widthMM, 1, 0), "|", _fuel')
