from pathlib import Path

import pytest

from .english import English
from .japanese import Japanese

HERE = Path(__file__).resolve().parent


@pytest.fixture(scope="module")
def english() -> English:
    return English(HERE / "en.xz")


@pytest.fixture(scope="module")
def japanese() -> Japanese:
    return Japanese(HERE / "ja.xz")


@pytest.mark.parametrize(
    ("valid", "invalid"),
    [
        ("Their cousins wash the truck on Sundays.", "Their cousins washes the truck on Sundays."),
        ("The green bicycle has two lights.", "The green bicycle have two lights."),
        ("A tourist asked me for directions.", "A tourist asked I for directions."),
        ("Our daughter can play the violin.", "Our daughter can plays the violin."),
        ("Has the pilot found a map?", "Has the pilot find a map?"),
        ("Are the goats eating grass?", "Is the goats eating grass?"),
        ("An old radio sits beside a vase.", "An radio old sits beside a vase."),
        ("The mechanic fixed both lamps.", "The mechanic fixed both lamp."),
        ("We know when the ferry leaves.", "We know when leaves the ferry the."),
        ("Please tell us the address.", "Please tell we the address."),
        ("The carpenters went to work.", "The carpenters goes to work."),
        ("The farmer planted seeds yesterday.", "The farmer planted yesterday the the seeds."),
        ("There are two paintings in the hall.", "There are two of in paintings the hall."),
        ("The three windows are open.", "The three window is open."),
        ("Where did she leave the keys?", "Where did leave she the keys?"),
    ],
)
def test_english_contrasts(english: English, valid: str, invalid: str) -> None:
    assert english.accepts(valid)
    assert not english.accepts(invalid)


@pytest.mark.parametrize(
    ("valid", "invalid"),
    [
        ("校庭で生徒は縄跳びをした。", "校庭でを生徒は縄跳びをした。"),
        ("私の弟が朝から庭で草を取っていました。", "私の弟が朝から庭で草を取っていましたた。"),
        ("私たちの手袋を玄関に忘れた。", "私たちの手袋がを玄関に忘れた。"),
        ("今朝買った毛糸が柔らかい。", "今朝買った毛糸が柔らかいくなる。"),
        ("この作業は意外に簡単です。", "この作業は意外に簡単いです。"),
        ("新しい橋を渡ってください。", "新しい橋を渡ってがください。"),
        ("彼は夜の八時までに帰る。", "彼は夜の八時までにを帰る。"),
        ("先生がにっこり笑った。", "先生がに廊下で笑った。"),
        ("箱をでこぼこにしてください。", "その箱をでください。"),
        ("赤いのを棚に戻した。", "赤いのを棚を戻した。"),
        ("重いのを国道を通って運んだ。", "重いのを荷物を運んだ。"),
    ],
)
def test_japanese_contrasts(japanese: Japanese, valid: str, invalid: str) -> None:
    assert japanese.accepts(valid)
    assert not japanese.accepts(invalid)
