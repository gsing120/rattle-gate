import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from rattle_gate.cli import main
from rattle_gate.config import ConfigError, parse_config_text
from rattle_gate.gate import Config, classify, evaluate, is_evidence

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def fixture_lines(name):
    with open(os.path.join(FIXTURES, name), encoding="utf-8") as fh:
        return fh.read().splitlines()


class TestClassify(unittest.TestCase):
    def test_default_categories(self):
        config = Config()
        self.assertIn("auth", classify("src/auth/login.py", config))
        self.assertIn("payment", classify("billing/checkout.ts", config))
        self.assertIn("crypto", classify("lib/CryptoUtils.java", config))
        self.assertIn("token", classify("src/jwt_token.py", config))
        self.assertIn("session", classify("app/session_store.rb", config))
        self.assertIn("permission", classify("core/rbac_policy.go", config))
        self.assertIn("parser", classify("parsers/pdf_parser.py", config))
        self.assertIn("upload", classify("api/file_upload.py", config))
        self.assertIn("webhook", classify("hooks/stripe_webhook.py", config))
        self.assertIn("sql", classify("db/migrations/001.sql", config))
        self.assertIn("iac", classify("infra/modules/vpc/main.tf", config))

    def test_terraform_and_iac_sensitive_paths(self):
        config = Config()
        sensitive_paths = [
            "infra/main.tf",
            "infra/main.tf.json",
            "infra/envs/prod/backend.tf",
            "infra/prod.tfvars",
            "infra/prod.tfvars.json",
            "infra/terraform.tfstate",
            "infra/terraform.tfstate.backup",
            "infra/terragrunt.hcl",
            "deploy/opentofu/network.tofu",
            "infra/network.tofu.json",
            "iac/deploy.py",
            "deploy/cloudformation/iam-stack.yaml",
            "infra/pulumi/index.ts",
            "ops/ansible/playbooks/site.yml",
            "playbooks/site.yml",
            "deploy/helm/charts/api/values.yaml",
            "charts/api/values.yaml",
            "charts/api/Chart.yaml",
            "deploy/helmfile.yaml",
            "k8s/overlays/prod/kustomization.yaml",
        ]
        for path in sensitive_paths:
            self.assertIn("iac", classify(path, config), path)

        innocent_paths = [
            "src/ui/table_tfoot.tsx",
            "src/security/helmet_config.ts",
            "assets/icons/helmet.svg",
            "src/math/Helmholtz.py",
            "src/nav/helmsman.ts",
            "src/ml/tfidf.py",
            "src/components/button.tsx",
        ]
        for path in innocent_paths:
            self.assertEqual(classify(path, config), [], path)

        # Custom config explicitly targeting "helmet" is not blocked by exclusions.
        custom = parse_config_text("sensitive_patterns = security:helmet\n")
        self.assertEqual(classify("src/security/helmet_config.ts", custom), ["security"])

        self.assertFalse(evaluate(["infra/prod/vpc.tf"], config).passed)
        self.assertTrue(evaluate(["infra/prod/vpc.tf", "tests/test_vpc.py"], config).passed)
        self.assertTrue(evaluate(["infra/prod/vpc.tf", "EVIDENCE.md"], config).passed)

    def test_author_is_not_auth(self):
        self.assertEqual(classify("src/author_bio.py", Config()), [])

    def test_non_sensitive(self):
        self.assertEqual(classify("src/ui/button.tsx", Config()), [])


class TestEvidence(unittest.TestCase):
    def test_evidence_patterns(self):
        config = Config()
        for path in [
            "tests/test_login.py",
            "src/auth/login_test.go",
            "specs/auth_spec.md",
            "proofs/zlib_proof.antt",
            "contracts/payment_contract.md",
            "PROOF.md",
            "docs/EVIDENCE.md",
            "src/auth/login.test.ts",
        ]:
            self.assertTrue(is_evidence(path, config), path)

    def test_non_evidence(self):
        self.assertFalse(is_evidence("src/auth/login.py", Config()))


class TestEvaluate(unittest.TestCase):
    def test_sensitive_without_evidence_fails(self):
        result = evaluate(fixture_lines("sensitive-no-evidence.txt"))
        self.assertFalse(result.passed)
        paths = [s.path for s in result.sensitive]
        self.assertIn("src/auth/login_handler.py", paths)
        self.assertIn("src/payments/checkout.py", paths)

    def test_sensitive_with_tests_passes(self):
        result = evaluate(fixture_lines("sensitive-with-tests.txt"))
        self.assertTrue(result.passed)
        self.assertEqual(result.evidence, ["tests/test_login_handler.py"])

    def test_non_sensitive_passes(self):
        result = evaluate(fixture_lines("non-sensitive.txt"))
        self.assertTrue(result.passed)
        self.assertEqual(result.sensitive, [])

    def test_proof_note_counts_as_evidence(self):
        result = evaluate(["src/crypto/signing.py", "PROOF.md"])
        self.assertTrue(result.passed)

    def test_evidence_file_is_not_also_sensitive(self):
        result = evaluate(["tests/test_auth.py"])
        self.assertTrue(result.passed)
        self.assertEqual(result.sensitive, [])


class TestConfig(unittest.TestCase):
    def test_parse_fixture_config(self):
        with open(os.path.join(FIXTURES, "rattle-gate.toml"), encoding="utf-8") as fh:
            config = parse_config_text(fh.read())
        # Only webhooks are sensitive under this config.
        self.assertTrue(evaluate(["src/auth/login.py"], config).passed)
        self.assertFalse(evaluate(["src/webhook/handler.py"], config).passed)
        self.assertTrue(
            evaluate(["src/webhook/handler.py", "proofs/webhook.md"], config).passed
        )
        # Ignored paths are dropped.
        self.assertTrue(evaluate(["docs/webhook.md"], config).passed)

    def test_toml_style_list_and_categories(self):
        config = parse_config_text(
            'sensitive_patterns = ["auth:login", "auth:password"]\nmin_evidence = 2\n'
        )
        self.assertEqual(classify("src/login.py", config), ["auth"])
        self.assertFalse(evaluate(["src/login.py", "tests/test_login.py"], config).passed)
        self.assertTrue(
            evaluate(
                ["src/login.py", "tests/test_login.py", "PROOF.md"], config
            ).passed
        )

    def test_unknown_key_is_error(self):
        with self.assertRaises(ConfigError):
            parse_config_text("sensitiv_patterns = auth\n")


class TestCli(unittest.TestCase):
    def test_exit_codes(self):
        self.assertEqual(main(["src/auth/login.py"]), 1)
        self.assertEqual(main(["src/auth/login.py", "tests/test_login.py"]), 0)
        self.assertEqual(main(["src/ui/button.tsx"]), 0)
        self.assertEqual(main([]), 2)

    def test_files_from_and_json(self, capsys=None):
        # Capture stdout without pytest fixtures so unittest works too.
        import contextlib
        import io

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = main(
                [
                    "--files-from",
                    os.path.join(FIXTURES, "sensitive-no-evidence.txt"),
                    "--json",
                ]
            )
        self.assertEqual(code, 1)
        payload = json.loads(buf.getvalue())
        self.assertFalse(payload["passed"])
        self.assertEqual(len(payload["sensitive"]), 2)


if __name__ == "__main__":
    unittest.main()
