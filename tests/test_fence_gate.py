"""Check AU Fence + Gate schedule cases with AC20 after building."""

from family_probe import check_family


CASES = (
    ({'elementType': 'Profiled steel panel'}, 'F-ST|4800 x 100 x 1800'),
    ({'elementType': 'Timber paling'}, 'F-TP|4800 x 100 x 1800'),
    ({'elementType': 'Pool fence'}, 'F-P|4800 x 55 x 1200'),
    ({'elementType': 'Slat screen'}, 'F-SL|4800 x 90 x 1800'),
)


if __name__ == "__main__":
    check_family('AU Fence + Gate', CASES)
    check_family("AU Fence + Gate", [
        ({"gateType": "Single"}, "Single|950|2|"),
        ({"gateType": "Double", "gateWidth": 2, "postSpacing": .9}, "Double|2000|4|"),
        ({"gateType": "Sliding", "gatePosition": 100}, "Sliding|950|2|"),
        ({"gateType": "Sliding", "gatePosition": 0}, "Sliding|950|2| / CHECK sliding runback"),
        ({"elementType": "Pool fence", "infillGap": .11}, "None|0|2|REVIEW pool NCZ / CHECK gap"),
        ({"elementType": "Pool fence", "sizeMode": "Custom", "ZZYZX": 1.1, "gateType": "Single", "gateGap": .11},
         "Single|950|2|REVIEW pool NCZ / CHECK height / CHECK gap / CHECK gate hardware and operation"),
    ], '_operation, "|", _openingMM, "|", str(_totalBays,1,0), "|", _review')
