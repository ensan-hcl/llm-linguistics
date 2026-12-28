from workspace.exp_2.grammar import Grammar


def test_compositional_recognition_without_sentence_lookup():
    grammar = Grammar()
    assert grammar.accepts("手紙を先生が書いた。")
    assert grammar.accepts("学生が作った料理を兄が食べた。")
    assert grammar.accepts("猫が机の下で眠っていた。")
    assert not grammar.accepts("学生が作ったの料理を兄が食べた。")
    assert not grammar.accepts("猫を机の下で眠っていた。")


def test_case_and_polarity_constraints_are_separable():
    strict = Grammar()
    case_disabled = Grammar(case=False)
    polarity_disabled = Grammar(polarity=False)
    assert strict.accepts("母にしか言わない。")
    assert not strict.accepts("母にしか言った。")
    assert polarity_disabled.accepts("母にしか言った。")
    assert not strict.accepts("桜を咲いた。")
    assert case_disabled.accepts("桜を咲いた。")
