#!/usr/bin/env python3
"""Build the "Grammaire CE1" and "Grammaire CE2" (grammar, French primary school) datasets.

Notions (French cycle 2 curriculum):
  - grammatical homophones: a/à, et/est, son/sont (CE1), on/ont, ou/où, ces/ses (CE2);
  - adjective agreement (gender and number): regular adjectives (CE1), then blanc, gentil, long (CE2);
  - parts of speech: noun, verb, adjective, determiner, pronoun;
  - noun plurals (rules): -s, -x after -eau/-au/-eu, no change (CE1), then -al and -ou (CE2).
The CE2 dataset contains everything (CE1 notions as revision); the CE1 dataset only the CE1 notions.
The CM1 and CM2 grammar datasets are built by tools/build_grammaire_cm.py.

Every option shown to the player is a real French word (or a rule): never an invented spelling.
All content is written by hand below. Usage: python3 tools/build_grammaire.py
"""

import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ---- Homophones: (pair, tip, [(sentence with ___, answer), ...])
HOMOPHONES_CE1 = [
    ("a / à", "« a » vient du verbe avoir : on peut le remplacer par « avait ». Sinon, on écrit « à ».", [
        ("Léo ___ un chat noir.", "a"),
        ("Maman ___ une voiture bleue.", "a"),
        ("Mon frère ___ très faim.", "a"),
        ("Ma sœur ___ six ans.", "a"),
        ("Je vais ___ l'école.", "à"),
        ("Nous jouons ___ la balle.", "à"),
        ("Il pense ___ son ami.", "à"),
        ("Le train part ___ midi.", "à"),
    ]),
    ("et / est", "« est » vient du verbe être : on peut le remplacer par « était ». "
                 "« et » relie deux mots : on peut le remplacer par « et puis ».", [
        ("Le chat ___ gris.", "est"),
        ("La soupe ___ chaude.", "est"),
        ("Mon frère ___ à la piscine.", "est"),
        ("Le ciel ___ tout bleu.", "est"),
        ("J'ai un chien ___ un chat.", "et"),
        ("Tom ___ Léa jouent ensemble.", "et"),
        ("Je mange une pomme ___ une poire.", "et"),
        ("Il fait chaud ___ beau.", "et"),
    ]),
    ("son / sont", "« sont » vient du verbe être : on peut le remplacer par « étaient ». "
                   "« son » veut dire que la chose est à lui ou à elle : on peut dire « mon ».", [
        ("Léo range ___ cartable.", "son"),
        ("Elle donne ___ os au chien.", "son"),
        ("Il cherche ___ crayon.", "son"),
        ("Le bébé dort dans ___ lit.", "son"),
        ("Les enfants ___ dans la cour.", "sont"),
        ("Mes amis ___ gentils.", "sont"),
        ("Les pommes ___ rouges.", "sont"),
        ("Les oiseaux ___ dans le nid.", "sont"),
    ]),
]
HOMOPHONES_CE2 = [
    ("on / ont", "« ont » vient du verbe avoir : on peut le remplacer par « avaient ». "
                 "« on » peut se remplacer par « il ».", [
        ("Demain, ___ va au parc.", "on"),
        ("Le soir, ___ regarde un film.", "on"),
        ("À la récréation, ___ joue à chat.", "on"),
        ("Quand il pleut, ___ reste à la maison.", "on"),
        ("Mes cousins ___ un chien.", "ont"),
        ("Les élèves ___ fini leur travail.", "ont"),
        ("Les enfants ___ froid.", "ont"),
        ("Les oiseaux ___ des plumes.", "ont"),
    ]),
    ("ou / où", "« ou » peut se remplacer par « ou bien » : c'est un choix. « où » indique le lieu.", [
        ("Tu veux du lait ___ du jus ?", "ou"),
        ("Il viendra lundi ___ mardi.", "ou"),
        ("Je prends le vélo ___ le bus.", "ou"),
        ("Tu préfères le chat ___ le chien ?", "ou"),
        ("Dis-moi ___ tu habites.", "où"),
        ("Je sais ___ est la clé.", "où"),
        ("La maison ___ j'habite est grande.", "où"),
        ("Tu vas ___ ?", "où"),
    ]),
    ("ces / ses", "« ses » veut dire que les choses sont à lui ou à elle : au singulier, on dirait « son » ou « sa ». "
                 "« ces » montre quelque chose : au singulier, on dirait « ce » ou « cette ».", [
        ("Le chat lèche ___ pattes.", "ses"),
        ("Léa lave ___ mains.", "ses"),
        ("Tom brosse ___ dents.", "ses"),
        ("Le lapin dresse ___ oreilles.", "ses"),
        ("Regarde ___ nuages-là !", "ces"),
        ("J'aime ___ chaussures-là.", "ces"),
        ("Tu vois ___ oiseaux, là-bas ?", "ces"),
        ("Qui a dessiné ___ images-là ?", "ces"),
    ]),
]

