"""English recipes for Bistro 2 pictures with Chinese/Japanese lettering (applied by tools/b2/images.py).

English only: boxes, text, fonts and colours. The pictures themselves come from the player's game folder
at build time. Parsed with ast.literal_eval (never executed): only NAME = literal assignments.
Format and ops: see tools/b2/images.py and docs (same as Bistro 1: fill, heal, copy, text, replace, radial,
recolor, checker, line, pixels). Coordinates are pixels in the frame, x0, y0, x1, y1 (exclusive), top-left origin.
Each record carries "sha1" (first 12 hex of the original file).
"""

STYLES = {
    # event pictures shared with Bistro 1 (byte-identical files; recipes reused from Bistro 1)
    "land_sign": {"font": "Arial Black", "px": 20, "width": 5,
                  "color": (156, 0, 49)},
    "rank": {"font": "Small Fonts", "px": 8, "color": (49, 49, 49), "align": "l", "valign": "t"},
    "rank_us": {"base": "rank", "color": (255, 49, 49)},
    "letter": {"font": "Times New Roman", "px": 11, "width": 4, "bold": True, "ss": 4, "angle": 12, "lh": 14,
               "color": (0, 0, 0)},
    "rival_sign": {"font": "Arial", "px": 8, "bold": True, "ss": 4, "threshold": 0.5, "angle": -52,
                   "color": (191, 0, 0)},
    "plan_room": {"font": "Tahoma", "px": 11, "bold": True, "spacing": 2, "color": (0, 0, 0)},
    # title screen (world/logo.DAR): raised copper letters on the bronze plate
    "logo_big": {"font": "Georgia", "px": 92, "bold": True, "ss": 4, "threshold": 0.5,
                 "color": [(255, 231, 214), (255, 156, 49)], "outline": [(99, 49, 33), 2],
                 "shadow": [4, 4, (49, 49, 49)], "fit": True, "min_px": 40},
    "logo_sub": {"font": "Georgia", "px": 36, "bold": True, "ss": 4, "threshold": 0.5,
                 "color": [(255, 231, 214), (255, 156, 49)], "outline": [(99, 49, 33), 2],
                 "shadow": [3, 3, (49, 49, 49)], "fit": True, "min_px": 24},
    # magazine covers (80x100): Arial Black titles, Trebuchet MS Bold headlines (as Bistro 1)
    "mag_big": {"font": "Arial Black", "px": 14, "outline": [(0, 0, 0), 1], "fit": True, "min_px": 9},
    "mag_head": {"font": "Trebuchet MS", "px": 10, "bold": True, "fit": True, "min_px": 8},
    # start-screen splash (world/waei.DAR, 640x480)
    "splash_big": {"font": "Arial Black", "px": 46, "ss": 4, "threshold": 0.5, "color": (0, 0, 0),
                   "fit": True, "min_px": 24},
    "splash_sub": {"font": "Arial", "px": 30, "bold": True, "ss": 4, "threshold": 0.5, "color": (0, 0, 0),
                   "fit": True, "min_px": 16},
    "splash_foot": {"font": "Arial", "px": 18, "bold": True, "ss": 4, "threshold": 0.5, "color": (49, 0, 99),
                    "outline": [(255, 255, 255), 1], "fit": True, "min_px": 12},
}

