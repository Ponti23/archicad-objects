"""Check AU Bathroom Accessory with the AC20 GDL interpreter after building."""

from family_probe import check_family


CASES = (
    ({'elementType': 'Towel rail'}, 'BA-T|600 x 75 x 50|'),
    ({'elementType': 'Robe hook'}, 'BA-H|45 x 45 x 65|'),
    ({'elementType': 'Toilet roll holder'}, 'BA-R|160 x 90 x 120|'),
    ({'elementType': 'Mirror'}, 'BA-M|600 x 25 x 750|'),
    ({'elementType': 'Shaving cabinet'}, 'BA-C|750 x 150 x 750|'),
    ({'elementType': 'Shower niche'}, 'BA-N|600 x 100 x 300|'),
    ({'elementType': 'Straight grab rail', 'sizeMode': 'Custom', 'B': 0.09}, 'BA-G|600 x 90 x 50|REVIEW AS 1428.1 fixture layout and mounting'),
    ({'elementType': 'Angled grab rail', 'sizeMode': 'Custom', 'B': 0.09, 'A': 0.45, 'ZZYZX': 0.45}, 'BA-A|450 x 90 x 450|REVIEW AS 1428.1 fixture layout and mounting'),
    ({'elementType': 'L grab rail', 'sizeMode': 'Custom', 'B': 0.09, 'A': 0.6, 'ZZYZX': 0.45}, 'BA-L|600 x 90 x 450|REVIEW AS 1428.1 fixture layout and mounting'),
    ({'elementType': 'Straight grab rail', 'barDiameter': 0.05}, 'BA-G|600 x 75 x 50|CHECK AS 1428.1 grip or wall clearance'),
)


if __name__ == "__main__":
    check_family('AU Bathroom Accessory', CASES, '_code, "|", _size, "|", _review')
