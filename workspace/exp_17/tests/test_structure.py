import pytest

from workspace.exp_17.model import Grammar


@pytest.fixture(scope="module")
def grammar() -> Grammar:
    return Grammar()


def test_reflexive_uses_its_clause_subject(grammar: Grammar) -> None:
    assert grammar.parse("He knows that she respects herself.")
    assert not grammar.parse("He knows that she respects himself.")


def test_collective_reflexive_does_not_change_finite_agreement(grammar: Grammar) -> None:
    assert grammar.parse("The committee has introduced themselves.")
    assert grammar.parse("The committee described itself.")
    assert not grammar.parse("The bank has described himself.")
    assert not grammar.parse("He said Tamara admires himself.")


def test_raising_preserves_existential_associate_number(grammar: Grammar) -> None:
    assert grammar.parse("There seem to be several reports on the table.")
    assert not grammar.parse("There seems to be several reports on the table.")


def test_extraction_requires_a_slot_in_the_embedded_clause(grammar: Grammar) -> None:
    assert grammar.parse("Which memo did the reviewer say the intern checked?")
    assert not grammar.parse("Which memo did the reviewer say the intern slept?")
    assert grammar.parse("Who did the dentist say that the intern arrived with?")


def test_nonfinite_clauses_keep_their_selected_form_and_gap(grammar: Grammar) -> None:
    assert grammar.parse("Reading the reports was useful.")
    assert not grammar.parse("Reading the reports were useful.")
    assert grammar.parse("The reviewer knows whether to inspect the cabinet.")
    assert not grammar.parse("The reviewer knows if to inspect the cabinet.")
    assert grammar.parse("Which letter did the editor think the intern was ready to read?")
    assert not grammar.parse("Which letter did the editor think the intern was ready to read it?")
    assert not grammar.parse("The teacher thought about to read the letter.")


def test_controlled_predicates_take_their_own_actor(grammar: Grammar) -> None:
    assert grammar.parse("The teacher wants the girl to wash herself.")
    assert not grammar.parse("The teacher wants the girl to wash himself.")
    assert grammar.parse("The boy made the girl wash herself.")
    assert not grammar.parse("The boy made the girl to wash herself.")
    assert grammar.parse("Which article did the intern expect the doctor to try to read?")
    assert not grammar.parse("Which article did the intern expect the doctor to try to read it?")
    assert grammar.parse("母は弟に魚を食べてほしい。")
    assert grammar.parse("母は学校へ行ってほしい。")
    assert not grammar.parse("母は弟へ魚を食べてほしい。")


def test_clausal_argument_keeps_its_selected_form(grammar: Grammar) -> None:
    assert grammar.parse("The attorney found it difficult to leave.")
    assert grammar.parse("The evidence showed it to be true that she had left.")
    assert grammar.parse("この本を読むのは難しい。")
    assert not grammar.parse("この本を読むは難しい。")


def test_tag_question_reuses_the_matrix_auxiliary_and_subject(grammar: Grammar) -> None:
    assert grammar.parse("The doctors were ready, weren't they?")
    assert not grammar.parse("The doctors were ready, wasn't they?")
    assert grammar.parse("I am ready, aren't I?")
    assert not grammar.parse("She is ready, wasn't she?")
    assert not grammar.parse("We were ready, weren't they?")


def test_japanese_finite_complements_select_a_clause_marker(grammar: Grammar) -> None:
    assert grammar.parse("彼女は明日休むと言った。")
    assert not grammar.parse("彼女は明日休むを言った。")
    assert grammar.parse("弟が来たかを確かめた。")
    assert grammar.parse("父は部屋に誰がいるか聞いた。")
    assert not grammar.parse("父は部屋に誰がいるかで聞いた。")
    assert grammar.parse("誰が来るかで説明が変わる。")
    assert grammar.parse("昨日買った本を読んだ。")
    assert not grammar.parse("昨日買ったの本を読んだ。")


def test_japanese_relative_scope_preserves_its_own_arguments(grammar: Grammar) -> None:
    assert grammar.parse("トムが食べたことが明らかな芋は大きかった。")
    assert not grammar.parse("トムがそれらを食べたことが明らかな芋は大きかった。")
    assert grammar.parse("父はその店で昼食を食べたことがある。")
    assert not grammar.parse("何も食べた学生は眠らなかった。")


