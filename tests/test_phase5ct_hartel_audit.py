import csv, json, subprocess, tempfile, unittest
from pathlib import Path
from falsum.phase5ct_hartel_audit import AuditError, audit_csv_export, scan_git_history

class Phase5CTCsvAuditTests(unittest.TestCase):
    def test_reports_exact_subset_without_calling_it_full_reconciliation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); (root / "data").mkdir()
            rows = [
                {"repo":"owner/one","url":"https://github.com/owner/one/pull/1#discussion_r11","body":"security comment","tag_pre_qa":"yes","tag_post_qa":"yes"},
                {"repo":"owner/two","url":"https://github.com/owner/two/pull/2#discussion_r22","body":"ordinary comment","tag_pre_qa":"no","tag_post_qa":"unclear"},
                {"repo":"owner/three","url":"https://github.com/owner/three/pull/3#discussion_r33","body":"unclear comment","tag_pre_qa":"unclear","tag_post_qa":"unclear"},
            ]
            (root/"data/final.json").write_text("".join(json.dumps(row)+"\n" for row in rows),encoding="utf-8")
            with (root/"data/final.csv").open("w",encoding="utf-8",newline="") as handle:
                writer=csv.DictWriter(handle,fieldnames=["repo","url","body","tag"]); writer.writeheader()
                for row in rows[:2]: writer.writerow({"repo":row["repo"],"url":row["url"],"body":row["body"],"tag":row["tag_post_qa"]})
            result=audit_csv_export(root)
            self.assertEqual(result["status"],"EXACT_PRE_QA_SUBSET_OF_JSON")
            self.assertTrue(result["csv_is_exact_subset_of_json"])
            self.assertFalse(result["full_file_reconciliation"])
            self.assertEqual(result["json_only_rows"],1)
            self.assertEqual(result["json_only_label_counts"],{"unclear":1})
            self.assertEqual(result["pre_qa_label_mismatch_rows"],0)
            self.assertEqual(result["post_qa_label_mismatch_rows"],1)
            self.assertEqual(result["pre_to_post_qa_transition_counts"],{"no->unclear":1})
            self.assertEqual(result["csv_only_rows"],0)

    def test_rejects_label_and_body_mismatches(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); (root/"data").mkdir()
            row={"repo":"owner/one","url":"https://github.com/owner/one/pull/1#discussion_r11","body":"source body","tag_pre_qa":"yes","tag_post_qa":"yes"}
            (root/"data/final.json").write_text(json.dumps(row)+"\n",encoding="utf-8")
            with (root/"data/final.csv").open("w",encoding="utf-8",newline="") as handle:
                writer=csv.DictWriter(handle,fieldnames=["repo","url","body","tag"]); writer.writeheader()
                writer.writerow({"repo":row["repo"],"url":row["url"],"body":"different body","tag":"no"})
            result=audit_csv_export(root)
            self.assertEqual(result["status"],"RECONCILIATION_MISMATCH")
            self.assertEqual(result["pre_qa_label_mismatch_rows"],1)
            self.assertEqual(result["post_qa_label_mismatch_rows"],1)
            self.assertEqual(result["body_hash_mismatch_rows"],1)

class Phase5CTHistoryOverlapTests(unittest.TestCase):
    def test_finds_exact_repo_in_blobs_and_commit_messages(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            subprocess.run(["git","init","-q",str(root)],check=True)
            subprocess.run(["git","config","user.email","audit@example.invalid"],cwd=root,check=True)
            subprocess.run(["git","config","user.name","Audit Test"],cwd=root,check=True)
            (root/"sources.md").write_text("https://github.com/keycloak/keycloak/pull/42\nxkeycloak/keycloak-extra must not match\n",encoding="utf-8")
            subprocess.run(["git","add","sources.md"],cwd=root,check=True)
            subprocess.run(["git","commit","-q","-m","Record keycloak/keycloak source"],cwd=root,check=True)
            cutoff=subprocess.run(["git","rev-parse","HEAD"],cwd=root,check=True,capture_output=True,text=True).stdout.strip()
            result=scan_git_history(["keycloak/keycloak","other/repo"],cutoff_sha=cutoff,repo_dir=root)
            self.assertEqual(result["matched_repository_count"],1)
            self.assertEqual(result["matched_repositories"][0]["repository"],"keycloak/keycloak")
            self.assertEqual(result["matched_repositories"][0]["blob_count"],1)
            self.assertEqual(result["matched_repositories"][0]["commit_message_count"],1)

    def test_rejects_empty_source_roster(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            subprocess.run(["git","init","-q",str(root)],check=True)
            subprocess.run(["git","config","user.email","audit@example.invalid"],cwd=root,check=True)
            subprocess.run(["git","config","user.name","Audit Test"],cwd=root,check=True)
            (root/"file.txt").write_text("empty roster test",encoding="utf-8")
            subprocess.run(["git","add","file.txt"],cwd=root,check=True)
            subprocess.run(["git","commit","-q","-m","fixture"],cwd=root,check=True)
            cutoff=subprocess.run(["git","rev-parse","HEAD"],cwd=root,check=True,capture_output=True,text=True).stdout.strip()
            with self.assertRaises(AuditError):
                scan_git_history([],cutoff_sha=cutoff,repo_dir=root)

if __name__=="__main__":
    unittest.main()
