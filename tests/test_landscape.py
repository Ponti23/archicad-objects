"""Check AU Landscape with the AC20 GDL interpreter after building."""

from family_probe import check_family


CASES = (
    ({'elementType': 'Tree'}, 'LS-T|5000 x 5000 x 5500|'),
    ({'elementType': 'Shrub'}, 'LS-S|1200 x 1200 x 1000|'),
    ({'elementType': 'Palm'}, 'LS-P|3200 x 3200 x 5000|'),
    ({'elementType': 'Lawn edge'}, 'LS-L|3000 x 90 x 75|'),
    ({'elementType': 'Garden edge'}, 'LS-G|3000 x 150 x 150|'),
    ({'elementType': 'Paving pad'}, 'LS-V|3000 x 2400 x 60|Stack bond'),
    ({'elementType': 'Palm', 'overrideCanopy': 1, 'canopy': 4.2}, 'LS-P|4200 x 4200 x 5000|'),
    ({'elementType': 'Paving pad', 'tilePattern': 'Running bond'}, 'LS-V|3000 x 2400 x 60|Running bond'),
)


if __name__ == "__main__":
    check_family('AU Landscape', CASES, '_code, "|", _size, "|", _pattern')