IMAGES = [
    # ---------------------------------------------------------------- event pictures (same as Bistro 1)
    {"file": "IMAGE/LAND.DAR", "sha1": "f7877d231e1f", "group": "events", "ops": [
        ("heal", (12, 15, 60, 38), {"near": [(156, 0, 49), (206, 0, 49), (156, 49, 49), (191, 0, 0), (239, 0, 0),
                                             (206, 49, 49), (206, 49, 0)], "tol": 24, "grow": 1}),
        ("text", (13, 16, 61, 35), "BISTRO", "land_sign")]},
    # magazine ranking: the player's restaurant in red (names are joke names, romanised/loosely Englished)
    {"file": "IMAGE/RANK.DAR", "sha1": "c35beefe6c1b", "group": "events", "ops": [
        ("heal", (20, 8, 70, 65), {"far": (165, 156, 156), "tol": 45}),
        ("text", (22, 8, 76, 15), "Hello Diner", "rank"),
        ("text", (22, 15, 76, 22), "Pleasure", "rank"),
        ("text", (22, 22, 76, 29), "Iyaan Bakaan", "rank"),
        ("text", (22, 29, 76, 36), "THE BISTRO", "rank_us"),
        ("text", (22, 36, 76, 43), "Kuronpa", "rank"),
        ("text", (22, 43, 76, 50), "Atai-sama", "rank"),
        ("text", (22, 50, 76, 57), "Usohanto", "rank"),
        ("text", (22, 57, 76, 64), "Gourmet Yama", "rank")]},
    # resignation letter: brush kanji on a tilted card
    {"file": "IMAGE/JIHYO.DAR", "sha1": "3871d6a35320", "group": "events", "ops": [
        ("heal", (30, 18, 70, 60), {"far": (255, 231, 214), "tol": 40, "grow": 1}),
        ("text", (20, 16, 72, 62), "Letter of\nResignation", "letter")]},
    # rival restaurant: tiny tilted roof sign (katakana unreadable even in the original; generic English)
    {"file": "IMAGE/RIVAL.DAR", "sha1": "d28472e40e79", "group": "events", "ops": [
        ("heal", (55, 13, 75, 34), {"near": [(191, 0, 0), (206, 49, 0), (255, 206, 0), (255, 255, 0), (206, 99, 0),
                                             (255, 206, 49)], "tol": 10}),
        ("text", (56, 15, 75, 34), "DINER", "rival_sign")]},
    # ---------------------------------------------------------------- floor plans (property viewer)
    # ---------------------------------------------------------------- event pictures (Bistro 2 only, 85x65)
    {"file": "IMAGE/sick.DAR", "sha1": "6ef61e7adca1", "group": "events2", "ops": [  # speech bubble: day off
        ("heal", (2, 2, 15, 17), {"near": (0, 0, 0), "tol": 40}),
        ("text", (1, 3, 17, 18), "OFF", {"font": "Arial", "px": 7, "bold": True, "color": (0, 0, 0)})]},
    {"file": "IMAGE/sisetu.DAR", "sha1": "1b085762b30a", "group": "events2", "ops": [  # amusement park gate
        ("recolor", (21, 8, 66, 20), {"near": [(49, 99, 206), (206, 0, 49), (164, 200, 240), (0, 0, 0), (156, 99, 49)], "tol": 20,
                                       "poly": [[22, 9], [65, 9], [65, 19], [22, 19]]}, (255, 156, 49)),
        ("text", (21, 10, 65, 19), "PSD LAND", {"font": "Arial Black", "px": 9, "fit": True, "min_px": 7,
                                                "color": (49, 99, 206)})]},
    {"file": "IMAGE/TV.DAR", "sha1": "8e762eeefec4", "group": "events2", "ops": [  # restaurant sign behind
        ("recolor", (0, 0, 35, 12), {"near": [(68, 19, 0), (0, 0, 0), (156, 99, 49)], "tol": 20}, (255, 156, 49)),
        ("text", (0, 0, 35, 12), "BISTRO", {"font": "Arial Black", "px": 11, "fit": True, "min_px": 7,
                                           "color": (68, 19, 0)})]},
    {"file": "IMAGE/gagaga.DAR", "sha1": "2bc96afccd23", "group": "events2", "ops": [  # sign on the building: too small for 6 letters, left blank
        ("recolor", (51, 34, 66, 40), {"near": (0, 0, 0), "tol": 20}, (255, 206, 0))]},
    {"file": "IMAGE/RANKIN.DAR", "sha1": "d799703a23dd", "group": "events2", "ops": [  # ranking card corner
        ("heal", (29, 46, 85, 65), {"far": (255, 173, 132), "tol": 40, "grow": 1,
                                    "poly": [[29, 52], [85, 44], [85, 65], [29, 65]]}),
        ("text", (32, 50, 80, 62), "3. BISTRO", {"font": "Arial", "px": 9, "bold": True, "ss": 4,
                                                     "threshold": 0.5, "angle": 8, "overflow": True,
                                                     "color": (99, 49, 33)})]},
    # ---------------------------------------------------------------- Japan kitchen banner (kit-j1 frame 5)
    {"file": "IMAGE/kit-j1.DAR", "frame": 5, "sha1": "b216ed690e2e", "group": "events2", "ops": [
        ("recolor", (8, 42, 76, 110), {"far": (255, 251, 240), "tol": 30,
                                       "poly": [[9, 43], [74, 92], [74, 108], [9, 58]]}, (255, 251, 240)),
        ("text", (10, 62, 74, 80), "PROSPERITY", {"font": "Tahoma", "px": 11, "bold": True, "ss": 1, "fit": True, "min_px": 7,
                                                  "shear": 0.75, "overflow": True, "color": (0, 0, 0)})]},
    # ---------------------------------------------------------------- magazine covers (80x100)
    {"file": "IMAGE/mg-a.DAR", "sha1": "69aa913a1f82", "group": "covers", "ops": [
        ("heal", (0, 0, 80, 34), {"near": [(206, 0, 49), (239, 0, 0), (206, 49, 49), (156, 49, 99), (255, 49, 49), (255, 99, 49)], "tol": 24, "grow": 1}),
        ("text", (2, 1, 78, 31), "MONTHLY\nTREND", {"base": "mag_big", "px": 15, "lh": 15, "color": (239, 0, 0),
                                                     "outline": [(255, 255, 255), 1]})]},
    {"file": "IMAGE/mg-c.DAR", "sha1": "8c6c5f41d500", "group": "covers", "ops": [
        ("fill", (0, 2, 80, 22), (255, 255, 99)),
        ("text", (1, 2, 79, 22), "TREND\nMONTHLY", {"base": "mag_big", "px": 11, "lh": 10, "color": (140, 0, 0),
                                                     "outline": None}),
        ("heal", (0, 23, 64, 43))]},
    {"file": "IMAGE/mg-f.DAR", "sha1": "76581e1be22a", "group": "covers", "ops": [
        ("heal", (0, 0, 80, 15), {"near": [(99, 99, 206), (49, 99, 206), (49, 49, 156), (49, 49, 99)], "tol": 24,
                                  "grow": 1}),
        ("text", (1, 0, 79, 15), "PARISIENNE", {"base": "mag_big", "color": (99, 99, 206)}),
        ("heal", (0, 28, 64, 49), {"near": [(99, 206, 99), (206, 206, 99), (156, 206, 99), (99, 255, 99)], "tol": 50, "grow": 2})]},
    {"file": "IMAGE/mg-i.DAR", "sha1": "0236ae75c526", "group": "covers", "ops": [
        ("heal", (0, 2, 80, 25), {"near": [(255, 49, 49), (206, 156, 206), (255, 156, 206), (255, 99, 49)],
                                  "tol": 30, "grow": 1}),
        ("text", (1, 4, 79, 24), "BUONA SERA", {"base": "mag_big", "px": 13, "color": (255, 49, 49),
                                                "outline": [(255, 156, 206), 1]}),
        ("heal", (0, 31, 28, 45)),
        ("heal", (51, 33, 80, 45)),
        ("heal", (0, 86, 80, 100)),
        ("text", (2, 88, 78, 99), "ITALY SPECIAL", {"base": "mag_head", "color": (255, 255, 255)})]},
    {"file": "IMAGE/mg-i01.DAR", "sha1": "843a80aa1417", "group": "covers", "ops": [
        ("heal", (0, 2, 80, 25), {"near": [(255, 49, 49), (206, 156, 206), (255, 156, 206), (255, 99, 49)],
                                  "tol": 30, "grow": 1}),
        ("text", (1, 4, 79, 24), "BUONA SERA", {"base": "mag_big", "px": 13, "color": (255, 49, 49),
                                                "outline": [(255, 156, 206), 1]}),
        ("heal", (0, 31, 28, 45)),
        ("heal", (51, 33, 80, 45)),
        ("heal", (0, 86, 80, 100)),
        ("text", (2, 88, 78, 99), "ITALY SPECIAL", {"base": "mag_head", "color": (255, 255, 255)})]},
    {"file": "IMAGE/mg-in.DAR", "sha1": "c91c4c0b4e1a", "group": "covers", "ops": [
        ("heal", (0, 0, 80, 15), {"near": [(99, 99, 206), (156, 156, 206), (206, 206, 255), (156, 156, 255),
                                           (99, 156, 206), (164, 200, 240)], "tol": 20, "grow": 1}),
        ("text", (1, 0, 79, 15), "MAHARAJA", {"base": "mag_big", "color": (99, 99, 206), "outline": None}),
        ("fill", (0, 26, 31, 55), (255, 255, 255)),
        ("heal", (31, 26, 46, 55), {"near": [(99, 206, 99), (99, 156, 99), (192, 220, 192), (206, 255, 206)], "tol": 50, "grow": 2})]},
    {"file": "IMAGE/mg-j.DAR", "sha1": "aa1942919122", "group": "covers", "ops": [
        ("fill", (4, 4, 76, 47), (239, 239, 239)),
        ("fill", (4, 47, 76, 96), (239, 239, 239)),
        ("fill", (76, 47, 80, 99), (239, 239, 239)),
        ("line", (77, 47), (77, 97), (68, 19, 0)),
        ("text", (6, 60, 74, 84), "The Way\nof Tea", {"base": "mag_head", "px": 11, "lh": 11, "color": (49, 156, 206)}),
        ("text", (5, 6, 75, 46), "HAPPY\nJAPON", {"base": "mag_big", "px": 18, "lh": 19, "color": (68, 19, 0),
                                                   "outline": None})]},
    {"file": "IMAGE/mg-k.DAR", "sha1": "06a659812dd6", "group": "covers", "ops": [
        ("heal", (0, 0, 80, 15), {"near": [(156, 255, 0), (156, 206, 49), (156, 255, 49)], "tol": 30, "grow": 1}),
        ("text", (1, 0, 79, 15), "KILIMANJARO", {"base": "mag_big", "color": (156, 255, 0)})]},
    # ---------------------------------------------------------------- Japan town map (day / night / sunset)
    {"file": "IMAGE/m-j-b.DAR", "sha1": "369c659eaabb", "group": "maps", "ops": [
        # neon "the [katakana Bistro]" on the player's building: one orange board, then BISTRO along the wall
        ("board", (518, 0, 604, 72), {"near": [(255, 206, 0), (255, 255, 0), (255, 156, 0), (206, 156, 0),
                                               (255, 206, 49), (206, 99, 0), (255, 156, 49), (255, 255, 99),
                                               (156, 49, 49), (68, 19, 0), (206, 49, 49), (156, 99, 49)],
                                      "tol": 16, "grow": 1, "poly": [[518, 0], [584, 0], [603, 20], [603, 72], [570, 72],
                                                          [518, 20]]}, (255, 156, 0), (156, 49, 49)),
        ("text", (520, 20, 594, 50), "BISTRO", {"font": "Arial Black", "px": 20, "width": 7, "fit": True, "min_px": 12,
                                                "shear": 0.8, "overflow": True, "color": (255, 255, 0),
                                                "outline": [(156, 49, 49), 1]})]},
    {"file": "IMAGE/m-j2-b.DAR", "sha1": "4495d4b46a3d", "group": "maps", "ops": [
        # neon "the [katakana Bistro]" on the player's building: one orange board, then BISTRO along the wall
        ("board", (518, 0, 604, 72), {"near": [(255, 206, 49), (165, 90, 66), (255, 156, 49), (68, 19, 0), (115, 0, 0), (109, 48, 0), (206, 99, 49), (198, 107, 74), (231, 123, 82), (206, 156, 49), (255, 255, 49), (255, 255, 0)],
                                      "tol": 6, "grow": 1, "poly": [[518, 0], [584, 0], [603, 20], [603, 72], [570, 72],
                                                          [518, 20]]}, (206, 99, 49), (68, 19, 0)),
        ("text", (520, 20, 594, 50), "BISTRO", {"font": "Arial Black", "px": 20, "width": 7, "fit": True, "min_px": 12,
                                                "shear": 0.8, "overflow": True, "color": (255, 255, 0),
                                                "outline": [(68, 19, 0), 1]})]},
    {"file": "IMAGE/m-j3-b.DAR", "sha1": "ef6da74f3ca5", "group": "maps", "ops": [
        # neon "the [katakana Bistro]" on the player's building: one orange board, then BISTRO along the wall
        ("board", (518, 0, 604, 72), {"near": [(0, 0, 0), (66, 0, 0), (156, 49, 0), (206, 49, 0), (255, 148, 99), (255, 156, 49), (255, 156, 99), (255, 173, 107), (255, 206, 49), (255, 255, 99), (206, 206, 99), (255, 255, 156), (255, 214, 173), (156, 99, 0)],
                                      "tol": 6, "grow": 1, "poly": [[518, 0], [584, 0], [603, 20], [603, 72], [570, 72],
                                                          [518, 20]]}, (255, 156, 49), (156, 49, 0)),
        ("text", (520, 20, 594, 50), "BISTRO", {"font": "Arial Black", "px": 20, "width": 7, "fit": True, "min_px": 12,
                                                "shear": 0.8, "overflow": True, "color": (255, 255, 156),
                                                "outline": [(156, 49, 0), 1]})]},
    # Japan town map: small vertical shop signs (sushi bar, drugstore, dry cleaner)
    {"file": "IMAGE/m-j-b.DAR", "sha1": "369c659eaabb", "group": "signs", "ops": [  # vertical shop signs
        ("recolor", (72, 12, 85, 57), {"near": [(255, 251, 240), (239, 239, 239)], "tol": 6}, (140, 0, 0)),
        ("text", (71, 12, 86, 57), "D\nR\nY", {"font": "Arial", "px": 10, "bold": True, "ss": 1, "lh": 11, "fit": True, "min_px": 7, "color": (255, 251, 240)}),
        ("recolor", (72, 60, 85, 105), {"near": [(239, 239, 239), (255, 251, 240)], "tol": 6}, (156, 0, 255)),
        ("text", (71, 60, 86, 105), "C\nL\nE\nA\nN", {"font": "Arial", "px": 10, "bold": True, "ss": 1, "lh": 9, "fit": True, "min_px": 7, "color": (255, 251, 240)})]},
    {"file": "IMAGE/m-j-m.DAR", "sha1": "fd752b58e3a6", "group": "signs", "ops": [  # vertical shop signs
        ("recolor", (424, 423, 436, 478), {"near": [(0, 0, 0), (115, 115, 115), (128, 128, 128), (99, 99, 99)], "tol": 30, "grow": 1}, (255, 251, 240)),
        ("text", (423, 423, 437, 478), "S\nU\nS\nH\nI", {"font": "Arial", "px": 10, "bold": True, "ss": 1, "lh": 11, "fit": True, "min_px": 7, "color": (0, 0, 0)}),
        ("recolor", (506, 430, 520, 477), {"near": [(255, 99, 99), (255, 181, 173), (255, 181, 156), (239, 239, 239), (255, 251, 240)], "tol": 30, "grow": 1}, (255, 49, 49)),
        ("text", (505, 430, 521, 477), "D\nR\nU\nG\nS", {"font": "Arial", "px": 10, "bold": True, "ss": 1, "lh": 9, "fit": True, "min_px": 7, "color": (239, 239, 239)})]},
    {"file": "IMAGE/m-j2-m.DAR", "sha1": "079d17621303", "group": "signs", "ops": [  # vertical shop signs
        ("recolor", (424, 423, 436, 478), {"near": [(0, 0, 0), (165, 156, 156), (160, 160, 164), (189, 181, 165), (128, 128, 128), (192, 192, 192), (123, 123, 107)], "tol": 30, "grow": 1}, (255, 251, 240)),
        ("text", (423, 423, 437, 478), "S\nU\nS\nH\nI", {"font": "Arial", "px": 10, "bold": True, "ss": 1, "lh": 11, "fit": True, "min_px": 7, "color": (0, 0, 0)}),
        ("recolor", (506, 430, 520, 477), {"near": [(247, 156, 123), (255, 206, 206), (239, 239, 239), (255, 99, 156), (255, 231, 214)], "tol": 30, "grow": 1}, (255, 49, 49)),
        ("text", (505, 430, 521, 477), "D\nR\nU\nG\nS", {"font": "Arial", "px": 10, "bold": True, "ss": 1, "lh": 9, "fit": True, "min_px": 7, "color": (239, 239, 239)})]},
    {"file": "IMAGE/m-j3-b.DAR", "sha1": "ef6da74f3ca5", "group": "signs", "ops": [  # vertical shop signs
        ("recolor", (72, 12, 85, 57), {"near": [(239, 239, 239), (255, 251, 240), (255, 231, 214)], "tol": 6}, (140, 0, 0)),
        ("text", (71, 12, 86, 57), "D\nR\nY", {"font": "Arial", "px": 10, "bold": True, "ss": 1, "lh": 11, "fit": True, "min_px": 7, "color": (255, 251, 240)}),
        ("recolor", (72, 60, 85, 105), {"near": [(255, 251, 240), (239, 239, 239)], "tol": 6}, (99, 49, 33)),
        ("text", (71, 60, 86, 105), "C\nL\nE\nA\nN", {"font": "Arial", "px": 10, "bold": True, "ss": 1, "lh": 9, "fit": True, "min_px": 7, "color": (255, 251, 240)})]},
    {"file": "IMAGE/m-j3-m.DAR", "sha1": "0b6a5fc32126", "group": "signs", "ops": [  # vertical shop signs
        ("recolor", (424, 423, 436, 478), {"near": [(68, 19, 0), (49, 49, 49)], "tol": 30, "grow": 1}, (99, 99, 99)),
        ("text", (423, 423, 437, 478), "S\nU\nS\nH\nI", {"font": "Arial", "px": 10, "bold": True, "ss": 1, "lh": 11, "fit": True, "min_px": 7, "color": (68, 19, 0)}),
        ("recolor", (506, 430, 520, 477), {"near": [(66, 66, 66), (115, 115, 115)], "tol": 30, "grow": 1}, (68, 19, 0)),
        ("text", (505, 430, 521, 477), "D\nR\nU\nG\nS", {"font": "Arial", "px": 10, "bold": True, "ss": 1, "lh": 9, "fit": True, "min_px": 7, "color": (115, 115, 115)})]},
    # ---------------------------------------------------------------- title screen
    {"file": "world/logo.DAR", "sha1": "e5009c6a8899", "group": "logo", "ops": [
        # refill the whole bronze plate (inside its rim) with its own grain, then redraw all lettering inside it
        ("speckle", (44, 140, 600, 332), {"poly": [[50, 232], [70, 210], [110, 192], [160, 175], [240, 156],
                                                    [320, 150], [400, 156], [480, 175], [530, 192], [570, 210],
                                                    [590, 232], [590, 327], [50, 327]]},
         (574, 228, 591, 324)),
        ("text", (112, 184, 476, 262), "THE BISTRO", "logo_big"),
        ("text", (484, 190, 568, 266), "2", "logo_big"),
        ("text", (96, 272, 544, 322), "~ Challenge the World!! ~", "logo_sub")]},
    # ---------------------------------------------------------------- start screen (publisher splash)
    {"file": "world/waei.DAR", "sha1": "8c08d6b85531", "group": "splash", "ops": [
        ("heal", (176, 236, 452, 345), {"near": (0, 0, 0), "tol": 150, "grow": 1}),
        ("text", (150, 240, 490, 298), "WAEI INTERNATIONAL", "splash_big"),
        ("text", (150, 300, 490, 342), "The Best in Leisure Software", "splash_sub"),
        ("heal", (160, 394, 482, 424), {"far": (206, 156, 255), "tol": 60, "grow": 1}),
        ("text", (150, 395, 490, 423), "Welcome to the Waei game site", "splash_foot")]},
]

