"""Check AU Site Item with the AC20 GDL interpreter after building."""

from family_probe import check_family


CASES = (
    ({'elementType': 'Round tank'}, 'SI-TR|1382 x 1382 x 2000|3000'),
    ({'elementType': 'Slimline tank'}, 'SI-TS|2500 x 600 x 2000|3000'),
    ({'elementType': 'AC condenser'}, 'SI-AC|900 x 350 x 700|0'),
    ({'elementType': 'Rotary clothesline'}, 'SI-CR|3200 x 3200 x 2000|0'),
    ({'elementType': 'Fold-down clothesline'}, 'SI-CF|2400 x 750 x 1800|0'),
    ({'elementType': 'Letterbox'}, 'SI-LB|320 x 360 x 1050|0'),
    ({'elementType': '120 L wheelie bin'}, 'SI-B1|480 x 550 x 940|120'),
    ({'elementType': '240 L wheelie bin'}, 'SI-B2|580 x 740 x 1060|240'),
    ({'elementType': '360 L wheelie bin'}, 'SI-B3|620 x 860 x 1120|360'),
    ({'elementType': 'Gas meter'}, 'SI-G|440 x 240 x 450|0'),
    ({'elementType': 'External hot water unit'}, 'SI-H|540 x 350 x 750|0'),
    ({'elementType': 'Rainwater head'}, 'SI-R|280 x 220 x 320|0'),
    ({'elementType': 'Slimline tank', 'tankLitres': 6000}, 'SI-TS|5000 x 600 x 2000|6000'),
)


if __name__ == "__main__":
    check_family('AU Site Item', CASES, '_code, "|", _size, "|", str(_capacity,1,0)')