def test_floating_classifier_respects_clause_boundaries(grammar: Grammar) -> None:
    assert grammar.parse("本を学生が三冊買った。")
    assert grammar.parse("学生が本を三人買った。")
    assert not grammar.parse("学生が帰ったので本を三人買った。")


def test_classifier_can_refer_to_an_actor_or_a_counted_object(grammar: Grammar) -> None:
    assert grammar.parse("学生が新しい駅へ三人走った。")
    assert not grammar.parse("学生が新しい駅へ三冊走った。")
    assert grammar.parse("三枚の紙を机に置いた。")
    assert not grammar.parse("三冊の紙を机に置いた。")


def test_derived_japanese_property_retains_the_lower_object(grammar: Grammar) -> None:
    assert grammar.parse("この小さな車は橋を渡りやすい。")
    assert grammar.parse("昨日はこの窓が開けやすかった。")
    assert not grammar.parse("昨日はこの窓が開けやすいかった。")


def test_matrix_negation_can_license_a_matrix_argument(grammar: Grammar) -> None:
    assert grammar.parse("誰も花子が来ることを知らなかった。")
    assert not grammar.parse("私は誰も味方になってくれたことを忘れなかった。")


def test_passive_can_promote_a_selected_prepositional_argument(grammar: Grammar) -> None:
    assert grammar.parse("The teachers were laughed at by the students.")
    assert not grammar.parse("The teachers were laughed by the students.")


def test_quantifier_ellipsis_uses_the_other_conjunct(grammar: Grammar) -> None:
    assert grammar.parse("The teacher selected three books and her colleague selected two.")
    assert not grammar.parse("The teacher selected three books and her colleague selected two bad.")


def test_reconstructed_reflexive_uses_the_embedded_subject(grammar: Grammar) -> None:
    assert grammar.parse("It's herself that her sister talked about.")
    assert not grammar.parse("It's himself that her sister talked about.")


def test_inverted_negation_preserves_the_contraction(grammar: Grammar) -> None:
    assert grammar.parse("Who couldn't the doctor see?")
    assert not grammar.parse("Who could not the doctor see?")


def test_negative_licensing_stays_in_its_clause(grammar: Grammar) -> None:
    assert not grammar.parse("The reporters who have not checked the labels have ever complained.")
    assert grammar.parse("The reporters who checked the labels have not ever complained.")
    assert grammar.parse("一度も海外へ行ったことがない。")
    assert not grammar.parse("一度も海外へ行ったことがある。")


def test_polarity_can_extend_through_a_selected_complement(grammar: Grammar) -> None:
    assert grammar.parse("The doctors didn't think the editor had ever visited the museum.")
    assert not grammar.parse("The doctors said the editor had ever visited the museum.")
    assert grammar.parse("一度も窓を開けたことが昨日まではなかった。")
    assert not grammar.parse("一度も挨拶をしたが私は参加しなかった。")
    assert not grammar.parse("学生は決して危なかった。")


def test_japanese_auxiliary_selects_a_converb(grammar: Grammar) -> None:
    assert grammar.parse("水を飲んでから映画を見た。")
    assert not grammar.parse("水を飲むてから映画を見た。")


def test_japanese_paradigms_distinguish_homographs_and_voice(grammar: Grammar) -> None:
    assert grammar.parse("私は橋を渡った。")
    assert grammar.parse("私は母に本を渡した。")
    assert grammar.parse("母は手紙を書いた。")
    assert not grammar.parse("母は手紙を書った。")
    assert grammar.parse("弟は父に牛乳を飲ませられた。")
    assert not grammar.parse("弟は父に牛乳を飲ませされた。")


def test_japanese_orthography_preserves_clause_analysis(grammar: Grammar) -> None:
    assert grammar.parse("水を飲んでから, 映画を見た.")
    assert grammar.parse("本を３冊買った.")
    assert grammar.parse("ﾈｺがいる.")
    assert not grammar.parse("一度も海外へ行ったことがある.")


def test_derived_adjective_and_adverb_can_be_unlisted(grammar: Grammar) -> None:
    assert grammar.parse("The result seems fictitious.")
    assert grammar.parse("The teacher described it fancifully.")
    assert grammar.parse("The librarian did not greet anyone.")
    assert grammar.parse("The teacher read the fable.")
    assert grammar.parse("She saw a starfish.")
    assert grammar.parse("The nurses were unkind.")


