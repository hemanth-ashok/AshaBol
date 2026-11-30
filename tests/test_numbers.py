import pytest
from backend.numbers_hi import parse_number, number_to_hindi, find_numbers

@pytest.mark.parametrize("phrase,expected", [
    ("ek",1),("do",2),("teen",3),("das",10),("gyarah",11),("bees",20),
    ("pachpan",55),("sattar",70),("assi",80),("ek sau das",110),
    ("chaalis",40),("chalees",40),("nabbe",90),("navve",90),
    ("nabbey",90),("nabey",90),("nabbay",90),("chhathe",6),
    ("दो",2),("तीन",3),("दस",10),("सत्तर",70),("अस्सी",80),("पचपन",55),
    ("एक सौ दस",110),("शून्य",0),("52",52),("५२",52),("११०",110),
    ("9.5",9.5),("nau point paanch",9.5),("नौ पॉइंट पाँच",9.5),
    ("दस दशमलव पाँच",10.5),("ek sau bees",120),("नौ",9),("बावन",52),
    ("fifty two",52),("hundred twenty",120),("one ten",110),
    ("one twenty",120),("one thirty five",135),
    ("9 point 5",9.5),("10 point 2",10.2),("52 point 5",52.5),
    ("९ पॉइंट ५",9.5),("नौ पॉइंट पाँच",9.5),
    ("saade das",10.5),("साढ़े दस",10.5),
])
def test_parse_hindi_and_hinglish_numbers(phrase, expected):
    assert parse_number(phrase) == expected

def test_number_words_reverse():
    assert number_to_hindi(52) == "बावन"
    assert number_to_hindi(110) == "एक सौ दस"
    assert number_to_hindi(9.5) == "नौ पॉइंट पाँच"

def test_find_numbers_keeps_two_bp_numbers():
    found = find_numbers("बीपी एक सौ बीस बाय अस्सी")
    assert [item[0] for item in found] == [120,80]


def test_find_numbers_supports_english_bp_pair():
    found = find_numbers("one ten by seventy")
    assert [item[0] for item in found] == [110, 70]