# Hand-made pixel letters for the 16-colour EXE icons (too small for any TrueType font).
PIXEL_FONTS = {
    "icon9n": {
        "B": ["##.", "#.#", "#.#", "#.#", "##.", "#.#", "#.#", "#.#", "##."],
        "I": ["#", "#", "#", "#", "#", "#", "#", "#", "#"],
        "S": [".##", "#..", "#..", "#..", ".#.", "..#", "..#", "..#", "##."],
        "T": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", ".#."],
        "R": ["##.", "#.#", "#.#", "#.#", "##.", "#.#", "#.#", "#.#", "#.#"],
        "O": [".#.", "#.#", "#.#", "#.#", "#.#", "#.#", "#.#", "#.#", ".#."],
        "2": [".#.", "#.#", "..#", "..#", ".#.", "#..", "#..", "#..", "###"],
    },
    "icon4n": {
        "B": ["##.", "###", "#.#", "##."],
        "2": ["##.", "..#", ".#.", "###"],
    },
}

# bistro2.exe RT_ICON images (program icon; 32x32 = ids 1 and 7, 16x16 = ids 2 and 8, identical pairs):
# the katakana on the sign becomes BISTRO2 / B2.
ICONS = [
    {"id": 1, "sha1": "46f6a827c1d1", "ops": [
        ("recolor", (3, 11, 29, 13), {"near": (128, 0, 0), "tol": 10}, (255, 255, 0)),
        ("recolor", (2, 13, 30, 21), {"near": (128, 0, 0), "tol": 10}, (255, 255, 0)),
        ("pixels", 4, 12, "BISTRO2", "icon9n", (128, 0, 0))]},
    {"id": 7, "sha1": "46f6a827c1d1", "ops": [
        ("recolor", (3, 11, 29, 13), {"near": (128, 0, 0), "tol": 10}, (255, 255, 0)),
        ("recolor", (2, 13, 30, 21), {"near": (128, 0, 0), "tol": 10}, (255, 255, 0)),
        ("pixels", 4, 12, "BISTRO2", "icon9n", (128, 0, 0))]},
    {"id": 2, "sha1": "4571694d3572", "ops": [
        ("recolor", (1, 6, 15, 10), {"near": (128, 0, 0), "tol": 10}, (255, 255, 0)),
        ("pixels", 4, 6, "B2", "icon4n", (128, 0, 0))]},
    {"id": 8, "sha1": "4571694d3572", "ops": [
        ("recolor", (1, 6, 15, 10), {"near": (128, 0, 0), "tol": 10}, (255, 255, 0)),
        ("pixels", 4, 6, "B2", "icon4n", (128, 0, 0))]},
]

# bistro2.exe RT_BITMAP images (8-bit): bitmap 180 (80x100, black uniform picture) says "Sharp in black".
BITMAPS = [
    {"id": 180, "sha1": "cb7949ca3d0a", "ops": [
        ("recolor", (3, 77, 78, 97), {"near": (0, 0, 0), "tol": 20}, (255, 0, 128)),
        ("text", (2, 78, 78, 97), "Sharp in Black", {"font": "Arial", "px": 11, "bold": True, "ss": 1, "fit": True,
                                                     "min_px": 8, "color": (0, 0, 0)})]},
]
