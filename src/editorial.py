"""Hand-written answers and FAQs for the pages that target the biggest searches.

Keys are page slugs under /compare/. Every number here must match data/beds.json;
tests/test_site.py checks the inch figures it can.
"""

EDITORIAL = {
    "queen-vs-king": {
        "answer": "A king is 16 inches wider than a queen and exactly the same length (80 in). "
                  "Two people get about 30 inches each on a queen and 38 inches each on a king. "
                  "Pick the king only if the headboard wall is at least 11 ft; on a 10 ft wall it leaves 22 inches on each side, less than two feet to walk past.",
        "faq": [
            ("Is a king just two queens?", "No. A standard king (76 x 80 in) is the same as two twin XL mattresses side by side (38 x 80 in each). Two queens would be 120 inches wide."),
            ("Do queen sheets fit a king?", "No. Queen sheets are made for 60 inches of width and will not stretch over 76 inches."),
            ("Will a king fit in a 10x12 room?", "It fits, but with the headboard on the 10 ft wall it leaves 22 inches on each side, under the 24 inches most people need to walk and make the bed. A queen leaves 30 inches."),
            ("Which one is more popular?", "The queen. It is the most common size for couples because it fits most bedrooms and costs less, along with its bedding."),
        ],
    },
    "full-vs-queen": {
        "answer": "A queen is 6 inches wider and 5 inches longer than a full (60 x 80 in vs 54 x 75 in). "
                  "For one sleeper a full is enough; for two, a full gives each person 27 inches, about the width of a crib mattress, so most couples are happier on a queen.",
        "faq": [
            ("Is a full the same as a double?", "Yes. Full and double are two names for the same 54 x 75 inch mattress."),
            ("Can two adults sleep on a full?", "They can, but each gets 27 inches of width. A queen gives each person 30 inches and 5 more inches of length, which matters for anyone taller than about 5 ft 9 in."),
            ("Do full sheets fit a queen?", "No. Full sheets are 6 inches too narrow and 5 inches too short for a queen."),
            ("What room size do I need?", "Both fit comfortably in a 10 x 10 ft room with the headboard on a 10 ft wall: a full leaves 33 inches on each side and a queen leaves 30."),
        ],
    },
    "twin-vs-twin-xl": {
        "answer": "A twin XL is 5 inches longer than a twin and the same width (38 x 80 in vs 38 x 75 in). "
                  "That extra length is the whole difference: it fits teens and adults taller than about 5 ft 9 in, and it is the standard size in US college dorms.",
        "faq": [
            ("Do twin sheets fit a twin XL?", "Fitted sheets don't: they are 5 inches too short. Flat sheets and comforters usually work."),
            ("Why do colleges use twin XL?", "Dorm rooms are narrow, and the extra 5 inches of length fits adult students without taking more width."),
            ("Do two twin XLs make a king?", "Yes. Two twin XLs side by side measure 76 x 80 inches, the size of a standard king. That's how a split king is made."),
            ("Which is better for a kid's room?", "A regular twin. It is shorter, a little cheaper, and bedding is easier to find."),
        ],
    },
    "king-vs-california-king": {
        "answer": "A California king is 4 inches narrower and 4 inches longer than a king (72 x 84 in vs 76 x 80 in). "
                  "The king has slightly more surface; the California king is the one for sleepers over about 6 ft tall or for long, narrow rooms.",
        "faq": [
            ("Which is bigger, king or California king?", "The standard king has a bit more surface: 6,080 square inches against 6,048. The California king is longer, not bigger."),
            ("Do king sheets fit a California king?", "No. The fitted sheets are cut for different shapes, 4 inches off in each direction."),
            ("Who should get a California king?", "People taller than about 6 ft, and rooms that are long and narrow, since it is 4 inches slimmer than a king."),
            ("What room size do I need?", "With the headboard centered on the shorter wall, a California king fits comfortably from 10 x 10 ft (24 inches on each side). A king needs about 11 x 11 ft for the same clearance."),
        ],
    },
    "alaskan-king-vs-california-king": {
        "answer": "An Alaskan king is a 108 x 108 inch square, 3 feet wider and 2 feet longer than a California king (72 x 84 in). "
                  "It is about 2.3 times the surface and needs a room of roughly 13 x 13 ft or more, plus custom bedding.",
        "faq": [
            ("How big is an Alaskan king in feet?", "9 ft by 9 ft. It is the largest mattress size sold in the US."),
            ("Can I buy sheets for an Alaskan king?", "Only from a few specialty makers. Standard stores sell up to California king."),
            ("Will an Alaskan king fit through my door?", "Usually not in one piece if it is a rigid mattress. Many are sold as foam that ships compressed, or in sections."),
        ],
    },
    "full-vs-queen-vs-king": {
        "answer": "From full to queen you gain 6 inches of width and 5 of length; from queen to king you gain another 16 inches of width and no length. "
                  "Full (54 x 75 in) suits one sleeper, queen (60 x 80 in) suits most couples, and king (76 x 80 in) suits couples who sprawl or share with a kid or pet.",
        "faq": [
            ("How much space does each person get?", "With two sleepers: 27 inches on a full, 30 on a queen and 38 on a king."),
            ("Which one fits a 10 x 10 room?", "Full and queen fit comfortably. A king leaves 22 inches on each side, which is tight."),
        ],
    },
    "twin-vs-full-vs-queen": {
        "answer": "Each step up adds width: twin 38 in, full 54 in, queen 60 in. Twin and full are both 75 inches long; the queen adds 5 inches. "
                  "Twin is for kids and small rooms, full for one adult, queen for couples.",
        "faq": [
            ("Is a full big enough for an adult?", "For one adult, yes. It is 16 inches wider than a twin."),
            ("What is the smallest bed for a couple?", "A full technically fits two, but a queen is the smallest size most couples find comfortable."),
        ],
    },
    "twin-vs-twin-xl-vs-full": {
        "answer": "Twin and twin XL are the same width (38 in); the XL is 5 inches longer. A full is 16 inches wider than both and as long as a regular twin (75 in). "
                  "Choose twin XL for height and full for width.",
        "faq": [
            ("Is a twin XL longer than a full?", "Yes. A twin XL is 80 inches long and a full is 75."),
            ("Which is best for a teenager?", "A twin XL if they are tall, a full if they want room to spread out and the bedroom is at least 9 ft wide."),
        ],
    },
}