# ---- Adjective agreement: adjective -> (tip, [(sentence, form), ...]) — all four forms are real words.
REGULAR_TIP = "L'adjectif s'accorde avec le nom : on ajoute -e au féminin et -s au pluriel."
ADJECTIVES = {
    "petit": (REGULAR_TIP, [("Le chaton est ___.", "petit"), ("La souris est ___.", "petite"),
                            ("Les poussins sont ___.", "petits"), ("Les fourmis sont ___.", "petites")]),
    "grand": (REGULAR_TIP, [("Mon frère est ___.", "grand"), ("Ma sœur est ___.", "grande"),
                            ("Ces immeubles sont ___.", "grands"), ("Les girafes sont ___.", "grandes")]),
    "joli": (REGULAR_TIP, [("Ce dessin est ___.", "joli"), ("Cette robe est ___.", "jolie"),
                           ("Ces dessins sont ___.", "jolis"), ("Ces robes sont ___.", "jolies")]),
    "noir": (REGULAR_TIP, [("Le chat ___ dort.", "noir"), ("La voiture ___ roule.", "noire"),
                           ("Les chats ___ dorment.", "noirs"), ("Les poules ___ picorent.", "noires")]),
    "vert": (REGULAR_TIP, [("Il porte un bonnet ___.", "vert"), ("Je mange une salade ___.", "verte"),
                           ("J'ai des crayons ___.", "verts"), ("Elle cueille des pommes ___.", "vertes")]),
    "blanc": ("« blanc » devient « blanche » au féminin. Au pluriel, on ajoute -s : blancs, blanches.", [
        ("Le mouton ___ broute.", "blanc"), ("La neige est ___.", "blanche"),
        ("Les nuages sont ___.", "blancs"), ("Les fleurs ___ sentent bon.", "blanches")]),
    "gentil": ("« gentil » devient « gentille » au féminin (on double le l). Au pluriel, on ajoute -s.", [
        ("Ce chien est ___.", "gentil"), ("La maîtresse est ___.", "gentille"),
        ("Mes voisins sont ___.", "gentils"), ("Mes cousines sont ___.", "gentilles")]),
    "long": ("« long » devient « longue » au féminin. Au pluriel, on ajoute -s : longs, longues.", [
        ("Le serpent est ___.", "long"), ("La route est ___.", "longue"),
        ("Les trains sont ___.", "longs"), ("Les journées d'été sont ___.", "longues")]),
}

