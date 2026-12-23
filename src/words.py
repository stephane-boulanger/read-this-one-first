"""Method 2: a French word list, written from the definition of "read now" in PROTOCOL.md.

Five words were then removed because, on the practice batch, they were found at least as often
in messages that can wait: peur, pompier, malaise, tombé, froid.
"""
import re
import unicodedata

WORDS = """
danger, risque, urgent, urgence, secours, sos, grave, panique, menace, agression,
médecin, docteur, hôpital, ambulance, samu, police,
malade, blessé, blessure, sang, fièvre, douleur, respirer, étouffe, évanoui, inconscient,
médicament, traitement, insuline, diabétique, asthme, inhalateur, allergie, cardiaque, dialyse, enceinte,
bébé, nourrisson, biberon, enfant, mineur, fauteuil roulant, handicapé,
feu, fumée, gelé, chauffage, eau, manger,
bloqué, coincé, enfermé, abandonné, perdu, seul, dehors, nulle part, personne ne répond,
aide, aider, aidez, besoin, vite, immédiatement, maintenant, tout de suite
"""


def simplify(text):
    """Lower case, no accent, no ending in e, s or x: "Bloquées" and "bloqué" become the same word."""
    text = unicodedata.normalize("NFD", text.lower().replace("œ", "oe"))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " " + " ".join(w for w in (t.rstrip("esx") for t in re.findall("[a-z]+", text)) if w) + " "


LIST = {simplify(word) for word in WORDS.split(",")}


def hits(text):
    """How many words of the list appear in the text."""
    text = simplify(text)
    return sum(word in text for word in LIST)