TRIOS = [
    ["full", "queen", "king"],
    ["twin", "full", "queen"],
    ["twin", "twin-xl", "full"],
]


# Size pages: keys are "bed:<id>". "{room}" is replaced with the smallest common room
# where the bed fits comfortably, computed by build.min_room().
EDITORIAL.update({
    "bed:queen": {
        "answer": "A queen mattress is 60 x 80 inches (152 x 203 cm), about 5 ft by 6 ft 8 in. "
                  "It is the most common size for couples: each person gets 30 inches of width. "
                  "It fits comfortably in a room from {room}.",
        "faq": [
            ("How big is a queen bed in feet?", "5 feet wide by 6 feet 8 inches long. A frame and headboard usually add 2 to 6 inches each way."),
            ("Is a queen the same as a double?", "No. A double is the same as a full, 54 x 75 inches. A queen is 6 inches wider and 5 inches longer."),
            ("Can two adults sleep on a queen?", "Yes. Each gets 30 inches, a little less than a twin mattress (38 inches). Couples who sprawl or share with a kid or pet often move up to a king."),
            ("What size room do I need for a queen?", "With the headboard centered on a 9 ft wall and a room 10 ft long, a queen leaves 24 inches on each side and 36 at the foot. A 10 x 10 ft room leaves 30 inches on each side."),
        ],
    },
    "bed:king": {
        "answer": "A king mattress is 76 x 80 inches (193 x 203 cm), about 6 ft 4 in by 6 ft 8 in. "
                  "It is as wide as two twin XLs side by side and 16 inches wider than a queen. "
                  "It fits comfortably in a room from {room}; in a 10 ft wide room it leaves only 22 inches on each side.",
        "faq": [
            ("How big is a king bed in feet?", "6 feet 4 inches wide by 6 feet 8 inches long, before the frame."),
            ("Is a king two twin beds?", "Two twin XLs, yes: 38 + 38 = 76 inches wide, 80 inches long. Two regular twins are 5 inches too short."),
            ("King or California king?", "A king is 4 inches wider; a California king is 4 inches longer. The king has slightly more surface."),
            ("Will a king fit in a 10 x 12 room?", "It fits, but with the headboard on the 10 ft wall it leaves 22 inches on each side, under the 24 most people need to walk past and make the bed."),
        ],
    },
    "bed:twin": {
        "answer": "A twin mattress is 38 x 75 inches (97 x 191 cm), about 3 ft 2 in by 6 ft 3 in. "
                  "It is the standard size for kids, bunk beds and small guest rooms, and fits comfortably in a room from {room}.",
        "faq": [
            ("Is a twin the same as a single?", "In the US, yes: single and twin are two names for the 38 x 75 inch mattress. A UK single is a different size."),
            ("Twin or twin XL?", "Same width. A twin XL is 5 inches longer (80 inches), better for teens and adults taller than about 5 ft 9 in."),
            ("Can an adult sleep on a twin?", "One adult of average height, yes. Taller adults are more comfortable on a twin XL or a full."),
            ("How many twins make a king?", "Two twins side by side are 76 inches wide, as wide as a king, but 5 inches shorter. A king equals two twin XLs."),
        ],
    },
    "bed:full": {
        "answer": "A full mattress, also called a double, is 54 x 75 inches (137 x 191 cm), about 4 ft 6 in by 6 ft 3 in. "
                  "It suits one adult well; two people get 27 inches each, about the width of a crib mattress. "
                  "It fits comfortably in a room from {room}.",
        "faq": [
            ("Is a full the same as a double?", "Yes. Full and double are the same 54 x 75 inch mattress."),
            ("Full or queen?", "A queen is 6 inches wider and 5 inches longer. For one sleeper a full is enough; for two, most people prefer a queen."),
            ("How much bigger is a full than a twin?", "16 inches wider and the same length (75 inches)."),
            ("Is a full long enough for a tall person?", "It is 75 inches long, the same as a twin. People taller than about 5 ft 9 in usually want an 80 inch mattress: a queen, a full XL or a twin XL."),
        ],
    },
    "bed:twin-xl": {
        "answer": "A twin XL mattress is 38 x 80 inches (97 x 203 cm), about 3 ft 2 in by 6 ft 8 in. "
                  "It is a twin with 5 more inches of length, the standard size in US college dorms, and two of them make a king. "
                  "It fits comfortably in a room from {room}.",
        "faq": [
            ("Do twin sheets fit a twin XL?", "Fitted sheets don't; they are 5 inches too short. Flat sheets and comforters usually work."),
            ("Do two twin XLs make a king?", "Yes: 76 x 80 inches together, the size of a king. A split king is exactly that."),
            ("Who is a twin XL for?", "Teens, college students and adults taller than about 5 ft 9 in who need a narrow bed."),
        ],
    },
    "bed:california-king": {
        "answer": "A California king mattress is 72 x 84 inches (183 x 213 cm), exactly 6 ft by 7 ft. "
                  "It is the longest standard size, 4 inches longer and 4 inches narrower than a king, and fits comfortably in a room from {room}.",
        "faq": [
            ("Is a California king bigger than a king?", "Longer, not bigger. A king has 6,080 square inches of surface; a California king has 6,048."),
            ("Who should get a California king?", "Sleepers taller than about 6 ft, and long, narrow rooms."),
            ("Do king sheets fit a California king?", "No. Fitted sheets are cut for different shapes, 4 inches off in each direction."),
        ],
    },
})
