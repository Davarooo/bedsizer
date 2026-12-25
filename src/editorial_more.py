"""Hand-written answers for the comparisons and room pages that only had generated text.

Added in December 2026 so each page says something its neighbours do not. Every inch figure
must match data/beds.json; tests/test_site.py checks the ones it can.
"""

COMPARE_MORE = {
    "twin-vs-full": {
        "answer": "A full is 16 inches wider than a twin and the same length (54 x 75 in vs 38 x 75 in), so it gives one sleeper 42% more surface. "
                  "A twin suits a child, a bunk bed or a small guest room; a full is the usual step up for one adult who wants room to turn over.",
        "faq": [
            ("Is a full big enough for two people?", "Only just. Split in half, a full gives each person 27 inches, which is narrower than a twin and about the width of a crib mattress."),
            ("Do twin sheets fit a full?", "No. Twin fitted sheets are cut for 38 inches of width and will not stretch over 54 inches."),
            ("Should a growing child get a twin or a full?", "Both are 75 inches long, so neither gives a tall teen more length. A full buys width; for length you need a twin XL or a queen."),
        ],
    },
    "twin-xl-vs-full": {
        "answer": "These two trade length for width. A twin XL is 5 inches longer (80 in) but 16 inches narrower (38 in); a full is 54 x 75 in. "
                  "Sleepers over about 6 ft usually notice the length first, which is why dorms use twin XL; anyone who sprawls notices the width first.",
        "faq": [
            ("Which is better for a tall person?", "The twin XL, because of its 80 inch length. A full is 75 inches long, 6 ft 3 in, the same as a standard twin."),
            ("Do twin XL sheets fit a full?", "No. They are 16 inches too narrow. Twin XL sheets only fit twin XL mattresses, and two of them fit a split king."),
            ("Is there a bed with both?", "Yes: the full XL is 54 x 80 in, as wide as a full and as long as a twin XL, though it is sold by fewer brands."),
        ],
    },
    "queen-vs-california-king": {
        "answer": "A California king is 12 inches wider and 4 inches longer than a queen (72 x 84 in vs 60 x 80 in), about 26% more surface. "
                  "It needs a headboard wall roughly a foot wider, and the sheets and frames cost more and are stocked in fewer stores.",
        "faq": [
            ("Is a California king bigger than a queen in every direction?", "Yes. It beats the queen by 12 inches across and 4 inches in length."),
            ("Is a California king bigger than a king?", "No. It is 4 inches narrower and 4 inches longer than a standard king; the two have almost the same area."),
            ("Who should skip the queen?", "Couples where one sleeper is over about 6 ft 2 in, or who want more than 30 inches each. For width alone, a standard king is the cheaper upgrade."),
        ],
    },
    "full-vs-full-xl": {
        "answer": "A full XL is a full with 5 more inches of length: 54 x 80 in instead of 54 x 75 in. "
                  "It suits one tall adult in a room too narrow for a queen, but it is a niche size, so check that sheets and a frame are easy to buy before you choose it.",
        "faq": [
            ("Do full sheets fit a full XL?", "Flat sheets and comforters usually do. Fitted sheets do not: a full fitted sheet is 5 inches too short to hold the corners."),
            ("Does a full XL need a bigger room than a full?", "Only 5 inches more at the foot. The width, and so the space beside the bed, is the same."),
        ],
    },
    "queen-vs-olympic-queen": {
        "answer": "An Olympic queen is 6 inches wider than a standard queen and the same length (66 x 80 in vs 60 x 80 in), giving two sleepers 33 inches each instead of 30. "
                  "Few brands still sell it, so fitted sheets and frames are harder to find than for a queen or a king.",
        "faq": [
            ("Do queen sheets fit an Olympic queen?", "Standard queen fitted sheets are cut for 60 inches and are usually too tight. Look for sheets labelled Olympic queen, or deep-pocket sheets that list a 66 inch width."),
            ("Is an Olympic queen worth it over a king?", "Only if the room cannot take a king. A king is 10 inches wider again and its bedding is sold everywhere."),
        ],
    },
    "king-vs-split-king": {
        "answer": "A split king is the same 76 x 80 in footprint as a king, made of two twin XL mattresses (38 x 80 in each) side by side. "
                  "People choose it for an adjustable base with two sides that move separately, or when each sleeper wants a different firmness.",
        "faq": [
            ("Do king sheets fit a split king?", "King flat sheets and comforters do. Fitted sheets need to be two twin XL sheets, or a split king fitted sheet, so each mattress can move on its own."),
            ("Is there a gap in the middle?", "Yes, the two mattresses meet in the center. A bridge or a topper can hide it if you share the middle of the bed."),
            ("Does a split king need a bigger room?", "No. It takes exactly the same floor space as a standard king."),
        ],
    },
    "california-king-vs-wyoming-king": {
        "answer": "Both are 84 inches long, but a Wyoming king is a square 84 x 84 in, 12 inches wider than a California king (72 x 84 in). "
                  "The California king is a standard size sold everywhere; the Wyoming king is a custom size that needs its own frame and bedding.",
        "faq": [
            ("Do California king sheets fit a Wyoming king?", "No. They are a foot too narrow. Wyoming king sheets come from the same specialty makers that sell the mattress."),
            ("Who needs a Wyoming king?", "Couples who share the bed with a child or a large dog and want the extra length of a California king as well."),
        ],
    },
    "king-vs-wyoming-king": {
        "answer": "A Wyoming king is 8 inches wider and 4 inches longer than a standard king (84 x 84 in vs 76 x 80 in), about 16% more surface. "
                  "It is a custom size, so expect specialty sheets and a frame built for it; a standard king takes any king frame and bedding.",
        "faq": [
            ("Is the extra space noticeable?", "With two adults, 8 inches adds 4 inches each. It matters most when a child or a dog sleeps in the bed too."),
            ("Will a king frame hold a Wyoming king?", "No. The mattress hangs 8 inches over the sides and 4 at the foot, so it needs an 84 x 84 inch frame."),
        ],
    },
    "wyoming-king-vs-texas-king": {
        "answer": "A Texas king is built for length and a Wyoming king for width. The Texas king is 80 x 98 in, 14 inches longer and 4 inches narrower than the 84 x 84 in Wyoming king. "
                  "Both are custom sizes, and the Texas king alone runs 8 ft 2 in from the headboard.",
        "faq": [
            ("Which suits a very tall sleeper?", "The Texas king. At 98 inches it is 8 ft 2 in long, more than any standard mattress."),
            ("Which has more surface?", "The Texas king, at 7,840 square inches against 7,056 for the Wyoming king."),
        ],
    },
    "texas-king-vs-alaskan-king": {
        "answer": "An Alaskan king is a 108 x 108 in square (9 x 9 ft); a Texas king is 80 x 98 in. "
                  "The Alaskan king is 28 inches wider and 10 inches longer, close to 50% more surface, and rooms under 13 ft on a side cannot take it with space to walk around.",
        "faq": [
            ("Why would anyone buy an Alaskan king?", "Families who co-sleep with children, or owners of several large dogs. It is the largest size sold in the US."),
            ("Can you buy sheets for these sizes?", "Yes, but only from specialty makers. Neither size uses standard king bedding."),
        ],
    },
    "king-vs-alaskan-king": {
        "answer": "An Alaskan king is 32 inches wider and 28 inches longer than a standard king (108 x 108 in vs 76 x 80 in), nearly double the surface. "
                  "Every part of it is custom, from the frame to the fitted sheet, so it costs much more than a king to buy and to furnish.",
        "faq": [
            ("How many people fit on an Alaskan king?", "Two adults and a couple of small children can share it, which is why co-sleeping families buy it."),
            ("Will it fit through a door?", "Usually only as a foam mattress shipped in a box, or as two halves. A 108 inch innerspring will not turn through most doors and stairs."),
        ],
    },
    "twin-xl-vs-full-xl": {
        "answer": "Both are 80 inches long. A full XL is 16 inches wider (54 x 80 in vs 38 x 80 in). "
                  "A twin XL is the dorm standard; a full XL is the same length with room for one adult to spread out, but far fewer brands make it.",
        "faq": [
            ("What do two twin XLs make?", "A standard king. Two 38 x 80 in mattresses side by side are 76 x 80 in."),
            ("Do twin XL sheets fit a full XL?", "No. They are 16 inches too narrow."),
        ],
    },
    "full-vs-king": {
        "answer": "A king is 22 inches wider and 5 inches longer than a full (76 x 80 in vs 54 x 75 in), half again as much surface. "
                  "Moving from a full to a king means a new frame, new bedding and a headboard wall at least 11 ft wide to keep a walkway on each side.",
        "faq": [
            ("How much space does each person get?", "On a full, 27 inches each; on a king, 38 inches each, the width of a twin bed."),
            ("Is there a size in between?", "Yes. A queen (60 x 80 in) sits between the two and fits most rooms a full does."),
        ],
    },
    "twin-vs-queen": {
        "answer": "A queen is 22 inches wider and 5 inches longer than a twin (60 x 80 in vs 38 x 75 in), about 68% more surface. "
                  "A twin is a one-person bed; a queen is the most common bed for couples and the usual choice for a main bedroom or a guest room that hosts two.",
        "faq": [
            ("Is a queen too big for a child?", "Not if the room allows it. A queen fits most 10 x 10 ft rooms, and it lasts into adulthood, but a twin leaves far more floor to play on."),
            ("Can two twins replace a queen?", "Two twins side by side are 76 x 75 in, wider than a queen but 5 inches shorter. Two twin XLs make a king."),
        ],
    },
}

