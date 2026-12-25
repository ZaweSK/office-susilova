#!/usr/bin/env python3
"""Upload build/ to the web server over verified FTPS, then check the live site.

Run by .github/workflows/deploy.yml. Uses only the Python standard library.

- Files are compared by content, not by size or date, so a change that keeps
  the size (typically index.html) is always noticed.
- index.html goes last, so visitors never get a page whose files are missing.
- Each file is uploaded under a temporary name and then renamed into place, so
  an interrupted upload never leaves a half-written file on the site.
- Nothing on the server is ever deleted, and .htaccess is never touched.

Environment: FTP_HOST, FTP_USER, FTP_PASS, FTP_REMOTE_DIR, LIVE_URL,
             FTP_PORT (optional, default 21)
"""
import argparse
import ftplib
import hashlib
import os
import re
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CONNECTIONS = 4
ATTEMPTS = 3
SKIP = {".htaccess", ".DS_Store"}
INDEX = "index.html"
TMP_SUFFIX = ".deploy-tmp"

local = threading.local()


def connect():
    # The default context requires a trusted certificate that matches FTP_HOST.
    ftp = ftplib.FTP_TLS(context=ssl.create_default_context(), timeout=60)
    ftp.connect(os.environ["FTP_HOST"], int(os.environ.get("FTP_PORT") or 21))
    ftp.login(os.environ["FTP_USER"], os.environ["FTP_PASS"])  # AUTH TLS first
    ftp.prot_p()  # encrypt file transfers too
    ftp.cwd(os.environ["FTP_REMOTE_DIR"])
    return ftp


def with_ftp(action):
    """Run action(ftp) on this thread's connection, reconnecting on failure."""
    for attempt in range(1, ATTEMPTS + 1):
        try:
            if getattr(local, "ftp", None) is None:
                local.ftp = connect()
            return action(local.ftp)
        except (ssl.SSLCertVerificationError, ftplib.error_perm):
            local.ftp = None
            raise  # wrong certificate, login or permission: retrying is no help
        except (OSError, EOFError, ftplib.Error) as error:
            local.ftp = None
            if attempt == ATTEMPTS:
                raise
            print(f"  retrying after {type(error).__name__}")
            time.sleep(2 * attempt)


def list_dir(path):
    """Return {name: facts} of a directory on the server."""
    return with_ftp(
        lambda ftp: {n: f for n, f in ftp.mlsd(path or ".") if n not in (".", "..")}
    )


def download(path):
    chunks = []

    def action(ftp):
        chunks.clear()
        ftp.retrbinary(f"RETR {path}", chunks.append)

    with_ftp(action)
    return b"".join(chunks)


def remote_hash(path):
    digest = None

    def action(ftp):
        nonlocal digest
        digest = hashlib.sha256()
        ftp.retrbinary(f"RETR {path}", digest.update, blocksize=1 << 16)

    with_ftp(action)
    return digest.hexdigest()


def upload(build, path):
    source = build / path
    temporary = path + TMP_SUFFIX

    def action(ftp):
        with source.open("rb") as handle:
            ftp.storbinary(f"STOR {temporary}", handle, blocksize=1 << 16)
        ftp.voidcmd("TYPE I")
        if ftp.size(temporary) != source.stat().st_size:
            raise OSError(f"incomplete upload of {path}")
        ftp.rename(temporary, path)

    with_ftp(action)
    print(f"  uploaded {path}", flush=True)


def plan(build, files, pool):
    """Compare build/ with the server: (missing dirs, new files, changed files)."""
    dirs = sorted({str(p) for f in files for p in Path(f).parents if str(p) != "."})
    server = {"": list_dir("")}
    missing_dirs = []
    for directory in dirs:  # sorted, so parents come first
        parent, _, name = directory.rpartition("/")
        if name in server.get(parent, {}):
            server[directory] = list_dir(directory)
        else:
            missing_dirs.append(directory)

    new, changed, same_size = [], [], []
    for path in files:
        parent, _, name = path.rpartition("/")
        facts = server.get(parent, {}).get(name)
        if facts is None:
            new.append(path)
        elif int(facts.get("size", -1)) != (build / path).stat().st_size:
            changed.append(path)
        else:
            same_size.append(path)

    for path, digest in zip(same_size, pool.map(remote_hash, same_size)):
        if digest != hashlib.sha256((build / path).read_bytes()).hexdigest():
            changed.append(path)
    return missing_dirs, new, sorted(changed), server[""]


