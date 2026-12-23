"""Card and attack lookup tables, read from the simulator at run time.

No card data is stored in this repository.
"""

from __future__ import annotations

from cg.api import CardType, all_attack, all_card_data

CARDS = {c.cardId: c for c in all_card_data()}
ATTACKS = {a.attackId: a for a in all_attack()}

POKEMON = int(CardType.POKEMON)
ITEM = int(CardType.ITEM)
TOOL = int(CardType.TOOL)
SUPPORTER = int(CardType.SUPPORTER)
STADIUM = int(CardType.STADIUM)
BASIC_ENERGY = int(CardType.BASIC_ENERGY)
SPECIAL_ENERGY = int(CardType.SPECIAL_ENERGY)

COLORLESS = 0
RAINBOW = 10
