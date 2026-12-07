"""Check AU Sanitary schedule cases with AC20 after building."""

from family_probe import check_family


CASES = (
    ({'elementType': 'WC close-coupled'}, 'WC-CC|380 x 680 x 800'),
    ({'elementType': 'WC wall-faced'}, 'WC-WF|380 x 650 x 800'),
    ({'elementType': 'WC wall-hung'}, 'WC-WH|370 x 550 x 450'),
    ({'elementType': 'Basin vanity top'}, 'BA-V|600 x 480 x 150'),
    ({'elementType': 'Basin wall'}, 'BA-W|500 x 420 x 160'),
    ({'elementType': 'Basin semi-recessed'}, 'BA-S|550 x 440 x 180'),
    ({'elementType': 'Shower tray'}, 'SH-T|900 x 900 x 50'),
    ({'elementType': 'Shower tiled'}, 'SH-F|900 x 1200 x 20'),
    ({'elementType': 'Bath built-in'}, 'BT-B|1700 x 750 x 550'),
    ({'elementType': 'Bath freestanding'}, 'BT-F|1700 x 800 x 580'),
    ({'elementType': 'Bath corner'}, 'BT-C|1400 x 1400 x 550'),
    ({'elementType': 'Laundry trough'}, 'LT|600 x 500 x 300'),
    ({'elementType': 'Kitchen sink single'}, 'KS-1|600 x 480 x 200'),
    ({'elementType': 'Kitchen sink 1 3/4'}, 'KS-175|900 x 480 x 200'),
    ({'elementType': 'Kitchen sink double'}, 'KS-2|1160 x 500 x 200'),
    ({'elementType': 'Kitchen sink 1 3/4', 'sizeMode': 'Custom', 'A': 1.2, 'B': 0.52, 'ZZYZX': 0.21, 'drainerSide': 'Left'}, 'KS-175|1200 x 520 x 210'),
)


if __name__ == "__main__":
    check_family('AU Sanitary', CASES)
