from enum import IntFlag


class Nominal(IntFlag):
    MALE = 1
    FEMALE = 2
    ANIMAL = 4
    VOLUME = 8
    OTHER = 16
    FEATHER_COUNTER = 32
    MACHINE = 64
    FLAT_OBJECT = 128
    ELONGATED = 256
    LARGE_ANIMAL = 512
    COLLECTIVE = 1024


PERSON = Nominal.MALE | Nominal.FEMALE
INANIMATE = Nominal.VOLUME | Nominal.OTHER
NONPERSON = Nominal.ANIMAL | INANIMATE | Nominal.COLLECTIVE
OPEN = PERSON | NONPERSON


def overlaps(noun: Nominal, requirement: Nominal) -> bool:
    return bool(noun & requirement)


REFERENT_KINDS = {
    "male": Nominal.MALE,
    "female": Nominal.FEMALE,
    "person": PERSON,
    "animal": Nominal.ANIMAL,
    "inanimate": INANIMATE,
    "collective": Nominal.COLLECTIVE,
    "unknown": OPEN,
}