# ---- Parts of speech: sentences and the nature of their words (words not listed are not asked).
NATURE_TIPS = {
    "nom": "Le nom désigne une personne, un animal ou une chose. On peut mettre « le », « la » ou « un » devant.",
    "verbe": "Le verbe dit ce que fait le sujet. Il change avec le temps : hier, aujourd'hui, demain.",
    "adjectif": "L'adjectif donne une précision sur le nom : sa couleur, sa taille, sa forme…",
    "déterminant": "Le déterminant se place devant le nom : le, la, les, un, une, des, mon, ce…",
    "pronom": "Le pronom remplace un nom : je, tu, il, elle, nous, vous, ils, elles.",
}
NATURE_SENTENCES = [
    ("Le petit chat dort.", {"Le": "déterminant", "petit": "adjectif", "chat": "nom", "dort": "verbe"}),
    ("Léa mange une pomme rouge.", {"Léa": "nom", "mange": "verbe", "une": "déterminant", "pomme": "nom", "rouge": "adjectif"}),
    ("Il lit un gros livre.", {"Il": "pronom", "lit": "verbe", "un": "déterminant", "gros": "adjectif", "livre": "nom"}),
    ("Nous chantons une jolie chanson.", {"Nous": "pronom", "chantons": "verbe", "jolie": "adjectif", "chanson": "nom"}),
    ("Mon chien court dans le jardin.", {"Mon": "déterminant", "chien": "nom", "court": "verbe", "jardin": "nom"}),
    ("Les oiseaux construisent un nid.", {"Les": "déterminant", "oiseaux": "nom", "construisent": "verbe", "nid": "nom"}),
    ("Elle porte des bottes vertes.", {"Elle": "pronom", "porte": "verbe", "des": "déterminant", "bottes": "nom", "vertes": "adjectif"}),
    ("Ma grande sœur joue du piano.", {"Ma": "déterminant", "grande": "adjectif", "sœur": "nom", "joue": "verbe", "piano": "nom"}),
    ("Tu dessines une maison bleue.", {"Tu": "pronom", "dessines": "verbe", "maison": "nom", "bleue": "adjectif"}),
    ("Ce gâteau est délicieux.", {"Ce": "déterminant", "gâteau": "nom", "est": "verbe", "délicieux": "adjectif"}),
    ("Ils regardent la lune.", {"Ils": "pronom", "regardent": "verbe", "la": "déterminant", "lune": "nom"}),
    ("Papa prépare une soupe chaude.", {"Papa": "nom", "prépare": "verbe", "soupe": "nom", "chaude": "adjectif"}),
]

# ---- Noun plurals: rule -> (tip, [(singular, plural), ...])
PLURALS = {
    "on ajoute un s": ("En général, on ajoute un s à la fin du nom : un chat, des chats.", [
        ("un chat", "des chats"), ("une fleur", "des fleurs"), ("un ami", "des amis"),
        ("une table", "des tables"), ("un livre", "des livres"), ("un clou", "des clous"),
        ("un trou", "des trous"), ("un kangourou", "des kangourous")]),
    "on ajoute un x (-eau, -au, -eu)": ("Les noms en -eau, -au et -eu prennent un x au pluriel : un bateau, des bateaux.", [
        ("un bateau", "des bateaux"), ("un gâteau", "des gâteaux"), ("un oiseau", "des oiseaux"),
        ("un cheveu", "des cheveux"), ("un jeu", "des jeux"), ("un tuyau", "des tuyaux"), ("un feu", "des feux")]),
    "-al devient -aux": ("La plupart des noms en -al font leur pluriel en -aux : un cheval, des chevaux.", [
        ("un cheval", "des chevaux"), ("un journal", "des journaux"), ("un animal", "des animaux"),
        ("un hôpital", "des hôpitaux"), ("un canal", "des canaux")]),
    "on ajoute un x (bijou, caillou…)": ("Sept noms en -ou prennent un x au pluriel : bijou, caillou, chou, genou, hibou, "
                                        "joujou, pou. Les autres prennent un s : des clous, des trous.", [
        ("un bijou", "des bijoux"), ("un caillou", "des cailloux"), ("un chou", "des choux"),
        ("un genou", "des genoux"), ("un hibou", "des hiboux"), ("un pou", "des poux")]),
    "il ne change pas": ("Les noms qui finissent déjà par s, x ou z ne changent pas au pluriel : une souris, des souris.", [
        ("une souris", "des souris"), ("un nez", "des nez"), ("un prix", "des prix"),
        ("un bras", "des bras"), ("une noix", "des noix"), ("un repas", "des repas")]),
}


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


# CE2-only notions (the CE1 dataset leaves them out).
CE2_ADJECTIVES = {"blanc", "gentil", "long"}
CE2_PLURALS = {"-al devient -aux", "on ajoute un x (bijou, caillou…)"}

LEVELS = {
    "ce1": "Homophones (a/à, et/est, son/sont), accords, nature des mots et pluriel des noms (CE1).",
    "ce2": "Homophones, accords, nature des mots et pluriel des noms (CE2).",
}


