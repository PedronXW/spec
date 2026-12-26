"""F-051: eval/replay."""

from app.eval.runner import EvalCase, run_cases, summary


def _case(name, content, expected):
    return EvalCase(
        name=name,
        artifacts=[{"path": "app/x.py", "content": content}],
        expected_status=expected,
    )


def test_run_cases():
    results = run_cases(
        [
            _case("clean", "X = 1\n", "approved"),
            _case("broken", "def broken(:\n", "changes_required"),
        ]
    )
    assert [r.passed for r in results] == [True, True]
    assert results[0].actual == "approved"
    assert results[1].actual == "changes_required"


def test_summary():
    results = run_cases([_case("clean", "X = 1\n", "approved")])
    data = summary(results)
    assert data == {"total": 1, "passed": 1, "rate": 1.0}
    assert summary([])["rate"] == 0.0


def test_mismatch_failed():
    results = run_cases([_case("clean", "X = 1\n", "changes_required")])
    assert results[0].passed is False
