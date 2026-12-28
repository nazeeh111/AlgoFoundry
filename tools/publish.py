"""Publish a pinned public model snapshot with the official Hugging Face client.

Without flags this verifies a local package offline. The client owns all
authentication. No secrets belong in the repository or command line.
"""
from __future__ import annotations
import argparse
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import sys
import zipfile

if __package__:
    from .bundle import at_revision, git, hub_files
else:
    from bundle import at_revision, git, hub_files

ENDPOINT = "https://huggingface.co"
AF3 = "993097fded4add6f3b799c3bb80a205a2facbb3d32d08e6f4b03a6c2482cb45c"


class Stop(ValueError):
    pass


def check(condition, message):
    if not condition:
        raise Stop(message)


def read_bundle(path, source):
    with zipfile.ZipFile(path) as z:
        revision = z.read("SOURCE_REVISION.txt").decode("ascii").strip()
        check(re.fullmatch("[0-9a-f]{40}", revision), "Invalid source identifier")
        expected = git("rev-parse", "--verify", source+"^{commit}").decode().strip()
        check(revision == expected, "Unexpected source revision. Rebuild or specify --source.")
        files = hub_files(revision, at_revision(revision))
        check(sorted(z.namelist()) == sorted(files), "Unexpected package member list")
        for name, data in files.items():
            check(z.read(name) == data, "Package content differs from the source revision")
        check(sha256(files["model.safetensors"]).hexdigest() == AF3, "Unexpected AF3 weights")
        return revision, files


def matches(remote, data):
    if remote.size != len(data):
        return False
    if remote.lfs:
        return remote.lfs.sha256 == sha256(data).hexdigest()
    header = b"blob "+str(len(data)).encode()+b"\0"
    return remote.blob_id == sha1(header+data).hexdigest()


def missing(info, repo, files):
    """Allow a clean repository, exact retry or verified subset. Never overwrite."""
    check(info.id == repo and info.private is False and not getattr(info, "gated", None),
          "Repository is not the expected public, ungated model")
    check(re.fullmatch("[0-9a-f]{40}", info.sha or ""), "Cannot confirm repository revision")
    check(info.siblings is not None, "Missing remote file listing")
    remote = {v.rfilename: v for v in info.siblings if v.rfilename != ".gitattributes"}
    check(remote.keys() <= files.keys(), "Unrelated files found in the destination")
    check(all(matches(meta, files[key]) for key, meta in remote.items()),
          "Existing data differs. No remote file will be replaced.")
    return sorted(files.keys()-remote.keys())


def batches(names, files):
    """Bound each commit and leave the completion manifest for last."""
    last={"README.md":1,"model.safetensors":2,"SOURCE_REVISION.txt":3,"SHA256SUMS":4}
    chunk=[]
    size=0
    for name in sorted(names, key=lambda k:(last.get(k,0),k)):
        length=len(files[name])
        if chunk and (len(chunk)>=96 or size+length>9*1024**2):
            yield chunk
            chunk=[]
            size=0
        chunk.append(name)
        size+=length
    if chunk:
        yield chunk


