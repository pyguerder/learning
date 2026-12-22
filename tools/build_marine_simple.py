#!/usr/bin/env python3
"""Build the "Vie marine (enfants)" (marine life) dataset: data/vie-marine-simple.fr.json.

Items, their groups and the "Le savais-tu ?" facts are defined below.
Photos come from Wikidata (P18) or, when missing or unsuitable, from a hand-picked
Wikimedia Commons file (IMAGE_OVERRIDES). No image is copied into the repository:
only a Wikimedia thumbnail URL and the credits are stored.

Uses only the regular Wikidata API (not the SPARQL service, which is often rate-limited).

Usage: python3 tools/build_marine_simple.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wikimedia as wm  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT_JSON = ROOT / "data" / "vie-marine-simple.fr.json"
THUMB_WIDTH = 500

# (name, Wikidata QID, group, "Le savais-tu ?" fact)
ITEMS = [
    # Fish
    ("requin", "Q7372", "Poissons", "Un requin perd et remplace des milliers de dents au cours de sa vie."),
    ("raie", "Q6495741", "Poissons", "La raie est une cousine du requin : son squelette est en cartilage, pas en os."),
    ("poisson-clown", "Q6193348", "Poissons", "Le poisson-clown vit caché dans une anémone de mer, dont les tentacules piquants le protègent."),
    ("hippocampe", "Q74363", "Poissons", "Chez l'hippocampe, c'est le mâle qui porte les œufs dans une poche sur son ventre."),
    ("thon", "Q2346039", "Poissons", "Le thon doit nager en permanence pour respirer, et peut atteindre 70 km/h."),
    ("sardine", "Q208600", "Poissons", "Les sardines vivent en bancs de milliers de poissons pour se protéger des prédateurs."),
    ("mérou", "Q192167", "Poissons", "Le mérou naît femelle et peut devenir mâle en vieillissant."),
    ("murène", "Q35076", "Poissons", "La murène ouvre et ferme sans cesse la bouche : ce n'est pas pour menacer, c'est pour respirer."),
    ("espadon", "Q164327", "Poissons", "L'espadon frappe ses proies avec son long rostre en forme d'épée."),
    ("poisson-lune", "Q192285", "Poissons", "Le poisson-lune est l'un des poissons osseux les plus lourds : il peut dépasser 2 tonnes."),
    ("maquereau", "Q30153", "Poissons", "Le maquereau n'a pas de vessie natatoire : il doit nager sans arrêt pour ne pas couler."),
    ("sole", "Q27773", "Poissons", "La jeune sole a un œil de chaque côté ; en grandissant, un œil se déplace et les deux se retrouvent du même côté."),
    ("requin-baleine", "Q80378", "Poissons", "Le requin-baleine est le plus grand poisson du monde, mais il ne mange que du plancton."),
    ("requin-marteau", "Q208490", "Poissons", "Sa tête en forme de marteau, avec un œil à chaque bout, l'aide à repérer ses proies."),
    ("poisson-globe", "Q201701", "Poissons", "Quand il a peur, le poisson-globe se gonfle d'eau comme un ballon."),
    ("poisson-perroquet", "Q502220", "Poissons", "Le poisson-perroquet croque le corail ; ce qu'il rejette forme une partie du sable blanc des plages tropicales."),
    ("poisson-chirurgien", "Q278307", "Poissons", "Il porte de chaque côté de la queue une lame tranchante comme un scalpel : d'où son nom."),
    ("barracuda", "Q193921", "Poissons", "Le barracuda est un chasseur très rapide, aux dents pointues comme des aiguilles."),
    ("poisson volant", "Q183686", "Poissons", "Le poisson volant jaillit de l'eau et plane sur des dizaines de mètres grâce à ses grandes nageoires."),
    ("saumon", "Q188879", "Poissons", "Le saumon grandit en mer, puis remonte la rivière où il est né pour pondre."),
    ("cabillaud", "Q199788", "Poissons", "Le cabillaud et la morue sont le même poisson : on dit « morue » quand il est salé et séché."),
    ("anguille", "Q26387", "Poissons", "Les anguilles d'Europe traversent l'océan Atlantique pour aller pondre dans la mer des Sargasses."),
    ("poisson-papillon", "Q271004", "Poissons", "Beaucoup de poissons-papillons ont une fausse tache en forme d'œil près de la queue, pour tromper leurs ennemis."),
    ("poisson-vache", "Q664165", "Poissons", "Il porte deux petites cornes sur la tête, comme une vache : c'est ce qui lui a donné son nom."),
    ("poisson-coffre", "Q587799", "Poissons", "Son corps est enfermé dans une carapace rigide en forme de boîte : seules ses nageoires bougent quand il nage."),
    ("poisson-ange", "Q320913", "Poissons", "Le jeune poisson-ange a des couleurs très différentes de l'adulte : on croirait deux poissons différents."),
    ("poisson-lion", "Q824672", "Poissons", "Ses longues nageoires en éventail cachent des épines venimeuses : mieux vaut ne pas le toucher."),
    ("poisson-pierre", "Q2330446", "Poissons", "Immobile sur le fond, il ressemble à un caillou ; c'est l'un des poissons les plus venimeux du monde."),
    ("baliste Picasso", "Q1331593", "Poissons", "Il doit son nom à ses motifs colorés, qui font penser à un tableau du peintre Picasso."),
    ("napoléon", "Q179377", "Poissons", "Il peut dépasser 2 mètres ; la bosse sur son front rappelle le chapeau de Napoléon."),
    ("dragon de mer feuillu", "Q501644", "Poissons", "Son corps est couvert de lambeaux qui ressemblent à des algues ; comme chez l'hippocampe, c'est le papa qui porte les œufs."),
    ("rémora", "Q239771", "Poissons", "Grâce à une ventouse sur le dessus de la tête, il s'accroche aux requins, aux raies ou aux tortues pour voyager."),
    # Marine mammals
    ("dauphin", "Q215760", "Mammifères marins", "Le dauphin respire de l'air par un évent sur le dessus de la tête : c'est un mammifère, pas un poisson."),
    ("baleine", "Q168366", "Mammifères marins", "La baleine bleue est le plus grand animal ayant jamais vécu sur Terre."),
    ("orque", "Q26843", "Mammifères marins", "L'orque est le plus grand des dauphins."),
    ("cachalot", "Q81214", "Mammifères marins", "Le cachalot plonge à plus de 1 000 m de profondeur pour chasser les calmars géants."),
    ("phoque", "Q25587", "Mammifères marins", "Sur terre, le phoque rampe sur le ventre : ses pattes arrière ne peuvent pas se replier sous son corps."),
    ("otarie", "Q26700", "Mammifères marins", "Contrairement au phoque, l'otarie a de petites oreilles visibles et peut « marcher » sur ses quatre nageoires."),
    ("morse", "Q40994", "Mammifères marins", "Le morse se sert de ses longues défenses pour se hisser sur la glace."),
    ("lamantin", "Q42797", "Mammifères marins", "Le lamantin broute les herbes sous l'eau : on le surnomme « vache de mer »."),
    ("narval", "Q159426", "Mammifères marins", "La longue « corne » du narval est en fait une dent qui peut mesurer près de 3 mètres."),
    ("loutre de mer", "Q41407", "Mammifères marins", "La loutre de mer utilise des pierres comme outils pour casser les coquillages."),
    ("marsouin", "Q27027", "Mammifères marins", "Le marsouin ressemble au dauphin, mais il est plus petit et n'a pas de bec allongé."),
    ("béluga", "Q132072", "Mammifères marins", "Le béluga est une baleine blanche si bavarde qu'on la surnomme le « canari des mers »."),
    ("dugong", "Q129544", "Mammifères marins", "Le dugong, cousin du lamantin, a une queue échancrée comme celle d'un dauphin."),
    ("éléphant de mer", "Q185231", "Mammifères marins", "Le mâle éléphant de mer a un gros nez en forme de trompe qu'il gonfle pour impressionner ses rivaux."),
    # Reptiles
    ("tortue marine", "Q219329", "Reptiles", "La tortue marine revient souvent pondre sur la plage où elle est née."),
    ("serpent de mer", "Q460286", "Reptiles", "Le serpent de mer respire de l'air mais peut rester longtemps sous l'eau ; certains respirent même un peu par la peau."),
    ("iguane marin", "Q208796", "Reptiles", "L'iguane marin des Galápagos est le seul lézard au monde qui se nourrit en mer : il broute les algues sous l'eau."),
    ("crocodile marin", "Q182599", "Reptiles", "Le crocodile marin est le plus grand reptile vivant : il peut atteindre 6 mètres."),
    # Seabirds
    ("mouette", "Q25634", "Oiseaux marins", "La mouette rieuse a la tête brun chocolat en été, et blanche avec une tache noire en hiver."),
    ("goéland", "Q28236", "Oiseaux marins", "Le goéland, bien plus grand que la mouette, peut boire de l'eau de mer : des glandes près des yeux éliminent le sel."),
    ("manchot", "Q9147", "Oiseaux marins", "Le manchot ne vole pas dans les airs, mais « vole » sous l'eau avec ses ailes en forme de nageoires."),
    ("macareux", "Q26685", "Oiseaux marins", "Le macareux peut tenir plus de dix petits poissons à la fois dans son bec."),
    ("pélican", "Q19413", "Oiseaux marins", "Le pélican attrape les poissons avec la grande poche de peau sous son bec."),
    ("cormoran", "Q3901247", "Oiseaux marins", "Les plumes du cormoran ne sont pas imperméables : il les fait sécher au soleil, ailes déployées."),
    ("pingouin", "Q27102", "Oiseaux marins", "Contrairement au manchot, le pingouin vit dans l'hémisphère Nord et sait voler."),
    ("fou de Bassan", "Q26675", "Oiseaux marins", "Le fou de Bassan plonge comme une flèche dans la mer, à près de 100 km/h, pour attraper des poissons."),
    ("albatros", "Q55805", "Oiseaux marins", "L'albatros hurleur a la plus grande envergure des oiseaux : plus de 3 mètres d'une aile à l'autre."),
    ("sterne", "Q18875", "Oiseaux marins", "Certaines sternes font chaque année l'aller-retour entre l'Arctique et l'Antarctique."),
    ("frégate", "Q203472", "Oiseaux marins", "Le mâle frégate gonfle une grosse poche rouge sous son cou pour séduire les femelles."),
    ("huîtrier pie", "Q25928", "Oiseaux marins", "Malgré son nom, l'huîtrier pie mange surtout des moules, des coques et des vers."),
    # Crustaceans
    ("crabe", "Q40802", "Crustacés", "Le crabe se déplace souvent en marchant de côté."),
    ("homard", "Q11827352", "Crustacés", "Vivant, le homard est bleu foncé ; il ne devient rouge qu'à la cuisson."),
    ("langouste", "Q916760", "Crustacés", "Contrairement au homard, la langouste n'a pas de grosses pinces."),
    ("crevette", "Q80117", "Crustacés", "Certaines crevettes « nettoyeuses » débarrassent les poissons de leurs parasites."),
    ("bernard-l'ermite", "Q273291", "Crustacés", "Le bernard-l'ermite protège son ventre mou dans une coquille vide, qu'il change en grandissant."),
    ("krill", "Q29498", "Crustacés", "Ce minuscule crustacé est la principale nourriture de nombreuses baleines."),
    ("araignée de mer", "Q2233169", "Crustacés", "L'araignée de mer se camoufle en accrochant des algues et des éponges sur sa carapace."),
    ("langoustine", "Q551915", "Crustacés", "La langoustine, cousine du homard, a de longues pinces fines et vit dans un terrier creusé dans la vase."),
    ("balane", "Q266221", "Crustacés", "La balane est un crustacé qui vit collé la tête en bas sur les rochers et attrape sa nourriture avec ses pattes."),
    # Molluscs
    ("pieuvre", "Q40152", "Mollusques", "La pieuvre a trois cœurs et le sang bleu."),
    ("calmar", "Q81900", "Mollusques", "Le calmar colossal a les plus grands yeux du monde animal : environ 27 cm de diamètre."),
    ("seiche", "Q184479", "Mollusques", "La seiche change de couleur en un instant pour se camoufler ou communiquer."),
    ("moule", "Q27855", "Mollusques", "La moule s'accroche aux rochers grâce à des filaments très solides appelés byssus."),
    ("huître", "Q21154", "Mollusques", "Pour se nourrir, l'huître filtre plusieurs dizaines de litres d'eau de mer par jour."),
    ("coquille Saint-Jacques", "Q1249634", "Mollusques", "La coquille Saint-Jacques nage en claquant ses deux valves et possède des dizaines de petits yeux."),
    ("bigorneau", "Q27935", "Mollusques", "Le bigorneau broute les algues des rochers avec une langue râpeuse appelée radula."),
    ("nautile", "Q1324463", "Mollusques", "Le nautile monte ou descend en remplissant de gaz ou de liquide les chambres de sa coquille."),
    ("coque", "Q21124", "Mollusques", "La coque s'enfouit dans le sable grâce à son pied musclé."),
    ("bulot", "Q21116", "Mollusques", "Le bulot est un escargot de mer carnivore qui flaire ses proies de loin."),
    ("ormeau", "Q190093", "Mollusques", "L'intérieur de la coquille de l'ormeau est couvert de nacre aux couleurs de l'arc-en-ciel."),
    ("patelle", "Q182258", "Mollusques", "La patelle se colle si fort au rocher qu'on peut à peine la détacher, et revient toujours à la même place."),
    ("limace de mer", "Q733595", "Mollusques", "La limace de mer est un escargot sans coquille, souvent très colorée pour avertir qu'elle est toxique."),
    # Echinoderms
    ("étoile de mer", "Q25349", "Échinodermes", "Si l'étoile de mer perd un bras, elle peut le faire repousser."),
    ("oursin", "Q83483", "Échinodermes", "La bouche de l'oursin se trouve sous son corps et possède cinq dents."),
    ("concombre de mer", "Q127470", "Échinodermes", "Pour se défendre, le concombre de mer peut expulser une partie de ses organes, qui repoussent ensuite."),
    # Cnidarians
    ("méduse", "Q272388", "Cnidaires", "La méduse est faite à 95 % d'eau et n'a ni cerveau ni cœur."),
    ("corail", "Q195605", "Cnidaires", "Le corail est un animal : un récif est formé de milliers de minuscules polypes."),
    ("anémone de mer", "Q147256", "Cnidaires", "L'anémone de mer ressemble à une fleur, mais c'est un animal qui attrape ses proies avec ses tentacules."),
    ("physalie", "Q202526", "Cnidaires", "La physalie n'est pas une méduse mais une colonie d'organismes ; ses filaments très urticants dépassent souvent 10 mètres."),
    ("gorgone", "Q146668", "Cnidaires", "La gorgone ressemble à une plante en éventail, mais c'est une colonie d'animaux, cousins du corail."),
    # Sponges
    ("éponge", "Q18960", "Éponges", "L'éponge est l'un des animaux les plus simples : elle n'a ni bouche, ni muscles, ni organes."),
    # Marine worms
    ("arénicole", "Q21155", "Vers marins", "Les petits tortillons de sable sur la plage sont les « crottes » de l'arénicole, un ver caché dans son terrier."),
    # Algae
    ("laitue de mer", "Q852879", "Algues", "La laitue de mer est une algue verte comestible qui pousse très vite."),
    ("laminaire", "Q310748", "Algues", "Ces grandes algues brunes forment de véritables forêts sous-marines."),
    ("algue rouge", "Q103169", "Algues", "Les algues rouges vivent plus profond que les autres, car elles captent la lumière bleue."),
    ("fucus", "Q754755", "Algues", "Le fucus a de petites boules remplies d'air qui le font flotter vers la lumière."),
    # Marine plants
    ("posidonie", "Q544137", "Plantes marines", "La posidonie n'est pas une algue mais une vraie plante à fleurs, qui forme des prairies sous la Méditerranée."),
]

# Hand-picked Commons photo when the Wikidata one is unsuitable (drawing, unhelpful angle…).
IMAGE_OVERRIDES = {
    "Q320913": "Pez ángel emperador (Pomacanthus imperator), mar Rojo, Egipto, 2023-04-17, DD 104.jpg",  # angelfish: adult emperor angelfish
    "Q664165": "Lactoria cornuta SeaDonuts1.jpg",  # longhorn cowfish: horns clearly visible
    "Q460286": "Serpiente marina de hocico ancho (Laticauda colubrina), Anilao, Filipinas, 2023-08-23, DD 08.jpg",  # sea snake
    "Q147256": "Anémona magnífica (Radianthus magnifica), Zanzíbar, Tanzania, 2024-05-29, DD 51.jpg",  # sea anemone
    "Q201701": "Arothron hispidus is kissing my camera at Big Island of Hawaii.jpg",  # pufferfish
    "Q199788": "Atlantic Cod, Atlantischer Kabeljau (Gadus morhua).jpg",  # cod (Wikidata: drawing)
    "Q190093": "AbaloneInside.jpg",  # abalone: nacre visible
    "Q188879": "Salmo salar-Atlantic Salmon-Atlanterhavsparken Norway (cropped).JPG",  # salmon (Wikidata: drawing)
    "Q25634": "Lachmöwe Chroicocephalus ridibundus.jpg",  # black-headed gull in summer plumage (brown head)
    "Q28236": "Larus argentatus01.jpg",  # herring gull
    "Q26843": "SRKW breaching 1.jpg",  # orca (Wikidata: drawing)
    "Q310748": "Algues brunes (Laminaria digitata) et Fucus, au \"Gros Rocher\" (Ifremer 00532-64400).jpg",  # kelp (drawing)
    "Q103169": "Palmaria palmata.jpg",  # red algae (Wikidata: drawing)
    "Q81900": "Calamar de arrecifes (Sepioteuthis lessoniana), Nosy Iranja, Madagascar, 2025-09-17, DD 134.jpg",  # squid
    "Q164327": "Xiphias gladius1.jpg",  # swordfish (Wikidata photo unclear; public domain illustration)
    "Q19413": "Pelecanus onocrotalus - Zoo Karlsruhe 01.jpg",  # pelican (Wikidata: unclear colony shot)
    "Q127470": "Cohombro marrón (Holothuria tubulosa), Parque natural de la Arrábida, Portugal, 2021-09-09, DD 27.jpg",  # sea cucumber
}

SNAPSHOT_KEYS = ["P225", "P18"]

QUESTION_TYPES = [
    {"id": "image>name", "given": "image", "find": "name", "mode": "single", "prompt": "Qui est-ce ?"},
    {"id": "name>image", "given": "name", "find": "image", "mode": "single", "prompt": "Quelle est la bonne photo ?"},
    {"id": "image>group", "given": "image", "find": "group", "mode": "single", "prompt": "À quel groupe appartient-il ?"},
    {"id": "name>group", "given": "name", "find": "group", "mode": "single", "prompt": "À quel groupe appartient-il ?"},
    {"id": "image<>name", "given": "image", "find": "name", "mode": "match", "prompt": "Associez chaque photo à son nom"},
    {"id": "group>name", "given": "group", "find": "name", "mode": "single", "prompt": "Lesquels font partie de ce groupe ?",
     "unlock": {"after": ["image>group", "name>group"], "mastery": 35}},
    {"id": "name<>group", "given": "name", "find": "group", "mode": "match", "prompt": "Associez chacun à son groupe",
     "unlock": {"after": ["name>group"], "mastery": 35}},
]


def main():
    qids = [q for _, q, _, _ in ITEMS]
    assert len(set(qids)) == len(qids), "duplicate QID"
    print("Fetching Wikidata…")
    entities = wm.wikidata_entities(qids, props="claims|labels")
    problems = []
    files = {}
    for name, qid, _, _ in ITEMS:
        f = IMAGE_OVERRIDES.get(qid) or next(iter(wm.truthy_values(entities[qid], "P18")), None)
        if not f:
            problems.append(f"{name} ({qid}): no photo")
        files[qid] = f
    print("Fetching Commons…")
    info = wm.commons_image_info([f for f in files.values() if f], width=THUMB_WIDTH)
    items = []
    for name, qid, group, fact in ITEMS:
        item = {"id": qid, "name": name}
        f = files[qid]
        if f and f in info:
            if not wm.is_free_license(info[f]["license"]):
                problems.append(f"{name}: non-free license ({info[f]['license']}) for {f}")
            else:
                item["image"] = info[f]
        elif f:
            problems.append(f"{name}: file not found on Commons: {f}")
        item["group"] = group
        item["fact"] = fact
        item["wikidata"] = wm.wikidata_snapshot(entities[qid], SNAPSHOT_KEYS)
        items.append(item)

    dataset = {
        "id": "vie-marine-simple",
        "title": "Vie marine (enfants)",
        "description": "Animaux et algues de la mer : reconnaître et classer.",
        "language": "fr",
        "itemLabel": "êtres vivants",
        "attributes": {
            "name": {"label": "Nom", "type": "text", "role": "title"},
            "image": {"label": "Photo", "type": "image", "square": True},
            "group": {"label": "Groupe", "type": "text", "role": "group"},
            "fact": {"label": "Le savais-tu ?", "type": "text", "role": "info"},
        },
        "questionTypes": QUESTION_TYPES,
        "items": items,
    }
    OUT_JSON.write_text(json.dumps(dataset, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_JSON.relative_to(ROOT)} ({len(items)} items)")
    for p in problems:
        print("  -", p)


if __name__ == "__main__":
    main()