def test_abstract_nouns_ending_in_s_keep_singular_agreement(grammar: Grammar) -> None:
    assert grammar.parse("The diagnosis was clear.")
    assert not grammar.parse("The diagnosis were clear.")


def test_irregular_number_reaches_agreement_and_genitives(grammar: Grammar) -> None:
    assert grammar.parse("This fungus is growing.")
    assert grammar.parse("These fungi are growing.")
    assert not grammar.parse("This fungi is growing.")
    assert grammar.parse("These fungi's spores are toxic.")
    assert not grammar.parse("This fungi's spores are toxic.")


def test_genitive_possessor_and_nominal_head_have_their_own_number(grammar: Grammar) -> None:
    assert grammar.parse("This student's teachers are ready.")
    assert grammar.parse("These teachers' principal is ready.")
    assert grammar.parse("These geese's wings are white.")
    assert not grammar.parse("This students' principal is ready.")


def test_positive_clitic_and_genitive_keep_their_own_projections(grammar: Grammar) -> None:
    assert grammar.parse("The doctor's already checked the files.")
    assert grammar.parse("The doctor's assistants are ready.")
    assert grammar.parse("The patients were cared for.")
    assert not grammar.parse("Who can the doctor care for the patient?")


def test_have_has_distinct_auxiliary_and_lexical_complements(grammar: Grammar) -> None:
    assert grammar.parse("The interns have the labels.")
    assert grammar.parse("The interns have read the labels.")
    assert not grammar.parse("The interns have has the labels.")


def test_polarity_distinguishes_japanese_free_choice_and_negative_reporting(
    grammar: Grammar,
) -> None:
    assert grammar.parse("今日は誰でも参加できる。")
    assert grammar.parse("今日は誰も来ると思わない。")
    assert not grammar.parse("今日は誰も来ると思う。")


def test_existential_selects_weak_quantified_associate(grammar: Grammar) -> None:
    assert grammar.parse("There were some computers working on the problem.")
    assert grammar.parse("Most computers were working on the problem.")
    assert not grammar.parse("There were most computers working on the problem.")


def test_measure_phrase_preserves_parallel_nominal_ellipsis(grammar: Grammar) -> None:
    assert grammar.parse(
        "The teacher bought three books and her colleague bought at least as many."
    )


def test_a_few_does_not_license_polarity_item(grammar: Grammar) -> None:
    assert grammar.parse("A few interns reviewed the letters.")
    assert not grammar.parse("A few interns reviewed any letters.")


def test_lexical_have_requires_a_complement(grammar: Grammar) -> None:
    assert grammar.parse("Most pupils should have a notebook.")
    assert grammar.parse("Most pupils should have left.")
    assert grammar.parse("Most pupils should have to leave.")
    assert not grammar.parse("Most pupils should have.")


def test_predicate_shape_controls_which_noun_phrases_can_follow(grammar: Grammar) -> None:
    assert grammar.parse("The assistant put the label on the box.")
    assert grammar.parse("The nurse sent the editor a letter.")
    assert grammar.parse("The editor saw the intern reading the book.")
    assert not grammar.parse("The assistant put the label the box.")


def test_japanese_utterance_endings_license_questions_and_imperatives(grammar: Grammar) -> None:
    assert grammar.parse("この人は大学の先生なの？")
    assert grammar.parse("ここで待て。")
    assert grammar.parse("私が音楽を聴くこと。")
    assert not grammar.parse("この人は大学の先生だの？")


def test_japanese_past_and_purpose_select_distinct_forms(grammar: Grammar) -> None:
    assert grammar.parse("本を読むために図書館へ行った。")
    assert grammar.parse("子供が遊んだので、先生は喜んだ。")
    assert not grammar.parse("昨日、兄は図書館で本を読むた。")
    assert not grammar.parse("生徒は教室にへ歩いた。")


def test_multiword_proper_names_project_one_nominal(grammar: Grammar) -> None:
    assert grammar.parse("Winston Churchill had gone fishing.")
    assert grammar.parse("Both Alice and Ben are quiet.")