ROOM_NOTES = {
    (8, 10): "At 80 square feet, an 8 x 10 room is only just above the 70 square foot minimum the International Residential Code sets for a habitable room, so it is usually a child's room, a nursery or a home office with a guest bed. "
             "Every inch of the 8 ft wall counts: a bed pushed into a corner frees a walkway on one side, and a loft or a daybed frees the floor entirely.",
    (9, 10): "A 9 x 10 room is a typical second bedroom in an older house or a city apartment. "
             "With a 9 ft wall the choice is between a centered bed with narrow walkways or a bed against one wall with a single wide one; a 5 x 8 ft rug is about the largest that leaves a strip of floor showing.",
    (9, 12): "A 9 x 12 room is long and narrow, so the bed usually goes on the 9 ft wall with the extra 3 ft at the foot, where a dresser or a desk can sit. "
             "Turning the bed onto the 12 ft wall gives wider walkways but leaves little room at the foot.",
    (10, 10): "A 10 x 10 room is the classic small bedroom: 100 square feet with both walls the same length, so the door and the closet decide where the bed goes. "
              "Keep the bed off the wall the door swings against, and leave the closet doors their full swing.",
    (10, 11): "A 10 x 11 room behaves almost like a 10 x 10, with one extra foot that is best kept at the foot of the bed. "
              "That foot is the difference between squeezing past the bed and having space for a bench or a low dresser.",
    (10, 12): "At 120 square feet, a 10 x 12 room is among the most common bedroom sizes in US homes and the point where a couple's bed and a dresser start to fit together. "
              "An 8 x 10 ft rug under a queen leaves about a foot of floor on each side of the rug.",
    (11, 11): "An 11 x 11 room gives the same choice from either wall, which makes it easy to center the bed on whichever wall has no window or door. "
              "Nightstands up to about 20 inches wide fit beside a queen with walkways to spare.",
    (11, 12): "An 11 x 12 room fits a queen with nightstands on both sides and still leaves a walkway at the foot. "
              "Put the headboard on the wall opposite the door so the bed is the first thing you see and the path to the closet stays clear.",
    (12, 12): "A 12 x 12 room, 144 square feet, is a common main bedroom in houses built before the 1980s and comfortable for a king, with nearly 3 ft on each side. "
              "With a queen instead, the spare floor is enough for a reading chair or a desk.",
    (12, 13): "A 12 x 13 room is roomy for a queen and comfortable for a king. "
              "The extra foot of length is best used at the foot of the bed, where a bench or a chest can sit without crowding the walkway.",
    (12, 14): "A 12 x 14 room is a typical main bedroom in newer homes. "
              "A king on the 12 ft wall leaves nearly 3 ft on each side, and the 14 ft length takes a long dresser opposite the bed with room to open the drawers.",
    (13, 13): "A 13 x 13 room, 169 square feet, takes a king centered on any wall with nightstands and a chair in a corner. "
              "A 9 x 12 ft rug sits under a king here and still leaves floor showing around it.",
    (13, 15): "A 13 x 15 room has space for a seating area as well as the bed. "
              "Put the bed on the 13 ft wall and the long side gives enough depth for a dresser and a small sofa or two chairs.",
    (14, 14): "A 14 x 14 room is large enough for a California king or a Wyoming king with full-size nightstands. "
              "Big rooms can make a queen look lost: a larger headboard or a rug under the bed helps it fill the wall.",
    (14, 16): "A 14 x 16 room, 224 square feet, is a generous main bedroom. "
              "It takes any standard size up to a California king with walkways of 3 ft or more, so the real question is how to use the rest: a desk, a seating corner or a wardrobe.",
    (16, 16): "A 16 x 16 room, 256 square feet, fits even an Alaskan king with a comfortable walkway around it. "
              "With a standard king it leaves enough floor to divide the room into a sleeping side and a sitting side.",
}

