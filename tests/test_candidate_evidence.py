"""Synthetic tests adapted from UIM PR6, no product data."""
import copy, hashlib, tempfile, unittest
from pathlib import Path
from maef import candidate_evidence as gates
class GateChecks(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);(self.root/"proof").write_text("SYNTHETIC UNIT FIXTURE")
        self.commit="a"*40
        self.policy={"required_gates":["sources","baseline"],"release_gates":["G0"]}
        entry={"status":"PASS","commit":self.commit,"reviewer":"fixture-reviewer","artifacts":[{"path":"proof","sha256":hashlib.sha256((self.root/"proof").read_bytes()).hexdigest()}]}
        self.evidence={"candidate_commit":self.commit,"implementer":"fixture-author","gates":{"sources":copy.deepcopy(entry),"baseline":copy.deepcopy(entry)},"release_gates":{"G0":copy.deepcopy(entry)}}
    def evaluate(self):
        return gates.evaluate(self.policy,self.evidence,self.root,self.commit)
    def test_complete_synthetic_evidence_is_not_accepted(self):
        self.assertEqual(self.evaluate()["decision"],"READY_FOR_INDEPENDENT_REVIEW")
        self.assertFalse(self.evaluate()["formal_acceptance"])
    def test_missing_each_mandatory_gate(self):
        for group in ("gates","release_gates"):
            for name in list(self.evidence[group]):
                removed=self.evidence[group].pop(name)
                self.assertEqual(self.evaluate()["decision"],"BLOCKED")
                self.evidence[group][name]=removed
    def test_bad_status_and_commit(self):
        for value in ["SKIPPED","BLOCKED","TIMEOUT","ERROR","NOT_RUN",None]:
            self.evidence["gates"]["sources"]["status"]=value
            self.assertEqual(self.evaluate()["decision"],"BLOCKED")
        self.setUp()
        self.evidence["gates"]["sources"]["commit"]="b"*40
        self.assertEqual(self.evaluate()["decision"],"BLOCKED")
    def test_same_author_or_no_artifact(self):
        entry=self.evidence["gates"]["sources"]
        entry["reviewer"]="fixture-author"
        self.assertEqual(self.evaluate()["decision"],"BLOCKED")
        entry["reviewer"]="fixture-reviewer";entry["artifacts"]=[]
        self.assertEqual(self.evaluate()["decision"],"BLOCKED")
    def test_tamper_and_path_escape(self):
        entry=self.evidence["gates"]["sources"]
        entry["artifacts"][0]["sha256"]="0"*64
        self.assertEqual(self.evaluate()["decision"],"BLOCKED")
        entry["artifacts"][0]["path"]="../proof"
        self.assertEqual(self.evaluate()["decision"],"BLOCKED")

    def test_duplicates_malformed_and_links(self):
        entry=self.evidence['gates']['sources']
        entry['artifacts'] *= 2
        self.assertEqual(self.evaluate()['decision'],'BLOCKED')
        for malformed in [None, [], {'required_gates':[], 'release_gates':[]}]:
            self.assertEqual(gates.evaluate(malformed,self.evidence,self.root,self.commit)['decision'],'BLOCKED')
        entry['artifacts'] = entry['artifacts'][:1]
        proof=self.root/'proof'; proof.unlink(); proof.symlink_to(self.root/'outside')
        self.assertEqual(self.evaluate()['decision'],'BLOCKED')
    def test_readonly_restart_and_missing(self):
        before=(self.root/'proof').read_bytes()
        self.assertEqual(self.evaluate(),self.evaluate())
        self.assertEqual((self.root/'proof').read_bytes(),before)
        (self.root/'proof').unlink()
        self.assertEqual(self.evaluate()['decision'],'BLOCKED')
