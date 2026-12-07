"""Check AU Balustrade schedule cases with AC20 after building."""

from family_probe import check_family


CASES = (
    ({'elementType': 'Glass frameless'}, 'BL-GF|2400 x 65 x 1000'),
    ({'elementType': 'Glass semi-framed'}, 'BL-GS|2400 x 65 x 1000'),
    ({'elementType': 'Vertical baluster'}, 'BL-V|2400 x 65 x 1000'),
    ({'elementType': 'Wire'}, 'BL-W|2400 x 65 x 1000'),
    ({'elementType': 'Solid'}, 'BL-S|2400 x 100 x 1000'),
    ({'elementType': 'Glass semi-framed', 'mountType': 'Stair', 'stairRise': -1.15}, 'BL-GS|2400 x 65 x 865'),
)


if __name__ == "__main__":
    check_family('AU Balustrade', CASES)
    check_family("AU Balustrade", [
        ({"elementType": "Vertical baluster"}, "2|79|"),
        ({"elementType": "Vertical baluster", "memberPitch": .35}, "2|203|CHECK 125 mm opening"),
        ({"bottomGap": .125}, "2|125|CHECK 125 mm opening"),
        ({"elementType": "Wire"}, "2|91| REVIEW climbability"),
    ], 'str(_bays,1,0), "|", _gapMM, "|", _review')