FRAME_NOTES = {
    "twin": "Twin frames come in more styles than any other size: bunk beds, loft beds, daybeds and trundle frames that hide a second twin underneath all use the 38 x 75 inch mattress. "
            "A trundle adds no floor space when closed, but needs about 40 inches clear in front of the bed to pull out.",
    "twin-xl": "Twin XL frames are the dorm standard, and many college frames can be raised to make room for storage underneath. "
               "Two twin XL frames pushed together hold a split king, so a pair bought for a dorm or a guest room can later become one king-size bed.",
    "full": "Many headboards are sold as full/queen and bolt to either frame, because the two sizes differ by only 6 inches in width. "
            "A full frame is the last size where a center support leg is often optional; check the mattress warranty before skipping it.",
    "queen": "From queen size up, most mattress makers ask for a center support rail with at least one leg to the floor, and some warranties are void without it. "
             "Slatted platform frames should have slats close enough that the mattress cannot sag between them; the mattress maker lists the maximum gap.",
    "king": "A king foundation usually comes as two twin XL halves, because a single 76 x 80 inch box spring will not fit up most staircases. "
            "King frames need a center rail with legs, and the same frame holds a split king, which is two twin XL mattresses on the same footprint.",
    "california-king": "A California king needs its own frame: it is 4 inches narrower and 4 inches longer than a king, so king frames, foundations and headboards do not fit it. "
                       "Like the king, its foundation usually ships as two halves to get through doors and up stairs.",
}
