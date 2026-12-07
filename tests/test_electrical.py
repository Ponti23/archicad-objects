"""Check AU Electrical schedule cases with AC20 after building."""

from family_probe import check_family


CASES = (
    ({'elementType': 'GPO single'}, 'GPO1|100 x 100 x 50'),
    ({'elementType': 'GPO double'}, 'GPO2|100 x 100 x 50'),
    ({'elementType': 'GPO weatherproof'}, 'GPO-WP|100 x 100 x 50'),
    ({'elementType': 'Downlight'}, 'DL|100 x 100 x 50'),
    ({'elementType': 'Batten'}, 'BL|100 x 100 x 50'),
    ({'elementType': 'Pendant'}, 'PL|100 x 100 x 50'),
    ({'elementType': 'Wall light'}, 'WL|100 x 100 x 50'),
    ({'elementType': 'Exhaust fan'}, 'EF|100 x 100 x 50'),
    ({'elementType': 'Ceiling fan'}, 'CF|100 x 100 x 50'),
    ({'elementType': 'Switch 1 gang'}, 'S1|100 x 100 x 50'),
    ({'elementType': 'Switch 2 gang'}, 'S2|100 x 100 x 50'),
    ({'elementType': 'Switch 3 gang'}, 'S3|100 x 100 x 50'),
    ({'elementType': 'Switch 4 gang'}, 'S4|100 x 100 x 50'),
    ({'elementType': 'Switch 2-way'}, 'S2W|100 x 100 x 50'),
    ({'elementType': 'Smoke alarm interconnected'}, 'SA-I|100 x 100 x 50'),
    ({'elementType': 'Data'}, 'DATA|100 x 100 x 50'),
    ({'elementType': 'TV'}, 'TV|100 x 100 x 50'),
    ({'elementType': 'Phone'}, 'TEL|100 x 100 x 50'),
    ({'elementType': 'Meter box'}, 'MB|100 x 100 x 50'),
    ({'elementType': 'Switchboard'}, 'SB|100 x 100 x 50'),
    ({'elementType': 'HWU isolator'}, 'HWU-I|100 x 100 x 50'),
    ({'elementType': 'External light'}, 'EL|100 x 100 x 50'),
)


if __name__ == "__main__":
    check_family('AU Electrical', CASES)
    check_family("AU Electrical Legend", [({}, "0"), ({"qty1": 3, "qty22": 9}, "12")], "str(_total, 1, 0)")
