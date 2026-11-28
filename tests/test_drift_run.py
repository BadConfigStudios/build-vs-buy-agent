import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
RUN_SH = ROOT / "tools" / "drift" / "run.sh"

FAKE_CLAUDE = """#!/usr/bin/env bash
# Test double for the claude CLI: logs its arguments and the model overrides it sees.
{
  printf 'ARGS:'
  for a in "$@"; do printf ' [%s]' "$a"; done
  printf '\\nENV_SUBAGENT_MODEL=%s FORCE=%s PWD=%s\\n' "${CLAUDE_CODE_SUBAGENT_MODEL-unset}" \\
    "${CLAUDE_CODE_SUBAGENT_MODEL_FORCE-unset}" "$PWD"
  printf 'ENV_ANTHROPIC=%s/%s/%s/%s\\n' "${ANTHROPIC_MODEL-unset}" "${ANTHROPIC_DEFAULT_SONNET_MODEL-unset}" \\
    "${ANTHROPIC_DEFAULT_OPUS_MODEL-unset}" "${ANTHROPIC_DEFAULT_HAIKU_MODEL-unset}"
  echo "PHYS=$(pwd -P)"
  if [ -f README.md ]; then echo README=yes; else echo README=no; fi
} >> "$FAKE_LOG"
if [ -n "${FAKE_READ_STDIN-}" ]; then echo "STDIN=[$(cat)]" >> "$FAKE_LOG"; fi
if [ -n "${FAKE_SLEEP-}" ]; then exec sleep 5; fi
if [ -n "${FAKE_WRITE_THEN_SLEEP-}" ]; then
  mkdir -p docs/analysis/bvb-x && : > docs/analysis/bvb-x/locked-context.md
  exec sleep 5
fi
if [ -n "${FAKE_FAIL-}" ]; then echo partial; exit 1; fi
case "$*" in
  *"/build-vs-buy:scorer"*) echo '{"result": "ok", "total_cost_usd": 0.01}' ;;
  *)
    [ -n "${FAKE_NOWRITE-}" ] && { echo '{"result": "ok"}'; exit 0; }
    mkdir -p docs/analysis/bvb-x-20261126
    [ -n "${FAKE_TWO-}" ] && { mkdir -p docs/analysis/other; : > docs/analysis/other/locked-context.md; }
    printf -- '---\\nmode: full\\n---\\n' > docs/analysis/bvb-x-20261126/locked-context.md
    echo '{"result": "ok", "total_cost_usd": 0.02}' ;;
esac
"""


