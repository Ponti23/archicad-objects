"""Check AU Stair with the AC20 GDL interpreter after building."""

from family_probe import check_family


CASES = (
    ({'elementType': 'Straight'}, 'ST-S|640|Within selected limits'),
    ({'elementType': 'L landing'}, 'ST-L|640|Within selected limits'),
    ({'elementType': 'U landing'}, 'ST-U|640|Within selected limits'),
    ({'elementType': 'Quarter-turn winders'}, 'ST-W|640|Within selected limits'),
    ({'going': 0.2}, 'ST-S|560|CHECK NCC riser, going or 2R+G'),
)


if __name__ == "__main__":
    check_family('AU Stair', CASES, '_code, "|", str(_stride*1000,1,0), "|", _review')
