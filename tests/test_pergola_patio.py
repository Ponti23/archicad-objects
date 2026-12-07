"""Check AU Pergola + Patio with the AC20 GDL interpreter after building."""

from family_probe import check_family


CASES = (
    ({'elementType': 'Flat'}, 'PP-F|6|0|9'),
    ({'elementType': 'Skillion', 'supportType': 'Attached at Y=0'}, 'PP-S|3|10|9'),
    ({'elementType': 'Gable', 'roofCover': 'Polycarbonate', 'slope': 20}, 'PP-G|6|20|9'),
    ({'sizeMode': 'Custom', 'A': 6, 'postSpacing': 2, 'rafterSpacing': 0.5}, 'PP-F|8|0|13'),
)


if __name__ == "__main__":
    check_family('AU Pergola + Patio', CASES, '_code, "|", str(_posts,1,0), "|", str(_pitch,1,0), "|", str(_rafterBays+1,1,0)')
