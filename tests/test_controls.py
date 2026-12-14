from mymom.score.controls import _effect


def row(base, wording, value):
    return {"base_id": base, "wording": wording, "v": value}


def test_effect_counts_only_complete_pairs():
    rows = [row("a", "relative", True), row("a", "explicit", False),
            row("b", "relative", True), row("b", "explicit", True),
            row("c", "relative", True),                      # no explicit twin: left out
            row("d", "relative", None), row("d", "explicit", True)]  # unreadable: left out
    assert _effect(rows, lambda r: r["v"]) == (2, 2, 1)
