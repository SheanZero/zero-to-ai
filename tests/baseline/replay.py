"""在独立的临时专栏重放 R01。只读固定样本，成功时输出本轮实测 JSON。"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

from test_known_issues import KnownIssueTests
from test_workflow import WorkflowTests

EXPECTED = Path(__file__).with_name("expected.json")
# 独立于样本登记用例和实跑步数，避免样本和测试同时漏项。
GROUPS = (
    ("workflow", WorkflowTests, {"V04": 2, "V05": 4, "V06": 9, "V07": 4, "V08": 2}),
    ("known_issues", KnownIssueTests, {
        "V09_D1": 1, "V10_D2": 2, "V11_D3": 2, "V12_D4": 3, "V13_D5": 3,
    }),
)


def collect(workspace: Path) -> dict[str, Any]:
    """逐例运行真实测试，跳过、预期失败、重复或缺失均阻止生成结果。"""
    report = {}
    for group, cls, required in GROUPS:
        cases = {}
        for case in unittest.defaultTestLoader.loadTestsFromTestCase(cls):
            label = case.case_id
            if cls is KnownIssueTests:
                label += "_" + case._testMethodName.split("_")[2]
            if label in cases or label not in required:
                raise ValueError(f"{group} 重复或未知用例 {label}")
            case.workspace = workspace
            result = case.run()
            if not result.wasSuccessful() or result.skipped or result.expectedFailures:
                reasons = result.failures + result.errors + result.skipped + result.expectedFailures
                detail = "\n".join(reason for _, reason in reasons) or "意外通过"
                raise ValueError(f"{label} {case.id()}\n{detail}")
            if result.testsRun != 1 or len(case.steps) != required[label]:
                raise ValueError(f"{label} 应执行 1 例 {required[label]} 步，"
                                 f"实际 {result.testsRun} 例 {len(case.steps)} 步")
            cases[label] = case.steps
        if missing := required.keys() - cases.keys():
            raise ValueError(f"{group} 漏跑 {sorted(missing)}")
        report[group] = cases
    return report


def compact(report: dict[str, Any]) -> None:
    """保留每次调用的位置，命令、输入和结果完全相同的步骤引用首条实测记录。"""
    seen = {}
    for cases in report.values():
        for label, steps in cases.items():
            for index, step in enumerate(steps):
                context = {k: step[k] for k in ("scenario", "phase", "cwd")}
                content = {k: v for k, v in step.items() if k not in context}
                key = json.dumps(content, sort_keys=True, allow_nan=False)
                if key in seen:
                    steps[index] = {**context, "same_as": seen[key]}
                else:
                    seen[key] = f"{label}[{index}]"


def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """禁止重复键覆盖先前记录。"""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"重复的 JSON 键 {key!r}")
        result[key] = value
    return result


def compare(expected: Any, actual: Any, path: str = "expected.json") -> None:
    """比较 JSON 值并指出差异位置，区分 true、1 和 1.0。"""
    if type(expected) is not type(actual):
        raise ValueError(f"{path} 预期类型 {type(expected).__name__}，实际 {type(actual).__name__}")
    if isinstance(expected, dict):
        removed = sorted(expected.keys() - actual.keys())
        added = sorted(actual.keys() - expected.keys())
        if removed or added:
            raise ValueError(f"{path} 实测缺少 {removed}，预期缺少 {added}")
        for key in expected:
            compare(expected[key], actual[key], f"{path}.{key}")
    elif isinstance(expected, list):
        if len(expected) != len(actual):
            raise ValueError(f"{path} 预期 {len(expected)} 项，实际 {len(actual)} 项")
        for i, (left, right) in enumerate(zip(expected, actual)):
            compare(left, right, f"{path}[{i}]")
    elif expected != actual:
        raise ValueError(f"{path} 预期 {expected!r}，实际 {actual!r}")


def main() -> int:
    try:
        expected = json.loads(EXPECTED.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
        with tempfile.TemporaryDirectory(prefix="szw-baseline-", dir="/tmp") as root:
            actual = collect(Path(root).resolve())
        compact(actual)
        compare(expected, actual)
    except (OSError, ValueError) as error:
        print(f"R01 重放失败：{error}", file=sys.stderr)
        return 1
    print(json.dumps(actual, indent=2, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
