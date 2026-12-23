TOPICS_TITLE = "Topics"
_T = {
 "Science": "Science, Physics, Chemistry, Biology, Astronomy, Mathematics, Geology, Medicine, Atom, Evolution, Gravity, DNA",
 "Space": "Universe, Solar System, Sun, Moon, Mars, Jupiter, Black hole, Galaxy, Big Bang, Apollo 11, International Space Station",
 "Earth": "Earth, Africa, Antarctica, Asia, Europe, North America, Oceania, South America, Ocean, Weather, Volcano, Earthquake",
 "History": "History, Prehistory, Ancient Egypt, Ancient Rome, Ancient Greece, Middle Ages, Renaissance, Industrial Revolution, World War I, World War II, Cold War",
 "Living things": "Animal, Plant, Mammal, Bird, Fish, Insect, Dinosaur, Dog, Cat, Whale, Tree, Fungus, Bacteria",
 "People": "Albert Einstein, Marie Curie, Leonardo da Vinci, Cleopatra VII, William Shakespeare, Isaac Newton, Ada Lovelace, Nelson Mandela, Mahatma Gandhi, Ludwig van Beethoven",
 "Technology": "Technology, Computer, Internet, Electricity, Engine, Airplane, Robot, Printing press, Video game, PlayStation (console), Compact disc",
 "Arts and culture": "Art, Music, Literature, Movie, Theatre, Dance, Architecture, Photography, Religion, Philosophy, Language, Mythology",
 "Everyday life": "Food, Coffee, Tea, Bread, Chocolate, Football, Chess, Olympic Games, House, School, Money, Clothing",
}
TOPICS = "Pick a link with left and right, then press the cross button.\n" + "".join(
    f"== {k} ==\n" + ", ".join(f"[[{t.strip()}]]" if "(" not in t else f"[[{t.strip()}|{t.split('(')[0].strip()}]]" for t in v.split(",")) + "\n" for k, v in _T.items())
ABOUT_TITLE = "About this disc"
def about(n, r): return f"""'''Compendia''' is an unofficial encyclopedia reader for the first PlayStation. It is not made or endorsed by the Wikimedia Foundation or by Sony.
== What is on it ==
This disc holds the text of {n:,} articles from Simple English [[Wikipedia]], plus {r // 1000},000+ alternative titles that lead to them.
== Licence ==
The article text was written by Wikipedia contributors. It is available under the Creative Commons Attribution-ShareAlike 4.0 licence: creativecommons.org/licenses/by-sa/4.0
The web address at the end of each article leads to the original, with its full list of authors in the page history.
== What was changed ==
The text was converted automatically for this disc. Pictures, data boxes, references and sound are left out, tables are shown as lists, and equations are written on one line. Some articles may read oddly where something was removed.
The articles are a snapshot, so they do not include later corrections. Check the website before you rely on anything important.
== Controls ==
* Up and down: scroll
* L1 and R1: previous and next page
* L2 and R2: previous and next section
* Left and right: choose a link
* Cross: open the link
* Circle: go back
* Triangle: search
* Select: random article
* Start: main menu
== Typeface ==
Open Sans, by Steve Matteson, under the Apache License 2.0. Mathematical symbols: STIX Two Math, copyright 2001-2021 The STIX Fonts Project Authors, under the SIL Open Font License 1.1.
"""