def release(api, client, files, revision, *, publish=False, public=None, cache=Path("build/hub-cache")):
    if public:
        check(not publish, "Read-only verification cannot upload")
        repo = public
    else:
        repo = api.whoami()["name"]+"/AlgoFoundry"
    check(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}/AlgoFoundry", repo), "Unexpected model name")
    def inspect():
        return api.repo_info(repo, repo_type="model", files_metadata=True)
    print("Destination", ENDPOINT+"/"+repo, flush=True)
    try:
        info = inspect()
    except client.errors.RepositoryNotFoundError as exc:
        check(getattr(exc.response, "status_code", None) == 404,
              "No confirmed 404. Check account access before retrying.")
        check(publish, "Public model absent. Use --publish to create it.")
        api.create_repo(repo_id=repo, repo_type="model", private=False, exist_ok=False)
        info = inspect()
    pending = missing(info, repo, files)
    print("Inspected revision", info.sha, "missing files", len(pending), flush=True)
    if pending:
        check(publish, "Snapshot is incomplete")
        todo = set(pending)
        groups = list(batches(pending, files))
        for j,group in enumerate(groups,1):
            additions = [client.CommitOperationAdd(path_in_repo=name, path_or_fileobj=files[name])
                         for name in group]
            result = api.create_commit(repo_id=repo, repo_type="model", operations=additions,
                                       parent_commit=info.sha, num_threads=1,
                                       commit_message=f"Release {revision[:12]} part {j} of {len(groups)}")
            info = inspect()
            check(result.oid == info.sha, "Remote head differs from the upload response")
            todo.difference_update(group)
            check(set(missing(info,repo,files))==todo, "Remote changed during upload")
            print("Verified batch",j,"of",len(groups),"files remaining",len(todo),flush=True)
    check(not missing(info, repo, files), "Incomplete metadata readback")
    observed = {}
    for name in ("model.safetensors", "config.json", "README.md", "SOURCE_REVISION.txt",
                 "model/boundary.json", "model/selector.json", "model/fold.json",
                 "model/parity-control.json", "model/contrast.json", "model/second.json",
                 "model/edits.json", "model/second-edits.json", "results/mini/selected.json",
                 "model/law.json", "model/query-order.json", "model/interaction.json",
                 "paper/experiments/experiments.pdf", "paper/experiments/source.zip",
                 "paper/precision/precision.pdf", "paper/precision/source.zip", "paper/precision/arxiv.zip",
                 "model/round-short.json", "model/scan.json", "model/scan-expanded.json",
                 "model/guard.json", "model/period.json", "model/section.json", "model/round.json",
                 "model/round-joint.json", "model/marginal.json",
                 "model/guard.safetensors", "model/period.safetensors", "model/section.safetensors",
                 "model/round.safetensors", "model/round-joint.safetensors", "model/marginal.safetensors",
                 "results/staircase.json", "results/marginal-limit.json",
                 "model/correction.json", "model/intervention.json", "model/frontier.json",
                 "model/remaining.json", "model/acquisition.json", "model/centering.json",
                 "model/screen.json", "model/blend.json", "model/read-order.json",
                 "results/program-map.json", "results/proof-game.json", "results/teaching-order.json",
                 "results/centering/models/conditional.json", "results/centering/check.json",
                 "model/committee.json","results/committee/growing.json",
                 "results/committee/growing-clock.json","results/committee/growing-check.json",
                 "model/trial-order.json", "results/experiment-order/clock-check.json",
                 "results/experiment-order/study-check.json", "results/experiment-order/ties-check.json",
                 "results/rice/clock-check.json","results/rice/unclocked-check.json","results/rice/packed.txt",
                 "paper/tiles/tiles.pdf", "paper/tiles/source.zip", "paper/tiles/arxiv.zip",
                 "paper/rice/rice.pdf", "paper/rice/source.zip", "paper/rice/arxiv.zip",
                 "paper/transfer/transfer.pdf", "paper/transfer/source.zip", "paper/transfer/arxiv.zip",
                 "paper/evidence/evidence.pdf", "paper/evidence/source.zip", "paper/evidence/arxiv.zip",
                 "SHA256SUMS"):
        if name not in files:
            continue
        filename = client.hf_hub_download(repo_id=repo, filename=name, revision=info.sha,
                                         force_download=True, token=False,
                                         cache_dir=cache, endpoint=ENDPOINT)
        raw = Path(filename).read_bytes()
        check(raw == files[name], "Anonymous download differs from the pinned snapshot")
        observed[name] = sha256(raw).hexdigest()
    check(observed.get("model.safetensors") == AF3, "Weight readback failed")
    check(inspect().sha == info.sha, "Remote changed during verification")
    return dict(repository=repo, hub_sha=info.sha, git_sha=revision, files=len(files),
                downloaded_sha256=observed)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bundle", type=Path, default=Path("dist/release/AlgoFoundry-AF3-Hub.zip"))
    p.add_argument("--source", default="HEAD", help="Git revision the ZIP was built from")
    action = p.add_mutually_exclusive_group()
    action.add_argument("--publish", action="store_true", help="Publish to the signed-in user's public AlgoFoundry repository")
    action.add_argument("--inspect", action="store_true", help="Check the signed-in user's snapshot")
    action.add_argument("--verify", metavar="USER/AlgoFoundry", help="Check a public snapshot anonymously")
    args = p.parse_args()
    revision, files = read_bundle(args.bundle, args.source)
    print("Verified locally", revision, len(files), "files", flush=True)
    if not (args.publish or args.verify or args.inspect):
        return
    import huggingface_hub as client
    from huggingface_hub import errors
    from huggingface_hub.utils import disable_progress_bars
    disable_progress_bars()
    api = client.HfApi(endpoint=ENDPOINT, token=False if args.verify else True)
    receipt = release(api, client, files, revision, publish=args.publish, public=args.verify)
    out = Path("build")/("hub-"+receipt["hub_sha"]+".json")
    raw = json.dumps(receipt, sort_keys=True, indent=2)+"\n"
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        check(out.read_text() == raw, "Receipt path already has different content")
    else:
        with out.open("x") as f:
            f.write(raw)
    print("Verified", ENDPOINT+"/"+receipt["repository"]+"/tree/"+receipt["hub_sha"])
    print("Readback receipt", out)


if __name__ == "__main__":
    try:
        main()
    except Stop as e:
        sys.exit(str(e))
    except Exception as e:
        # Do not print credentials, HTTP headers or temporary signed URLs.
        status = getattr(getattr(e, "response", None), "status_code", None)
        sys.exit(f"{type(e).__name__}"+(f" (HTTP {status})" if status else "")+
                 ". Verify the source bundle and Hub access before retrying.")
