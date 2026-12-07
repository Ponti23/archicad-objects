"""Check AU Robe with the AC20 GDL interpreter after building."""

from family_probe import check_family


CASES = (
    ({'elementType': 'Built-in robe'}, 'RB-B|1800 x 600 x 2100|Sliding|Shelf and hanging'),
    ({'elementType': 'Linen cupboard'}, 'RB-L|900 x 600 x 2100|Sliding|Shelves'),
    ({'elementType': 'Walk-in module'}, 'RB-W|1200 x 600 x 2100|Open|Double hanging'),
    ({'sizeMode': 'Custom', 'A': 2.4, 'doorStyle': 'Hinged'}, 'RB-B|2400 x 600 x 2100|Hinged|Shelf and hanging'),
)


if __name__ == "__main__":
    check_family('AU Robe', CASES, '_code, "|", _size, "|", _doors, "|", _layout')