def test_derived_adverb_and_productive_verb_spellings(grammar: Grammar) -> None:
    assert grammar.parse("The assistant carefully checked the labels.")
    assert grammar.parse("The interns stopped near the printer.")
    assert grammar.parse("The interns were carrying the labels.")


def test_japanese_case_stacking_respects_word_boundaries(grammar: Grammar) -> None:
    assert grammar.parse("夕方までに先生はすでに帰った。")
    assert grammar.parse("太郎は新しい本をのんびり読んだ。")
    assert grammar.parse("先生は教室においでになる。")
    assert not grammar.parse("弟はどこでに昨日の名前を書いた。")
    assert not grammar.parse("その話をは私も聞いた。")


def test_noun_compound_agreement_uses_the_head(grammar: Grammar) -> None:
    assert grammar.parse("This movie theater is quiet.")
    assert grammar.parse("Those movie theaters are quiet.")
    assert not grammar.parse("This movie theaters are quiet.")


def test_japanese_purpose_linker_selects_the_correct_stem(grammar: Grammar) -> None:
    assert grammar.parse("日本語を学ぶために来日した。")
    assert grammar.parse("忘れないようにメモを取った。")
    assert not grammar.parse("日本語を学びために来日した。")
    assert not grammar.parse("忘れなくようにメモを取った。")


def test_extraction_tracks_direct_and_prepositional_arguments(grammar: Grammar) -> None:
    assert grammar.parse("Who did the reviewer disagree with?")
    assert grammar.parse("What did the intern put on the table?")
    assert not grammar.parse("Who did the reviewer disagree with the editor?")
    assert grammar.parse("What did the editor run?")


def test_lexical_base_coexists_with_location_reading(grammar: Grammar) -> None:
    assert grammar.parse("The interns work in the office.")
    assert grammar.parse("The interns went to work.")
    assert grammar.parse("Who did the interns work with?")


def test_required_object_and_passive_share_a_lexical_predicate(grammar: Grammar) -> None:
    assert grammar.parse("The clerk found the letter.")
    assert grammar.parse("The letter was found.")
    assert grammar.parse("The teacher has made the clerk read.")
    assert not grammar.parse("The clerk found.")


def test_quotation_marker_cannot_stack_with_matrix_case(grammar: Grammar) -> None:
    assert grammar.parse("母は弟に「本を読んで」と言った。")
    assert not grammar.parse("母は弟に「本を読んで」に言った。")
    assert not grammar.parse("母は弟に「本を読んで」とに言った。")


def test_coordinated_questions_inherit_auxiliary_verb_form(grammar: Grammar) -> None:
    assert grammar.parse("Which labels did the editor check and the assistant print?")
    assert grammar.parse("Which reports has the editor read and the assistant checked?")
    assert not grammar.parse("Which reports has the editor read and the assistant checking?")


def test_objectless_predicates_allow_adjuncts_without_an_object(grammar: Grammar) -> None:
    assert grammar.parse("The nurse arrived yesterday.")
    assert grammar.parse("The nurse smiled at Alice.")
    assert not grammar.parse("The nurse smiled Alice.")


def test_tough_predicates_bind_an_argument_in_the_infinitive(grammar: Grammar) -> None:
    assert grammar.parse("The report is a challenge to read.")
    assert grammar.parse("The editor is easy to talk to.")
    assert not grammar.parse("The editor is easy to sigh.")
    assert grammar.parse("The editor is ready to leave.")
    assert grammar.parse("The editors are about to meet.")


def test_correlative_agreement_uses_the_nearest_disjunct(grammar: Grammar) -> None:
    assert grammar.parse("Either the nurse or the doctors are ready.")
    assert not grammar.parse("Either the nurse or the doctors is ready.")
    assert grammar.parse("Both the doctor and the interns were ready.")
    assert grammar.parse("Not only the nurse but also the editor was ready.")


def test_invariant_nouns_allow_both_agreement_values(grammar: Grammar) -> None:
    assert grammar.parse("The sheep is walking.")
    assert grammar.parse("The sheep are walking.")


def test_classifier_recovery_preserves_an_unexpressed_object(grammar: Grammar) -> None:
    assert grammar.parse("学生は図書館で三冊読んだ。")
    assert grammar.parse("鳥が庭で二羽歩いた。")
    assert not grammar.parse("学生は図書館で本を三羽読んだ。")


