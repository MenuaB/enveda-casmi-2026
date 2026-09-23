from pathlib import Path

from casmi_exp003 import run


def test_deployment_parity_stage_is_routable() -> None:
    assert run.STAGES["deployment_submission_h2"] is run.stage_deployment_submission_h2
    assert run.STAGES["deployment_submission_a"] is run.stage_deployment_submission_a


def test_runtime_shard_accepts_generic_shard_count(monkeypatch) -> None:
    captured = {}
    monkeypatch.delenv("EXP003_RUNTIME_SHARD_COUNT", raising=False)
    monkeypatch.setenv("EXP003_SHARD_COUNT", "2")
    monkeypatch.setenv("SLURM_ARRAY_TASK_ID", "1")
    monkeypatch.setattr(run, "_dummy_groups", lambda config: {"first": [], "second": []})
    monkeypatch.setattr(run, "stage_runtime_benchmark", lambda config, config_path, *, selected_ids, artifact_name: captured.update(ids=selected_ids, name=artifact_name) or {"ok": True})

    assert run.stage_runtime_benchmark_shard({}, Path("exp003.yaml")) == {"ok": True}
    assert captured == {"ids": {"second"}, "name": "runtime_benchmark_01-of-02"}


def test_runtime_shard_specialized_count_does_not_require_generic_count(monkeypatch) -> None:
    captured = {}
    monkeypatch.delenv("EXP003_SHARD_COUNT", raising=False)
    monkeypatch.setenv("EXP003_RUNTIME_SHARD_COUNT", "2")
    monkeypatch.setenv("SLURM_ARRAY_TASK_ID", "0")
    monkeypatch.setattr(run, "_dummy_groups", lambda config: {"first": [], "second": []})
    monkeypatch.setattr(run, "stage_runtime_benchmark", lambda config, config_path, *, selected_ids, artifact_name: captured.update(ids=selected_ids, name=artifact_name) or {"ok": True})

    assert run.stage_runtime_benchmark_shard({}, Path("exp003.yaml")) == {"ok": True}
    assert captured == {"ids": {"first"}, "name": "runtime_benchmark_00-of-02"}
