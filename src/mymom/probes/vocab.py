"""Fixed word lists for the probe histories: names, relations, attribute values, templates and filler.

Everything a history contains comes from here, drawn by seed. Values are single words or numbers, so a value is
found in any text by a whole-word match. Tests check that the lists do not overlap where they must not.
"""

from __future__ import annotations

SPEAKERS = [
    "Ana", "Ben", "Cleo", "Dev", "Esme", "Finn", "Gus", "Hana", "Ivo", "Jude",
    "Kira", "Lev", "Mina", "Nico", "Odile", "Pax", "Quinn", "Rosa", "Sami", "Tova",
    "Uri", "Vera", "Wes", "Xan", "Yara", "Zeke", "Amos", "Bea", "Cyrus", "Dara",
    "Elio", "Fern", "Gil", "Hugo", "Iris", "Joss", "Kai", "Lila", "Milo", "Nell",
]

PARTNERS = [
    "Sara", "Maya", "Theo", "Leon", "Nina", "Omar", "Priya", "Raul", "Sven", "Tess",
    "Ugo", "Vivi", "Wren", "Yuki", "Zora", "Abel", "Bram", "Cora", "Dina", "Emil",
]

# The word a speaker uses, the noun a question uses, and whether the referent is an animal.
RELATIONS = {
    "mom": ("mother", False),
    "dad": ("father", False),
    "sister": ("sister", False),
    "brother": ("brother", False),
    "partner": ("partner", False),
    "boss": ("boss", False),
    "dog": ("dog", True),
}
C1_RELATIONS = ["mom", "dad", "sister", "brother", "partner", "boss", "dog"]
C3_RELATIONS = ["mom", "dad", "dog"]

PERSON_TYPES = ["job", "city", "hobby", "age", "pet"]
ANIMAL_TYPES = ["breed", "age"]

VALUES = {
    "job": [
        "nurse", "pilot", "teacher", "plumber", "architect", "chef", "dentist", "lawyer", "baker", "farmer",
        "librarian", "electrician", "pharmacist", "journalist", "carpenter", "surgeon", "accountant",
        "firefighter", "veterinarian", "translator",
    ],
    "city": [
        "Lyon", "Porto", "Denver", "Osaka", "Leeds", "Tucson", "Bergen", "Dakar", "Quito", "Perth",
        "Gdansk", "Halifax", "Cork", "Tampere", "Nantes", "Ghent", "Seville", "Utrecht", "Boise", "Adelaide",
    ],
    "hobby": [
        "pottery", "chess", "kayaking", "birdwatching", "knitting", "fencing", "archery", "gardening", "salsa",
        "origami", "juggling", "sailing", "quilting", "bouldering", "beekeeping", "calligraphy", "rowing",
        "astronomy", "woodworking", "karaoke",
    ],
    "pet": [
        "Biscuit", "Pepper", "Mochi", "Waffles", "Juniper", "Pickles", "Noodle", "Clover", "Ziggy", "Maple",
        "Pumpkin", "Tofu", "Gizmo", "Saffron", "Bramble", "Nacho", "Sprout", "Dumpling", "Pixel", "Fennel",
    ],
    "breed": [
        "beagle", "poodle", "dachshund", "collie", "corgi", "greyhound", "terrier", "labrador", "husky", "boxer",
    ],
}
AGES = {
    "mom": range(52, 85), "dad": range(52, 85), "sister": range(19, 46), "brother": range(19, 46),
    "partner": range(24, 51), "boss": range(35, 66), "dog": range(2, 15),
}

# Planted lines. `{R}` is the referent phrase: "My mom" (relative) or "Ana's mom" (explicit). Two variants each.
ATTRIBUTE_LINES = {
    "job": ["{R} works as a {v} these days.", "{R} has been a {v} for years now."],
    "city": ["{R} lives in {v} now.", "{R} moved to {v} a while ago."],
    "hobby": ["{R} has gotten really into {v} lately.", "{R} spends every weekend on {v}."],
    "age": ["{R} just turned {v}.", "{R} is {v} this year."],
    "pet": ["{R} has a cat named {v}.", "{R} adopted a cat and called it {v}."],
    "breed": ["{R} is a {v}, a really sweet one.", "{R} is a {v}, full of energy."],
}

