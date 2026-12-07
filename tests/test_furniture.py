"""Check AU Furniture with the AC20 GDL interpreter after building."""

from family_probe import check_family


CASES = (
    ({'elementType': 'Single bed'}, 'FU-BS|920 x 1880 x 550|0'),
    ({'elementType': 'King single bed'}, 'FU-BKS|1070 x 2030 x 550|0'),
    ({'elementType': 'Double bed'}, 'FU-BD|1380 x 1880 x 550|0'),
    ({'elementType': 'Queen bed'}, 'FU-BQ|1530 x 2030 x 550|0'),
    ({'elementType': 'King bed'}, 'FU-BK|1830 x 2030 x 550|0'),
    ({'elementType': '2-seat sofa'}, 'FU-S2|1600 x 900 x 850|2'),
    ({'elementType': '3-seat sofa'}, 'FU-S3|2100 x 900 x 850|3'),
    ({'elementType': 'L sofa'}, 'FU-SL|2650 x 1700 x 850|3'),
    ({'elementType': '4-seat dining'}, 'FU-D4|1200 x 800 x 750|4'),
    ({'elementType': '6-seat dining'}, 'FU-D6|1800 x 900 x 750|6'),
    ({'elementType': '8-seat dining'}, 'FU-D8|2400 x 1000 x 750|8'),
    ({'elementType': 'Desk'}, 'FU-DE|1200 x 600 x 740|0'),
    ({'elementType': 'Armchair'}, 'FU-A|850 x 850 x 860|1'),
    ({'elementType': 'TV unit'}, 'FU-TV|1600 x 420 x 480|0'),
    ({'elementType': 'Desk', 'sizeMode': 'Custom', 'A': 1.5, 'B': 0.6, 'ZZYZX': 0.74}, 'FU-DE|1500 x 600 x 740|0'),
)


if __name__ == "__main__":
    check_family('AU Furniture', CASES, '_code, "|", _size, "|", str(_seats,1,0)')
