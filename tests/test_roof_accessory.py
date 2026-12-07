"""Check AU Roof Accessory schedule cases with AC20 after building."""

from family_probe import check_family


CASES = (
    ({'elementType': 'Solar HWU'}, 'SHW|0|2000 x 1900'),
    ({'elementType': 'Heat-pump HWU'}, 'HPW|0|650 x 650'),
    ({'elementType': 'Skylight fixed'}, 'SK-F|0|780 x 1180'),
    ({'elementType': 'Skylight vented'}, 'SK-V|0|780 x 1180'),
    ({'elementType': 'Skylight tube'}, 'SK-T|0|400 x 400'),
    ({'elementType': 'Whirlybird'}, 'WB|0|450 x 450'),
    ({'elementType': 'Roof vent'}, 'RV|0|400 x 450'),
    ({'elementType': 'Evaporative cooler'}, 'EC|0|1100 x 1100'),
    ({}, 'PV|6|3452 x 3352'),
    ({'panelRows': 3, 'panelColumns': 2, 'panelOrientation': 'Landscape', 'panelTilt': 0, 'panelGap': 0.02}, 'PV|6|3464 x 3442'),
)


if __name__ == "__main__":
    check_family('AU Roof Accessory', CASES, '_code, "|", str(_panelCount,1,0), "|", _footprint')