class RunSh(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = pathlib.Path(self.tmp.name)
        bin_dir = self.dir / "bin"
        bin_dir.mkdir()
        fake = bin_dir / "claude"
        fake.write_text(FAKE_CLAUDE, encoding="utf-8")
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        self.log = self.dir / "calls.log"
        # PATH is only the fake dir, a dir with python3, and the system dirs: the real claude is unreachable.
        tools = self.dir / "tools"
        tools.mkdir()
        (tools / "python3").symlink_to(shutil.which("python3"))
        system = os.pathsep.join(["/usr/bin", "/bin"])
        self.assertIsNone(shutil.which("claude", path=f"{tools}{os.pathsep}{system}"))
        self.tmpdir = self.dir / "tmp"
        self.tmpdir.mkdir()
        self.env = dict(os.environ, PATH=f"{bin_dir}{os.pathsep}{tools}{os.pathsep}{system}",
                        TMPDIR=str(self.tmpdir), FAKE_LOG=str(self.log),
                        ANTHROPIC_MODEL="m", ANTHROPIC_DEFAULT_SONNET_MODEL="m",
                        ANTHROPIC_DEFAULT_OPUS_MODEL="m", ANTHROPIC_DEFAULT_HAIKU_MODEL="m",
                        CLAUDE_CODE_SUBAGENT_MODEL="haiku", CLAUDE_CODE_SUBAGENT_MODEL_FORCE="1")
        self.out = self.dir / "out"

    def run_sh(self, *args):
        return subprocess.run(["bash", str(RUN_SH), "--out", str(self.out), *args],
                              capture_output=True, text=True, env=self.env)

    def calls(self):
        return self.log.read_text(encoding="utf-8").splitlines()

    def n_reports(self):
        return len(list((ROOT / "tools" / "drift" / "fixtures" / "reports").glob("*.md")))

    def test_independent_makes_one_call_per_report_per_run(self):
        proc = self.run_sh("--runs", "2")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        files = sorted((self.out / "scorer-independent-default").glob("run-*/*.out.json"))
        self.assertEqual(len(files), 2 * self.n_reports())
        self.assertEqual(json.loads(files[0].read_text())["total_cost_usd"], 0.01)

    def test_centralized_shuffles_and_records_order(self):
        proc = self.run_sh("--runs", "3", "--topology", "centralized", "--model", "opus")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        base = self.out / "scorer-centralized-opus"
        orders = [(base / f"run-{k}" / "order.txt").read_text().split() for k in (1, 2, 3)]
        for order in orders:
            self.assertEqual(len(order), self.n_reports())
            self.assertEqual(len(set(order)), self.n_reports())
        self.assertEqual(len(list(base.glob("run-*/all.out.json"))), 3)
        self.assertTrue(any("--model opus" in line for line in self.calls()))

    def test_every_call_is_capped_scoped_and_clean_of_overrides(self):
        self.run_sh("--runs", "1", "--budget", "0.75")
        lines = self.calls()
        arg_lines = [l for l in lines if l.startswith("ARGS:")]
        self.assertTrue(arg_lines)
        for line in arg_lines:
            for needle in ("[--plugin-dir]", "[--output-format] [json]",
                           "[--max-budget-usd] [0.75]", "[--allowedTools]"):
                self.assertIn(needle, line)
            self.assertNotIn("dangerously", line)
        for line in lines:
            if line.startswith("ENV_SUBAGENT_MODEL"):
                self.assertTrue(line.startswith("ENV_SUBAGENT_MODEL=unset FORCE=unset"), line)

    def test_every_call_gets_empty_stdin(self):
        env = dict(self.env, FAKE_READ_STDIN="1")
        for extra in ([], ["--topology", "centralized"], ["--mode", "context"]):
            proc = subprocess.run(["bash", str(RUN_SH), "--out", str(self.out), "--runs", "1", *extra],
                                  input="caller stdin", capture_output=True, text=True, env=env)
            self.assertEqual(proc.returncode, 0, proc.stderr)
        seen = [l for l in self.calls() if l.startswith("STDIN=")]
        self.assertEqual(seen, ["STDIN=[]"] * (self.n_reports() + 2))

    def test_context_mode_collects_locked_context_per_arm(self):
        for arm in ("with-docs", "no-docs"):
            proc = self.run_sh("--mode", "context", "--arm", arm, "--runs", "2")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            for k in (1, 2):
                self.assertTrue((self.out / f"context-{arm}" / f"run-{k}" / "locked-context.md").is_file())
        readme = [l for l in self.calls() if l.startswith("README=")]
        self.assertEqual(readme, ["README=yes"] * 2 + ["README=no"] * 2)

    def test_the_session_model_is_set_on_every_call_in_both_modes(self):
        # --setting-sources project skips the user's model setting, so the CLI default would apply.
        for extra in ([], ["--topology", "centralized", "--model", "opus"], ["--mode", "context"]):
            proc = self.run_sh("--runs", "1", "--tag", f"t{len(extra)}", *extra)
            self.assertEqual(proc.returncode, 0, proc.stderr)
        # The context prompt spans lines, so a call runs from ARGS: to the env line.
        calls = re.findall(r"^ARGS:(.*?)^ENV_SUBAGENT", self.log.read_text(encoding="utf-8"), re.M | re.S)
        self.assertEqual(len(calls), self.n_reports() + 2)
        for call in calls:
            self.assertEqual(call.count("[--model]"), 1, call)
            self.assertIn("[--model] [sonnet]", call)

    def test_usage_separates_the_session_model_from_the_scorer_model(self):
        proc = subprocess.run(["bash", str(RUN_SH)], capture_output=True, text=True, env=self.env)
        self.assertIn("The claude session always runs on sonnet", proc.stderr)

    def test_bad_usage_exits_2(self):
        out = ["--out", str(self.out)]
        for args in ([], out + ["--mode", "nope"], out + ["--runs", "x"], out + ["--topology", "diag"],
                     out + ["--arm", "both"], out + ["--bogus"],
                     out + ["--runs", "0"], out + ["--runs", "31"], out + ["--runs", "-1"],
                     out + ["--budget", "0"], out + ["--budget", "5.01"], out + ["--budget", "abc"],
                     out + ["--budget", "-1"], out + ["--tag", ".."], out + ["--tag", "a/b"],
                     out + ["--model", "x y"], out + ["--runs"], out + ["--tag"],
                     out + ["--timeout", "0"], out + ["--timeout", "3601"], out + ["--timeout", "1.5"],
                     out + ["--timeout", "abc"], out + ["--timeout", "-1"], out + ["--timeout"]):
            proc = subprocess.run(["bash", str(RUN_SH), *args], capture_output=True, text=True, env=self.env)
            self.assertEqual(proc.returncode, 2, args)
        self.assertFalse(self.log.exists())

    def test_a_call_past_the_timeout_fails_and_leaves_no_result_file(self):
        self.env["FAKE_SLEEP"] = "1"
        for extra in (["--topology", "centralized"], ["--mode", "context"]):
            proc = self.run_sh("--runs", "1", "--timeout", "1", *extra)
            self.assertEqual(proc.returncode, 1, proc.stderr)
            self.assertIn("claude timed out", proc.stderr)
        self.assertEqual(list(self.out.rglob("*.out.json*")), [])

    def test_timeout_edges_are_accepted(self):
        for value in ("1800", "3600", "0900"):
            proc = subprocess.run(["bash", str(RUN_SH), "--out", str(self.dir / value), "--runs", "1",
                                   "--topology", "centralized", "--timeout", value],
                                  capture_output=True, text=True, env=self.env)
            self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_usage_covers_the_timeout_and_reruns(self):
        proc = subprocess.run(["bash", str(RUN_SH)], capture_output=True, text=True, env=self.env)
        for phrase in ("--timeout", "default 900", "child processes may outlive",
                       "delete OUT/TAG first"):
            self.assertIn(phrase, proc.stderr)

    def test_both_scorer_calls_get_the_same_tools(self):
        for topology in ("independent", "centralized"):
            self.log.unlink(missing_ok=True)
            proc = subprocess.run(["bash", str(RUN_SH), "--out", str(self.dir / topology), "--runs", "1",
                                   "--topology", topology], capture_output=True, text=True, env=self.env)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            for line in (l for l in self.calls() if l.startswith("ARGS:")):
                self.assertTrue(line.endswith("[--allowedTools] [Skill] [Agent] [Read] [Grep] [Glob]"), line)

    def test_model_env_overrides_are_unset(self):
        self.run_sh("--runs", "1", "--topology", "centralized")
        self.assertIn("ENV_ANTHROPIC=unset/unset/unset/unset", self.calls())

    def test_scorer_runs_from_repo_root(self):
        self.run_sh("--runs", "1", "--topology", "centralized")
        pwds = [l.split("PWD=")[1] for l in self.calls() if "PWD=" in l]
        self.assertEqual([os.path.realpath(p) for p in pwds], [os.path.realpath(ROOT)])

    def test_context_write_is_scoped_to_the_physical_sandbox(self):
        self.run_sh("--mode", "context", "--runs", "1")
        text = self.log.read_text(encoding="utf-8")
        pwd = re.search(r"PWD=(\S+)", text).group(1)
        phys = re.search(r"PHYS=(\S+)", text).group(1)
        self.assertEqual(pwd, phys)
        # "//" starts an absolute path in a permission rule.
        self.assertIn(f"[Edit(/{phys}/**)]", text)
        self.assertNotIn("[Write]", text)
        self.assertNotIn("[Edit]", text)

    def test_usage_states_what_is_and_is_not_scoped(self):
        proc = subprocess.run(["bash", str(RUN_SH)], capture_output=True, text=True, env=self.env)
        self.assertIn("File writes are limited to the sandbox in context mode; Read and mkdir are not path-scoped.",
                      proc.stderr)

    def test_missing_or_duplicate_locked_context_fails_the_run(self):
        for var in ("FAKE_NOWRITE", "FAKE_TWO"):
            env = dict(self.env, **{var: "1"})
            proc = subprocess.run(["bash", str(RUN_SH), "--out", str(self.dir / var), "--mode", "context",
                                   "--runs", "2"], capture_output=True, text=True, env=env)
            self.assertEqual(proc.returncode, 1, proc.stderr)
            self.assertIn("(missing)" if var == "FAKE_NOWRITE" else "(more than one)", proc.stderr)

    def test_refuses_nonempty_output_dir(self):
        self.assertEqual(self.run_sh("--runs", "1").returncode, 0)
        n = len(self.calls())
        proc = self.run_sh("--runs", "1")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("not empty", proc.stderr)
        self.assertEqual(len(self.calls()), n)

    def test_refuses_repo_path_with_whitespace(self):
        spaced = self.dir / "a b"
        (spaced / "tools" / "drift").mkdir(parents=True)
        shutil.copy(RUN_SH, spaced / "tools" / "drift" / "run.sh")
        proc = subprocess.run(["bash", str(spaced / "tools" / "drift" / "run.sh"), "--out", str(self.out)],
                              capture_output=True, text=True, env=self.env)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("whitespace", proc.stderr)
        self.assertFalse(self.log.exists())

    def test_bounds_accepted_at_the_edges(self):
        proc = self.run_sh("--runs", "1", "--budget", "5.00", "--topology", "centralized")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("estimated max spend 5.00 USD", proc.stderr)

    def test_plugin_dir_and_isolation_flags_on_every_call(self):
        for extra in ([], ["--topology", "centralized"], ["--mode", "context"]):
            self.log.unlink(missing_ok=True)
            self.run_sh("--runs", "1", *extra)
            text = self.log.read_text(encoding="utf-8")
            n = text.count("ARGS:")
            self.assertGreater(n, 0)
            # The context prompt is multi-line, so count flags over the whole log.
            for needle in (f"[--plugin-dir] [{ROOT}]", "[--setting-sources] [project]", "[--strict-mcp-config]"):
                self.assertEqual(text.count(needle), n, needle)

    def test_centralized_shuffle_is_reproducible_and_matches_prompt(self):
        orders = []
        for name in ("a", "b"):
            self.log.unlink(missing_ok=True)
            out = self.dir / name
            proc = subprocess.run(["bash", str(RUN_SH), "--out", str(out), "--runs", "2",
                                   "--topology", "centralized"],
                                  capture_output=True, text=True, env=self.env)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            base = out / "scorer-centralized-default"
            orders.append([(base / f"run-{k}" / "order.txt").read_text() for k in (1, 2)])
            prompts = [l for l in self.calls() if l.startswith("ARGS:")]
            for k, line in enumerate(prompts, start=1):
                in_prompt = [t for t in line.split() if "/reports/" in t and t.rstrip("]").endswith(".md")]
                in_prompt = [t.strip("[]") for t in in_prompt]
                self.assertEqual(in_prompt, orders[-1][k - 1].split())
        self.assertEqual(orders[0], orders[1])

    def test_failing_claude_exits_1_and_leaves_no_result_files(self):
        self.env["FAKE_FAIL"] = "1"
        for extra in ([], ["--topology", "centralized"], ["--mode", "context"]):
            proc = self.run_sh("--runs", "1", *extra)
            self.assertEqual(proc.returncode, 1, proc.stderr)
            self.assertIn("failed", proc.stderr)
        self.assertEqual(list(self.out.rglob("*.out.json*")), [])

    def sandboxes(self):
        # macOS mktemp -d ignores TMPDIR, so check the directories claude actually ran in.
        return [pathlib.Path(l.split("PWD=")[1]) for l in self.calls() if "PWD=" in l]

    def test_sandbox_removed_after_run_and_on_failure(self):
        self.run_sh("--mode", "context", "--runs", "2")
        self.env["FAKE_FAIL"] = "1"
        self.run_sh("--mode", "context", "--runs", "1", "--tag", "failing")
        used = self.sandboxes()
        self.assertEqual(len(used), 3)
        for sandbox in used:
            self.assertNotEqual(sandbox, ROOT)
            self.assertFalse(sandbox.exists(), sandbox)

    def test_a_timed_out_context_run_collects_nothing(self):
        self.env["FAKE_WRITE_THEN_SLEEP"] = "1"
        proc = self.run_sh("--mode", "context", "--runs", "2", "--timeout", "1")
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertEqual(len(self.sandboxes()), 2)
        self.assertEqual(list(self.out.rglob("locked-context.md")), [])
        self.assertNotIn("locked-context.md written", proc.stderr)

    def test_a_timeout_is_named_and_other_failures_are_not(self):
        self.env["FAKE_SLEEP"] = "1"
        proc = self.run_sh("--runs", "1", "--topology", "centralized", "--timeout", "1")
        self.assertIn("timed out after 1 seconds", proc.stderr)
        del self.env["FAKE_SLEEP"]
        self.env["FAKE_FAIL"] = "1"
        proc = self.run_sh("--runs", "1", "--topology", "centralized", "--tag", "failing")
        self.assertIn("claude failed for", proc.stderr)
        self.assertNotIn("timed out", proc.stderr)

    def test_a_claude_that_cannot_start_is_named(self):
        (self.dir / "bin" / "claude").unlink()
        proc = self.run_sh("--runs", "1", "--topology", "centralized")
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertIn("cannot exec claude: ", proc.stderr)

    def test_a_sandbox_path_unsafe_for_a_permission_rule_is_refused_before_any_call(self):
        fake = self.dir / "bin" / "mktemp"
        fake.write_text('#!/bin/sh\nmkdir -p "$FAKE_SANDBOX" && printf "%s\\n" "$FAKE_SANDBOX"\n', encoding="utf-8")
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        for i, name in enumerate(("a(1)", "a[1]", "a*", "a?", "a b", "a,b", "a{1}")):
            self.env["FAKE_SANDBOX"] = str(self.tmpdir / name)
            proc = self.run_sh("--mode", "context", "--runs", "1", "--tag", f"bad-{i}")
            self.assertEqual(proc.returncode, 2, (name, proc.stderr))
            self.assertIn("sandbox path", proc.stderr)
            self.assertFalse((self.tmpdir / name).exists(), name)
        self.assertFalse(self.log.exists())


if __name__ == "__main__":
    unittest.main()