def test_passive_uses_a_local_argument_slot(grammar: Grammar) -> None:
    assert grammar.parse("The assistant was given a letter.")
    assert grammar.parse("It was reported that the assistants had left.")
    assert not grammar.parse("The assistant was given the editor a letter.")


def test_stative_theme_case_differs_from_causative_object_case(grammar: Grammar) -> None:
    assert grammar.parse("妹は赤い鉛筆がほしい。")
    assert not grammar.parse("妹は赤い鉛筆をほしい。")
    assert grammar.parse("メアリーがジョンに英語を分からせる。")


def test_sentence_initial_capitalization_preserves_a_common_plural(grammar: Grammar) -> None:
    assert grammar.parse("Nieces have arrived.")
    assert not grammar.parse("The nieces has arrived.")


def test_property_category_preserves_the_verbal_participle(grammar: Grammar) -> None:
    assert grammar.parse("The teacher is irritating the assistant.")
    assert grammar.parse("The report is interesting to read.")


def test_japanese_honorific_and_ease_predicates_select_a_continuative_stem(
    grammar: Grammar,
) -> None:
    assert grammar.parse("先生がお帰りになった。")
    assert not grammar.parse("先生がお帰ってになった。")
    assert grammar.parse("この本は子どもにも読みやすい。")
    assert not grammar.parse("この本は子どもにも読んでやすい。")


def test_english_ever_is_licensed_inside_its_subordinate_clause(grammar: Grammar) -> None:
    assert grammar.parse("The reviewer knows whether the intern ever read the letter.")
    assert grammar.parse("If the nurse has ever read the recipe, the nurse will smile.")
    assert not grammar.parse("If the nurse reads the manual, the nurse has ever smiled.")
    assert grammar.parse("The lawyer waited without ever reading any invoices.")
    assert not grammar.parse("The patient without any letters has ever left.")


def test_fall_and_fell_have_distinct_argument_frames(grammar: Grammar) -> None:
    assert grammar.parse("The trees fell.")
    assert grammar.parse("The woodworkers fell the trees.")
    assert grammar.parse("The trees have fallen.")
    assert not grammar.parse("The trees have fallen the fence.")
    assert grammar.parse("The woodworkers have felled the trees.")
    assert not grammar.parse("The woodworkers have felled.")


def test_japanese_control_preserves_the_lower_objects_case(grammar: Grammar) -> None:
    assert grammar.parse("母は子どもに野菜を食べてほしい。")
    assert not grammar.parse("母は子どもに野菜が食べてほしい。")
    assert grammar.parse("母は子どもに野菜を食べないでほしい。")
    assert not grammar.parse("母は子どもに野菜を食べなくてほしい。")
    assert not grammar.parse("メアリーがジョンに英語が分からせる。")


def test_japanese_arrival_separates_goal_from_transport(grammar: Grammar) -> None:
    assert grammar.parse("車で駅に着いた。")
    assert not grammar.parse("電車は駅で着いた。")
    assert grammar.parse("太郎が廊下に走る。")
    assert not grammar.parse("太郎が道に歩く。")


def test_japanese_result_predicate_selects_its_location(grammar: Grammar) -> None:
    assert grammar.parse("壁に名前が鉛筆で書いてある。")
    assert not grammar.parse("壁で名前が鉛筆で書いてある。")


def test_extraposed_infinitive_retains_its_object(grammar: Grammar) -> None:
    assert grammar.parse("It is easy to review the report.")
    assert grammar.parse("The report is easy to review.")
    assert not grammar.parse("The report is easy to review the letter.")


def test_evaluative_it_is_licensed_by_the_governing_predicate(grammar: Grammar) -> None:
    assert grammar.parse("They found it to be surprising that the report was late.")
    assert not grammar.parse("They threatened it to be surprising that the report was late.")
    assert grammar.parse("It's not obvious that we can leave.")


def test_auxiliary_do_preserves_the_gap_in_a_control_complement(grammar: Grammar) -> None:
    assert grammar.base("Did she read it?")
    assert grammar.parse("Which book did the nurse try to read?")
    assert not grammar.parse("Which book did the nurse try to read it?")
    assert grammar.parse("Did the nurse do so in the garden?")