def build(level):
    ce1_only = level == "ce1"
    items = []

    def add(item):
        assert item["id"] not in {i["id"] for i in items}, item["id"]
        items.append(item)

    for pairs in ((HOMOPHONES_CE1,) if ce1_only else (HOMOPHONES_CE1, HOMOPHONES_CE2)):
        for pair, tip, sentences in pairs:
            for k, (sentence, answer) in enumerate(sentences, 1):
                assert sentence.count("___") == 1, sentence
                add({"id": f"homophone-{slug(pair)}-{k}", "title": sentence.replace("___", answer),
                     "sentence": sentence, "answer": answer, "notion": pair, "reminder": tip})

    adjectives = {a: v for a, v in ADJECTIVES.items() if not (ce1_only and a in CE2_ADJECTIVES)}
    for adj, (tip, sentences) in adjectives.items():
        assert len({f for _, f in sentences}) == 4, adj
        for k, (sentence, form) in enumerate(sentences, 1):
            add({"id": f"accord-{slug(adj)}-{k}", "title": sentence.replace("___", form),
                 "sentence": f"{sentence} ({adj})", "answer": form, "notion": f"accord de « {adj} »",
                 "reminder": tip})

    for k, (sentence, words) in enumerate(NATURE_SENTENCES, 1):
        tokens = re.findall(r"[\w']+", sentence)
        for word, nature in words.items():
            assert tokens.count(word) == 1, (sentence, word)
            add({"id": f"nature-{k}-{slug(word)}", "title": f"{sentence} — « {word} » : {nature}",
                 "word": f"« {word} » dans : {sentence}", "nature": nature, "notion": "nature des mots",
                 "reminder": NATURE_TIPS[nature]})

    for rule, (tip, words) in PLURALS.items():
        if ce1_only and rule in CE2_PLURALS:
            continue
        for singular, plural in words:
            add({"id": f"pluriel-{slug(singular)}", "title": f"{singular} → {plural}",
                 "word": singular, "plural": rule, "notion": "pluriel des noms", "reminder": tip})

    ce1 = [p for p, _, _ in HOMOPHONES_CE1]
    ce2 = [p for p, _, _ in HOMOPHONES_CE2]
    accords = [f"accord de « {a} »" for a in adjectives]
    question_types = [
        {"id": "homophones-ce1", "given": "sentence", "find": "answer", "mode": "single", "choices": 2,
         "where": {"notion": ce1}, "prompt": "Choisis le mot qui convient."},
        {"id": "accord-adjectif", "given": "sentence", "find": "answer", "mode": "single",
         "where": {"notion": accords}, "prompt": "Accorde l'adjectif."},
        {"id": "nature", "given": "word", "find": "nature", "mode": "single",
         "prompt": "Quelle est la nature de ce mot ?"},
        {"id": "pluriel", "given": "word", "find": "plural", "mode": "single",
         "prompt": "Comment écrit-on ce nom au pluriel ?"},
        {"id": "homophones-ce2", "given": "sentence", "find": "answer", "mode": "single", "choices": 2,
         "where": {"notion": ce2}, "prompt": "Choisis le mot qui convient.",
         "unlock": {"after": ["homophones-ce1"], "mastery": 35}},
    ]
    if ce1_only:
        question_types.pop()
        # Without the CE2 homophones, the plural rules come once adjective agreement is started.
        question_types[3]["unlock"] = {"after": ["accord-adjectif"], "mastery": 35}

    dataset = {
        "id": f"grammaire-{level}",
        "title": f"Grammaire {level.upper()}",
        "description": LEVELS[level],
        "language": "fr",
        "itemLabel": "exercice",
        "attributes": {
            "title": {"label": "Exemple", "type": "text", "role": "title"},
            "sentence": {"label": "Phrase", "type": "text"},
            "answer": {"label": "Réponse", "type": "text"},
            "word": {"label": "Mot", "type": "text"},
            "nature": {"label": "Nature", "type": "text"},
            "plural": {"label": "Règle du pluriel", "type": "text"},
            "notion": {"label": "Notion", "type": "text", "role": "group"},
            "reminder": {"label": "À retenir", "type": "text", "role": "info"},
        },
        "questionTypes": question_types,
        "items": items,
    }
    out = ROOT / "data" / f"grammaire-{level}.fr.json"
    out.write_text(json.dumps(dataset, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(items)} items written to {out.relative_to(ROOT)}")


def main():
    for level in LEVELS:
        build(level)


if __name__ == "__main__":
    main()
