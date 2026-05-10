from app.summary import extract_action_items, summarize_transcript


def test_summarize_transcript_prefers_multiple_sentences():
    text = (
        "We should ship the demo today. "
        "Action: connect the ASR endpoint tomorrow. "
        "The recap should highlight key items."
    )

    summary = summarize_transcript(text, max_sentences=2)

    assert "connect the ASR endpoint" in summary


def test_extract_action_items_finds_marker_lines():
    text = "\n".join(
        [
            "Intro line.",
            "TODO: wire VIBEVOICE_ASR_URL.",
            "Follow up with the demo recording.",
        ]
    )

    items = extract_action_items(text)

    assert any("VIBEVOICE_ASR_URL" in item for item in items)

