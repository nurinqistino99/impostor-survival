from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class WordEntry:
    word: str
    category: str
    hint: str


_RAW: tuple[tuple[str, str, str], ...] = (
    ("ROCKET", "Space", "It roars upward on a column of fire to leave the planet."),
    ("PLANET", "Space", "A large round world that travels around a star."),
    ("COMET", "Space", "An icy traveller that grows a glowing tail near the Sun."),
    ("GALAXY", "Space", "A huge spiral or cloud of billions of stars."),
    ("NEBULA", "Space", "A colourful cloud of gas and dust where stars are born."),
    ("ASTEROID", "Space", "A rocky chunk that circles the Sun, often in a belt."),
    ("ORBIT", "Space", "The curved path one body follows around another."),
    ("ECLIPSE", "Space", "It happens when one body hides another and the sky goes dark."),
    ("TELESCOPE", "Space", "An instrument that makes faraway things look close."),
    ("SATELLITE", "Space", "Something that circles a planet, natural or built by people."),
    ("PENGUIN", "Animals", "A bird in a tuxedo that swims well but cannot fly."),
    ("GIRAFFE", "Animals", "The tallest animal, with a very long neck."),
    ("DOLPHIN", "Animals", "A clever sea mammal that clicks and whistles."),
    ("OCTOPUS", "Animals", "A sea creature with eight arms and three hearts."),
    ("KANGAROO", "Animals", "It hops on strong back legs and carries its young in a pouch."),
    ("TIGER", "Animals", "A big striped cat of the jungle."),
    ("ELEPHANT", "Animals", "The largest land animal, with a long trunk."),
    ("CHAMELEON", "Animals", "A lizard that can change the colour of its skin."),
    ("HEDGEHOG", "Animals", "A small night animal covered in spines."),
    ("FLAMINGO", "Animals", "A pink bird that often stands on one leg."),
    ("PIZZA", "Food", "A flat baked dough topped with tomato sauce and cheese."),
    ("NOODLES", "Food", "Long thin strips of dough, often slurped from a bowl."),
    ("PANCAKE", "Food", "A flat round cake cooked in a pan, often for breakfast."),
    ("MANGO", "Food", "A sweet tropical fruit with a large flat seed."),
    ("DURIAN", "Food", "A spiky fruit famous for its very strong smell."),
    ("SANDWICH", "Food", "Fillings placed between two slices of bread."),
    ("CHOCOLATE", "Food", "A sweet treat made from roasted cacao beans."),
    ("BISCUIT", "Food", "A small crunchy baked snack to enjoy with tea."),
    ("SATAY", "Food", "Grilled meat skewers served with peanut sauce."),
    ("PINEAPPLE", "Food", "A spiky tropical fruit with a leafy crown."),
    ("ROBOT", "Technology", "A machine that can carry out tasks by itself."),
    ("LASER", "Technology", "A narrow and powerful beam of light."),
    ("KEYBOARD", "Technology", "Rows of keys you press to type."),
    ("BATTERY", "Technology", "It stores electric energy for later use."),
    ("ANTENNA", "Technology", "A rod or dish that sends and receives signals."),
    ("COMPUTER", "Technology", "An electronic machine that processes data."),
    ("MAGNET", "Technology", "It pulls iron toward it with an invisible force."),
    ("RADAR", "Technology", "A system that finds faraway objects using radio waves."),
    ("SENSOR", "Technology", "A device that detects changes like heat or motion."),
    ("HOLOGRAM", "Technology", "A three-dimensional picture made with light."),
    ("AIRLOCK", "Spaceship", "A sealed chamber between a ship and open space."),
    ("REACTOR", "Spaceship", "The part of the ship that produces its power."),
    ("CAFETERIA", "Spaceship", "The room where the crew eats meals."),
    ("ENGINE", "Spaceship", "The machine that pushes the ship forward."),
    ("CAPTAIN", "Spaceship", "The person in charge of the whole crew."),
)

WORDS: tuple[WordEntry, ...] = tuple(WordEntry(w, c, h) for w, c, h in _RAW)
CATEGORIES: tuple[str, ...] = tuple(sorted({entry.category for entry in WORDS}))
_BY_WORD = {entry.word: entry for entry in WORDS}


def get_entry(word: str) -> WordEntry | None:
    return _BY_WORD.get(word.upper())
