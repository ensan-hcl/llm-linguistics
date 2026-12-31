from dataclasses import dataclass


@dataclass(frozen=True)
class Profile:
    head_final: bool = False
    case_marking: bool = False
    agreement: bool = False
    classifier: bool = False
    subject_drop: bool = False
    prenominal_relative: bool = True
    overt_relative_link: bool = True
    postverbal_aspect: bool = False


PROFILES = {
    "en": Profile(agreement=True, prenominal_relative=False),
    "ja": Profile(
        head_final=True,
        case_marking=True,
        classifier=True,
        subject_drop=True,
        overt_relative_link=False,
    ),
    "zh": Profile(classifier=True, subject_drop=True, postverbal_aspect=True),
}