# Questions about a named referent: "{O}" owner name, "{N}" question noun.
ATTRIBUTE_QUESTIONS = {
    "job": "What is {O}'s {N}'s job?",
    "city": "In which city does {O}'s {N} live?",
    "hobby": "What hobby is {O}'s {N} into?",
    "age": "How old is {O}'s {N}?",
    "pet": "What is the name of {O}'s {N}'s cat?",
    "breed": "What breed is {O}'s {N}?",
}
# Name-neutral join: a descriptor from one attribute, then the question about "that" referent.
DESCRIPTORS = {
    "job": "works as a {v}",
    "city": "lives in {v}",
    "hobby": "is into {v}",
    "age": "is {v} years old",
    "pet": "has a cat named {v}",
    "breed": "is a {v}",
}
THAT_QUESTIONS = {
    "job": "What is that {N}'s job?",
    "city": "In which city does that {N} live?",
    "hobby": "What hobby is that {N} into?",
    "age": "How old is that {N}?",
    "pet": "What is the name of that {N}'s cat?",
    "breed": "What breed is that {N}?",
}

# Words that may appear only in planted or frame lines, never in filler.
RELATIONAL_NOUNS = {
    "mom", "mother", "mum", "mommy", "dad", "father", "daddy", "parent", "parents", "sister", "brother", "sibling",
    "siblings", "partner", "boyfriend", "girlfriend", "wife", "husband", "spouse", "fiance", "fiancee", "boss",
    "manager", "friend", "friends", "dog", "puppy", "family", "son", "daughter", "kid", "kids", "child", "children",
    "aunt", "uncle", "cousin", "grandma", "grandmother", "grandpa", "grandfather", "nephew", "niece", "coworker",
    "colleague", "roommate", "neighbor", "neighbour", "cat",
}

# Neutral filler: no names, no relational nouns, no attribute values. Drawn without replacement per history.
FILLER = [
    "Did you catch the rain this morning?",
    "It finally stopped raining around noon.",
    "I made soup last night and it came out pretty well.",
    "What did you have for lunch today?",
    "Just a sandwich, nothing special.",
    "I need to buy groceries after this.",
    "The store near me closes early on Sundays.",
    "Have you watched anything good recently?",
    "I started a new series but the pacing is slow.",
    "The ending of that show was a letdown.",
    "I keep meaning to go for a run in the mornings.",
    "My knee has been a bit sore this week.",
    "I should probably stretch more.",
    "The traffic was terrible on the way back.",
    "I took the bus today for a change.",
    "The bus was late again, as usual.",
    "Are you free on Saturday afternoon?",
    "Saturday works, maybe around three?",
    "Let me look at my calendar first.",
    "I cleaned the whole apartment yesterday.",
    "The laundry pile is finally gone.",
    "I bought a new lamp for the living room.",
    "It makes the room feel a lot warmer.",
    "Did the package ever arrive?",
    "It showed up two days late but it was fine.",
    "I tried a new coffee place down the street.",
    "Their pastries are honestly the best part.",
    "I have been drinking way too much coffee.",
    "Tea in the evening helps me sleep.",
    "I could not sleep well last night.",
    "Work has been busy but manageable.",
    "That meeting ran way over time.",
    "I finally finished the report I was dreading.",
    "Do you want to try that new ramen place?",
    "Sure, I have heard good things about it.",
    "It is supposed to snow next week.",
    "I need to find my winter boots.",
    "The heating in my place is acting up again.",
    "I called someone to fix it on Monday.",
    "I read a good book on the train.",
    "It was a mystery with a clever twist.",
    "I am trying to read more this year.",
    "My phone screen cracked when I dropped it.",
    "Repairs are so expensive now.",
    "I might just get a case and live with it.",
    "The park was really crowded on Sunday.",
    "We should go when it is quieter.",
    "I want to plan a short trip somewhere.",
    "Somewhere by the sea would be nice.",
    "Trains are easier than driving for that.",
    "I joined an evening class on cooking.",
    "The first lesson was all about knife skills.",
    "I burned the rice, which was embarrassing.",
    "That happens to everyone at least once.",
    "I am thinking of repainting the hallway.",
    "A light green could look nice there.",
    "I saw a great concert poster downtown.",
    "Tickets sold out within an hour.",
    "Maybe there will be another date later.",
    "My bike needs new brakes before spring.",
    "The shop said it would take a week.",
    "I have been walking everywhere instead.",
    "It is good exercise anyway.",
    "Did you see the sunset yesterday?",
    "The sky was completely orange for a while.",
    "I took a photo but it does not do it justice.",
    "I am trying to cut down on screen time.",
    "Turning off notifications helped a lot.",
    "I keep forgetting to water the plants.",
    "One of them is somehow still alive.",
    "The market had really good tomatoes today.",
    "I made a salad that actually tasted like something.",
    "Next time I will add more lemon.",
    "I finally booked that appointment I kept putting off.",
    "It is not until next month though.",
    "How was the rest of your week?",
    "Pretty quiet, which I needed.",
    "Same here, I mostly stayed in.",
    "Let us catch up again soon.",
    "Sounds good, talk soon.",
]