def test_japanese_na_properties_keep_distinct_predicative_and_modifier_forms(
    grammar: Grammar,
) -> None:
    assert grammar.parse("彼女は元気だった。")
    assert not grammar.parse("彼女は元気かった。")
    assert grammar.parse("私は父が好きだった本を買った。")
    assert not grammar.parse("私は父が好きだ本を買った。")


def test_japanese_nominalized_clause_can_take_external_case(grammar: Grammar) -> None:
    assert grammar.parse("母が帰ったことを確かめた。")
    assert not grammar.parse("母が帰ったを確かめた。")
    assert grammar.parse("私は書きかたを習った。")
    assert grammar.parse("ジョンが本を買ったかどうかの問題。")


def test_inverted_existential_agrees_with_its_nominal_associate(grammar: Grammar) -> None:
    assert grammar.parse("Are there any letters in the cabinet?")
    assert not grammar.parse("Is there any letters in the cabinet?")
    assert not grammar.parse("Has there been any letters in the box?")
    assert grammar.parse("There appears to have been a mistake.")


def test_adjectival_complement_can_predicate_on_a_plural_object(grammar: Grammar) -> None:
    assert grammar.parse("The assistant considers the letters safe.")
    assert grammar.parse("The letters were considered safe.")
    assert grammar.parse("The doctor did not get any letters ready.")


def test_referent_type_is_inherited_from_the_local_antecedent(grammar: Grammar) -> None:
    assert grammar.parse("Charles said Nina appreciates herself.")
    assert not grammar.parse("Charles said Nina appreciates himself.")
    assert grammar.parse("The print repeated itself.")
    assert not grammar.parse("The print repeated herself.")


def test_tough_property_preserves_the_experiencer_verbs_object_requirement(
    grammar: Grammar,
) -> None:
    assert grammar.parse("Martin was tough to listen to.")
    assert grammar.parse("The soup is ready to eat.")
    assert not grammar.parse("The movie was irritating to watch the previews.")


def test_japanese_desire_and_ease_keep_their_selected_case(grammar: Grammar) -> None:
    assert grammar.parse("子どもは本が読みたい。")
    assert grammar.parse("子どもは本を読みたがった。")
    assert not grammar.parse("子どもは本が読みたがった。")
    assert grammar.parse("初心者にはこの本が読みやすい。")
    assert not grammar.parse("私はこの本に読みやすい。")


def test_japanese_evidentials_distinguish_appearance_and_hearsay(grammar: Grammar) -> None:
    assert grammar.parse("雨が降りそうな空だ。")
    assert grammar.parse("明日雨が降るそうだ。")
    assert not grammar.parse("明日雨が降るそうな空だ。")
    assert not grammar.parse("母は朝食を食べますそうだ。")


def test_japanese_converbs_select_their_shared_subject_and_purpose(grammar: Grammar) -> None:
    assert grammar.parse("父は音楽を聞きながら料理した。")
    assert not grammar.parse("父が寝ながら母は料理した。")
    assert grammar.parse("太郎は食べないで行った。")
    assert not grammar.parse("太郎は食べなくて行った。")


def test_english_attributive_and_prepositional_like_have_complements(grammar: Grammar) -> None:
    assert grammar.parse("The chairs look like these couches.")
    assert grammar.parse("The teacher read the like report.")
    assert not grammar.parse("The chairs look like.")


def test_english_comparison_preserves_degree_and_local_agreement(grammar: Grammar) -> None:
    assert grammar.parse("The editor is quieter than I am.")
    assert grammar.parse("The interns are more careful than the teachers are.")
    assert not grammar.parse("The editor is quieter than I is.")
    assert not grammar.parse("The editor is more taller than the doctor.")
    assert not grammar.parse("The nurses are carefuler than the doctors.")


def test_japanese_measure_terms_project_the_required_case(grammar: Grammar) -> None:
    assert grammar.parse("このビルは高さ20メートルある。")
    assert grammar.parse("このビルは10メートルの高さである。")
    assert not grammar.parse("このビルは10メートルの高さある。")
    assert grammar.parse("もしそのビルの高さが20メートルあるならば、太郎は驚くだろう。")
    assert not grammar.parse("もしそのビルの高さ20メートルあるならば、太郎は驚くだろう。")


