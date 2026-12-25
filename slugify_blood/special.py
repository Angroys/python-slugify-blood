"""Ready-made replacement lists. Each lower-case rule also gets a capitalised one."""
from __future__ import annotations


def add_uppercase_char(char_list: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """Put a capitalised copy of each rule at the front of `char_list`, in place, and return it."""
    fresh = []
    for char, latin in char_list:
        rule = (char.upper(), latin.capitalize())
        if rule[0] != char and rule not in char_list:
            fresh.append(rule)
    char_list[:0] = fresh[::-1]
    return char_list


def _rules(chars, latin):
    return add_uppercase_char(list(zip(chars, latin.split())))


CYRILLIC = _CYRILLIC = _rules('ёяхущю', 'e ya h y sch u')
GERMAN = _GERMAN = _rules('äöü', 'ae oe ue')
GREEK = _GREEK = _rules('χΞϒυύϋΰ', 'ch X Y y y y y')
PRE_TRANSLATIONS = CYRILLIC + GERMAN + GREEK
