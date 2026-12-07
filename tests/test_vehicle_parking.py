"""Check AU Vehicle + Parking with the AC20 GDL interpreter after building."""

from family_probe import check_family


CASES = (
    ({'elementType': 'B85 car'}, 'VP-85|4910 x 1870 x 1500|'),
    ({'elementType': 'B99 car'}, 'VP-99|5200 x 1940 x 1600|'),
    ({'elementType': 'Ute'}, 'VP-U|5350 x 1920 x 1850|'),
    ({'elementType': 'Bin trolley'}, 'VP-T|750 x 800 x 1100|'),
    ({'elementType': 'Parking bay'}, 'VP-P|5400 x 2400 x 2200|REVIEW AS 2890.1 bay classification and obstructions'),
    ({'elementType': 'Garage clearance'}, 'VP-G|6000 x 3000 x 2200|REVIEW AS 2890.1 bay classification and obstructions'),
    ({'elementType': 'B99 car', 'showBay': 1, 'bayLength': 5}, 'VP-99|5200 x 1940 x 1600|CHECK vehicle exceeds envelope'),
)


if __name__ == "__main__":
    check_family('AU Vehicle + Parking', CASES, '_code, "|", _size, "|", _review')
