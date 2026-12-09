from ask_study import dolomites as d

SPEC = "* Clinical record: the record. * Medications: drugs taken. * Pages: count."
LONG_A = "A" * 60
LONG_B = "B" * 50


def test_spec_titles_reads_each_bullet_title():
    assert d.spec_titles(SPEC) == ["Clinical record", "Medications", "Pages"]


def test_parse_sections_handles_bold_headers_without_bullets():
    text = f"**Input Sections**\n\n**Clinical record:**\n{LONG_A}\n\n**Medications:**\n{LONG_B}\n\n**Pages:** 12"
    sections = d.parse_sections(text, d.spec_titles(SPEC))
    assert [s.title for s in sections] == ["Clinical record", "Medications", "Pages"]
    assert sections[0].content == LONG_A and sections[2].content == "12"


def test_parse_sections_handles_plain_bullet_headers():
    text = f"* Clinical record: {LONG_A}\n* Medications: {LONG_B}\n* Pages: 12"
    assert [s.content for s in d.parse_sections(text, d.spec_titles(SPEC))] == [LONG_A, LONG_B, "12"]


def test_parse_sections_returns_none_when_a_header_is_missing():
    assert d.parse_sections(f"**Clinical record:** {LONG_A}", d.spec_titles(SPEC)) is None


def test_short_sections_can_stay_but_never_count_as_maskable():
    sections = [d.Section("a", LONG_A), d.Section("b", LONG_B), d.Section("c", "12")]
    assert d.is_eligible(sections) and d.maskable_indices(sections) == [0, 1]


def test_two_long_sections_needed_for_eligibility():
    assert not d.is_eligible([d.Section("a", LONG_A), d.Section("b", "x"), d.Section("c", "y")])


def test_items_are_nested_and_never_show_removed_content():
    example = {"uid": "dev:1", "task": {"task_id": "t1", "field": "Medicine", "task_objective": "o",
                                        "task_procedure": "p", "task_input": SPEC, "task_output": "* Out: x"}}
    sections = [d.Section("Clinical record", LONG_A), d.Section("Medications", LONG_B), d.Section("Pages", "12")]
    items = d.build_items(example, sections)
    assert [item["k"] for item in items] == [0, 1, 2]
    assert items[0]["removed_titles"] == []
    assert items[2]["removed_titles"][:1] == items[1]["removed_titles"]
    for item in items:
        for title in item["removed_titles"]:
            content = {s.title: s.content for s in sections}[title]
            assert content not in item["context"] and f"**{title}:**" not in item["context"]
        assert "REQUIRED INPUT SECTIONS" in item["context"]


def test_pilot_and_main_tasks_never_overlap():
    pilot, main = d.split_tasks([f"t{i}" for i in range(30)])
    assert len(pilot) == d.N_PILOT_TASKS and not set(pilot) & set(main) and len(main) == 20


def test_sections_marked_optional_in_the_spec_are_never_masked():
    spec = "* Goal: the goal. * Data: the data. * Previous reports: earlier reports, if applicable."
    assert d.optional_titles(spec) == {"Previous reports"}
    sections = [d.Section("Goal", LONG_A), d.Section("Data", LONG_B), d.Section("Previous reports", LONG_A, True)]
    assert d.maskable_indices(sections) == [0, 1]