def check_htaccess(build, server_root):
    if ".htaccess" not in server_root:
        sys.exit("The server has no .htaccess, so pages like /lucia would break. Stopping.")
    if download(".htaccess") != (build / ".htaccess").read_bytes():
        print(
            "::warning::public/.htaccess differs from the server's copy. "
            "The deploy never changes that file on the server."
        )


def fetch(url):
    request = urllib.request.Request(
        url, headers={"Cache-Control": "no-cache", "User-Agent": "site-deploy-check"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.status, response.read()


def verify(build):
    """The live pages and their JS/CSS must be byte-identical to the build."""
    base = os.environ["LIVE_URL"].rstrip("/")
    index = (build / INDEX).read_bytes()
    expected = {"/": index, "/lucia": index}
    for asset in bundle_files(index):
        expected["/" + asset] = (build / asset).read_bytes()

    problems = []
    for attempt in range(6):
        if attempt:
            time.sleep(10)
        problems = []
        for path, content in expected.items():
            try:
                # The query avoids getting an old copy from a cache.
                status, body = fetch(f"{base}{path}?check={time.time_ns()}")
                if status != 200 or body != content:
                    problems.append(f"{path}: HTTP {status}, not the new version")
            except (urllib.error.URLError, OSError) as error:
                problems.append(f"{path}: {error}")
        if not problems:
            for path in expected:
                print(f"  OK {path}")
            return
        print(f"  not live yet: {'; '.join(problems)}", flush=True)
    sys.exit("The live site does not serve the new version.")


def bundle_files(index):
    return re.findall(r'(?:src|href)="/(static/[^"]+)"', index.decode())


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--build", type=Path, default=Path("build"))
    parser.add_argument("--backup", type=Path, help="only save the live index.html in this folder")
    parser.add_argument("--dry-run", action="store_true", help="only list what would be uploaded")
    args = parser.parse_args()
    build = args.build

    if args.backup:
        args.backup.mkdir(parents=True, exist_ok=True)
        (args.backup / INDEX).write_bytes(download(INDEX))
        print("Saved a copy of the live index.html")
        return

    if not (build / INDEX).is_file():
        sys.exit("There is no build/index.html. Nothing was uploaded.")
    bundle = bundle_files((build / INDEX).read_bytes())
    if not bundle or not all((build / asset).is_file() for asset in bundle):
        sys.exit("The build is incomplete. Nothing was uploaded.")

    files = sorted(
        path.relative_to(build).as_posix()
        for path in build.rglob("*")
        if path.is_file() and path.name not in SKIP
    )

    with ThreadPoolExecutor(CONNECTIONS) as pool:
        print(f"Comparing {len(files)} files with the server", flush=True)
        missing_dirs, new, changed, server_root = plan(build, files, pool)
        check_htaccess(build, server_root)

        for path in new:
            print(f"  new      {path}")
        for path in changed:
            print(f"  changed  {path}")
        print(f"{len(new)} new, {len(changed)} changed, {len(files) - len(new) - len(changed)} unchanged")

        if args.dry_run:
            print("Dry run: nothing was uploaded.")
            return

        for directory in missing_dirs:
            with_ftp(lambda ftp: ftp.mkd(directory))
        pending = [path for path in new + changed if path != INDEX]
        # Hashed bundles first, then everything else, and index.html at the end.
        for group in (
            [p for p in pending if p.startswith("static/")],
            [p for p in pending if not p.startswith("static/")],
        ):
            list(pool.map(lambda path: upload(build, path), group))
        upload(build, INDEX)

    print("Checking the live site", flush=True)
    verify(build)
    print("The new version is live.")


if __name__ == "__main__":
    main()
