"""No network or token access. Model the irreversible parts of the Hub handoff."""
from contextlib import redirect_stdout
from hashlib import sha1, sha256
from io import StringIO
from pathlib import Path
from types import SimpleNamespace as Item
import unittest

from tools.publish import release, Stop, batches


def remote(name, data):
    common = dict(rfilename=name, size=len(data))
    if name.endswith(".safetensors"):
        return Item(**common, lfs=Item(sha256=sha256(data).hexdigest()))
    record = f"blob {len(data)}\0".encode()+data
    return Item(**common, lfs=None, blob_id=sha1(record).hexdigest())


class Absent(Exception):
    def __init__(self, status):
        self.response = Item(status_code=status)


class Stub:
    errors = Item(RepositoryNotFoundError=Absent)
    CommitOperationAdd = Item

    def __init__(self):
        self.repo = "teacher/AlgoFoundry"
        self.objects = None
        self.revision = "a"*40
        self.writes = []
        self.hidden = False
        self.bad = False
        self.status = 404

    def whoami(self):
        return {"name": "teacher"}

    def repo_info(self, name, *, repo_type, files_metadata):
        if name != self.repo or repo_type != "model" or not files_metadata:
            raise ValueError()
        if self.objects is None:
            raise Absent(self.status)
        return Item(id=name, private=self.hidden, gated=False, sha=self.revision,
                    siblings=[remote(k,v) for k,v in self.objects.items()])

    def create_repo(self, *, repo_id, repo_type, private, exist_ok):
        if private or exist_ok or repo_id != self.repo or repo_type != "model":
            raise ValueError()
        self.objects = {".gitattributes": b"attributes"}
        self.writes.append("new")

    def create_commit(self, *, repo_id, repo_type, operations, parent_commit, **kwargs):
        if parent_commit != self.revision or repo_id != self.repo or repo_type != "model":
            raise ValueError()
        self.writes.append("commit")
        for op in operations:
            if op.path_in_repo in self.objects:
                raise ValueError("overwrite")
            self.objects[op.path_in_repo] = op.path_or_fileobj
        self.revision = "b"*40
        return Item(oid=self.revision)

    def hf_hub_download(self, *, repo_id, revision, token, force_download, filename, **kwargs):
        if token is not False or not force_download or revision!=self.revision or repo_id!=self.repo:
            raise ValueError()
        # Use real read-only fixtures, deliberately returning an unrelated
        # payload in the corruption test. No scratch directory is required.
        return Path("LICENSE") if self.bad else Path("model")/filename


class HubTransfer(unittest.TestCase):
    def setUp(self):
        self.h = Stub()
        self.files = {"model.safetensors": Path("model/model.safetensors").read_bytes(),
                      "README.md": Path("model/README.md").read_bytes()}

    def call(self, **kwargs):
        with redirect_stdout(StringIO()):
            return release(self.h, self.h, self.files, "c"*40, **kwargs)

    def test_idempotent_authenticated_then_anonymous(self):
        receipt = self.call(publish=True)
        self.assertEqual(receipt, self.call(publish=True))
        self.assertEqual(receipt, self.call(public=self.h.repo))
        self.assertEqual(self.h.writes, ["new", "commit"])

    def test_deny_unknown_or_nonpublic(self):
        for content, private in [({"dataset": b"unrelated"}, False), ({}, True),
                                 ({"README.md": b"authored"}, False)]:
            self.h.objects, self.h.hidden = content, private
            with self.assertRaises(Stop):
                self.call(publish=True)
        self.assertFalse(self.h.writes)

    def test_no_create_after_ambiguous_failure(self):
        for code in (401, 403, 429, 502):
            self.h.status = code
            with self.assertRaises(Stop):
                self.call(publish=True)
        self.assertFalse(self.h.writes)

    def test_verify_never_creates(self):
        with self.assertRaises(Stop):
            self.call(public=self.h.repo)
        self.assertFalse(self.h.writes)

    def test_readback_detects_corruption_then_resumes(self):
        self.h.bad = True
        with self.assertRaisesRegex(Stop, "Anonymous download differs"):
            self.call(publish=True)
        self.h.bad = False
        self.call(publish=True)
        self.assertEqual(self.h.writes, ["new", "commit"])

    def test_batches_respect_size_and_manifest(self):
        data={"README.md":b"x","SHA256SUMS":b"y","model.safetensors":b"z"}
        data.update({f"profiles/{i}":b"test" for i in range(193)})
        data["a"]=data["b"]=b"x"*(5*1024**2)
        parts=list(batches(data,data))
        self.assertEqual(parts[-1][-3:],["README.md","model.safetensors","SHA256SUMS"])
        self.assertTrue(all(len(part)<=96 and sum(map(lambda k:len(data[k]),part))<=9*1024**2
                            for part in parts))
        self.assertCountEqual([x for g in parts for x in g],data)

    def test_resume_after_confirmed_part_and_lost_response(self):
        self.files.update({f"measurements/{i}":str(i).encode() for i in range(120)})
        original=self.h.create_commit
        def interrupted(**kw):
            original(**kw)
            raise ConnectionError()
        self.h.create_commit=interrupted
        with self.assertRaises(ConnectionError):
            self.call(publish=True)
        self.assertEqual(self.h.writes,["new","commit"])
        self.assertNotIn("README.md",self.h.objects)
        self.h.create_commit=original
        self.call(publish=True)
        self.assertEqual(self.h.writes,["new","commit","commit"])
        self.assertEqual(self.h.objects,{".gitattributes":b"attributes",**self.files})