def test_particle_predicates_keep_their_object_slots(grammar: Grammar) -> None:
    assert grammar.parse("Valerie drops by.")
    assert grammar.parse("The patient wasted away.")
    assert not grammar.parse("The patient wasted away the dress.")
    assert grammar.parse("The teacher spoke up.")
    assert not grammar.parse("The teacher was spoken up.")


def test_japanese_proform_cannot_split_a_lexical_compound(grammar: Grammar) -> None:
    assert grammar.parse("太郎が木を押し倒した。")
    assert not grammar.parse("太郎が木をそうし倒した。")
    assert grammar.parse("太郎はそうし続けた。")


def test_japanese_benefactive_agrees_with_speaker_direction(grammar: Grammar) -> None:
    assert grammar.parse("太郎は僕に本をくれた。")
    assert not grammar.parse("僕は太郎に本をくれた。")


def test_english_causatives_select_the_controller_and_lower_form(grammar: Grammar) -> None:
    assert grammar.parse("The editor made the intern read the letter.")
    assert grammar.parse("The interns were made to read the letter.")
    assert grammar.parse("The cook made a meal to share.")
    assert grammar.parse("The editor persuaded the doctor to read the report.")
    assert not grammar.parse("The editor made the intern to read the letter.")
    assert not grammar.parse("The editor persuaded to read the report.")


def test_japanese_causatives_select_local_case_and_inflection(grammar: Grammar) -> None:
    assert grammar.parse("太郎は花子を気絶させた。")
    assert grammar.parse("母は妹に魚を焼かせた。")
    assert grammar.parse("警察は新入生に受付に出頭させた。")
    assert not grammar.parse("太郎は花子に気絶させた。")
    assert not grammar.parse("母は妹に魚を焼きさせた。")


def test_quantity_of_phrase_inherits_number_from_its_restrictor(grammar: Grammar) -> None:
    assert grammar.parse("A lot of letters have reached the archive.")
    assert grammar.parse("A lot of water has reached the floor.")
    assert grammar.parse("A lot of the teacher's cleaning was finished.")
    assert not grammar.parse("A lot of letters has reached the archive.")


def test_expressed_purpose_is_available_to_a_made_object(grammar: Grammar) -> None:
    assert grammar.parse("The editor made a box in order to store the letters.")
    assert not grammar.parse("The editor made the intern to store the letters.")


def test_japanese_honorific_selects_a_lexical_stem(grammar: Grammar) -> None:
    assert grammar.parse("先生が本をお読みになった。")
    assert grammar.parse("先生の弟が東京でお生まれになった。")
    assert not grammar.parse("先生が仕事をお頼まれになった。")


def test_japanese_overt_actors_belong_to_local_clauses(grammar: Grammar) -> None:
    assert grammar.parse("太郎が花子が生徒を叱ったと言った。")
    assert grammar.parse("子どもが口が開いた。")
    assert not grammar.parse("太郎が花子が生徒を叱った。")


def test_japanese_path_source_and_boarding_roles_remain_distinct(grammar: Grammar) -> None:
    assert grammar.parse("父は電車に乗った。")
    assert grammar.parse("父は電車を降りた。")
    assert grammar.parse("子どもは庭に入った。")
    assert grammar.parse("猫は窓を通って部屋に入った。")
    assert not grammar.parse("猫は窓に通って部屋に入った。")
    assert grammar.parse("朝からが本番だ。")
    assert not grammar.parse("新幹線が朝に駅からに出発した。")
    assert not grammar.parse("父は電車を乗った。")
    assert not grammar.parse("子どもは庭を入った。")
    assert not grammar.parse("雨を降った。")


def test_preposition_can_select_a_gerund_with_its_actor(grammar: Grammar) -> None:
    assert grammar.parse("The teacher thought about herself reading the letter.")
    assert grammar.parse("The teacher thought about the students reading the letter.")
    assert not grammar.parse("The teacher thought about herself reads the letter.")


def test_nominal_modifier_does_not_displace_the_number_bearing_head(grammar: Grammar) -> None:
    assert grammar.parse("The editor reviewed these new newspaper articles.")
    assert not grammar.parse("The editor reviewed this new newspaper articles.")
    assert grammar.parse("A unicycle rolls.")
    assert not grammar.parse("An unicycle rolls.")
