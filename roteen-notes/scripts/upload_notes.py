#!/usr/bin/env python3
"""Upload Roteen notes to Supabase Storage through its S3 interface.

Usage:
  python3 upload_notes.py Notes.zip            (no unzipping, no prefix needed)
  python3 upload_notes.py <zip | folder> [options]

Where files go: the folder path inside the zip (or under the folder you give)
is the path in the bucket. A zip from roteen-notes holds
Notes/<standard>/<subject>/<question folder>/..., so
Notes/10/physics/explain_ohms_law/x.md is stored as
<bucket>/10/physics/explain_ohms_law/x.md. The leading "Notes" is dropped.

Options:
  --bucket NAME     Storage bucket (default: $ROTEEN_BUCKET, else "Notes_V2")
  --prefix PATH     Only for loose question folders that don't carry the
                    standard/subject path, e.g. "10/physics" (default: none)
  --overwrite       Replace files that already exist (Supabase keeps no old
                    versions, so a replaced file is gone for good)
  --dry-run         Show what would be uploaded without uploading
  --check           Only test the connection: secrets, endpoint and bucket

Credentials never go in this file or on the command line. Put them in a
secrets file (recommended) or set them as environment variables:
  - Secrets file: roteen-supabase.env in your home folder, or the path in
    $ROTEEN_ENV_FILE. Copy roteen-supabase.env.example, fill in the four
    values, and keep it private. Environment variables, if set, win over it.
The four values are:
  SUPABASE_S3_ENDPOINT          https://<project_ref>.storage.supabase.co/storage/v1/s3
  SUPABASE_S3_REGION            your project's region, e.g. ap-south-1
  SUPABASE_S3_ACCESS_KEY_ID     from Project Settings > Storage > S3 access keys
  SUPABASE_S3_SECRET_ACCESS_KEY

What gets uploaded: each question folder's .md and .png files (the 6 delivered
files). Anything else (.txt working files, .svg, the zip itself) is skipped.
Objects are stored as <prefix>/<question folder>/<file name>.
"""
import argparse, os, sys, tempfile, zipfile

CONTENT_TYPES = {".md": "text/markdown; charset=utf-8", ".png": "image/png"}

def load_secrets_file():
    """Read KEY=value lines from the secrets file into the environment.
    Values already set in the environment are kept (they take priority)."""
    path = os.environ.get("ROTEEN_ENV_FILE") or os.path.join(os.path.expanduser("~"), "roteen-supabase.env")
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    return path

def connect(bucket):
    """Load secrets, build the S3 client and confirm the bucket is reachable."""
    # 3. Connect with the S3 keys from the secrets file / environment
    src = load_secrets_file()
    print(f"Using secrets from {src}" if src else "Using secrets from environment variables")
    need = ["SUPABASE_S3_ENDPOINT", "SUPABASE_S3_REGION", "SUPABASE_S3_ACCESS_KEY_ID", "SUPABASE_S3_SECRET_ACCESS_KEY"]
    missing = [n for n in need if not os.environ.get(n)]
    if missing:
        sys.exit("ERROR: missing " + ", ".join(missing) + ". Add them to ~/roteen-supabase.env "
                 "(see roteen-supabase.env.example) or set them as environment variables.")
    try:
        import boto3
        from botocore.config import Config
        from botocore.exceptions import ClientError
    except ImportError:
        sys.exit("ERROR: boto3 is not installed. Run: pip install boto3")
    s3 = boto3.client(
        "s3",
        endpoint_url=os.environ["SUPABASE_S3_ENDPOINT"],
        region_name=os.environ["SUPABASE_S3_REGION"],
        aws_access_key_id=os.environ["SUPABASE_S3_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["SUPABASE_S3_SECRET_ACCESS_KEY"],
        config=Config(s3={"addressing_style": "path"}, signature_version="s3v4"),
    )
    from botocore.exceptions import BotoCoreError
    try:
        s3.head_bucket(Bucket=bucket)
    except ClientError as e:
        code = e.response["Error"].get("Code")
        hint = ("Check the access key and secret." if code in ("403", "AccessDenied", "SignatureDoesNotMatch", "InvalidAccessKeyId")
                else "Create it in the Supabase dashboard (Storage > New bucket).")
        sys.exit(f"ERROR: bucket '{bucket}' not reachable ({code}). {hint}")
    except BotoCoreError as e:
        sys.exit(f"ERROR: could not connect to {os.environ['SUPABASE_S3_ENDPOINT']}. "
                 f"Check SUPABASE_S3_ENDPOINT and your internet connection. ({type(e).__name__})")

    return s3, ClientError

def find_question_folders(root):
    """Return folders that directly contain at least one .md file."""
    found = []
    for dirpath, _, files in os.walk(root):
        if any(f.endswith(".md") for f in files):
            found.append(dirpath)
    return sorted(found)

def main():
    ap = argparse.ArgumentParser(description="Upload Roteen notes to Supabase Storage (S3).")
    ap.add_argument("source", nargs="?")
    ap.add_argument("--bucket", default=os.environ.get("ROTEEN_BUCKET", "Notes_V2"))
    ap.add_argument("--prefix", default="")
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        connect(a.bucket)
        print(f"Connection OK: bucket '{a.bucket}' is reachable with these keys.")
        return
    if not a.source:
        ap.error("give a zip or folder to upload (or --check)")

    # 1. Unpack a zip into a temporary folder, or use the folder as given
    tmp = None
    if a.source.lower().endswith(".zip"):
        tmp = tempfile.mkdtemp(prefix="roteen-upload-")
        with zipfile.ZipFile(a.source) as z:
            z.extractall(tmp)
        root = tmp
    elif os.path.isdir(a.source):
        root = a.source
    else:
        sys.exit(f"ERROR: {a.source} is neither a .zip nor a folder")

    # 2. Plan the uploads: one entry per .md / .png file in each question folder
    plan = []
    for qdir in find_question_folders(root):
        rel = os.path.relpath(qdir, root).replace(os.sep, "/")
        parts = [p for p in rel.split("/") if p not in ("", ".")]
        if parts and parts[0] == "Notes":
            parts = parts[1:]                      # Notes/10/physics/x -> 10/physics/x
        if not parts:                              # the source folder itself is a question folder
            parts = [os.path.basename(os.path.abspath(qdir))]
        for f in sorted(os.listdir(qdir)):
            ext = os.path.splitext(f)[1].lower()
            if ext in CONTENT_TYPES:
                key = "/".join(p for p in (a.prefix.strip("/"), *parts, f) if p)
                plan.append((os.path.join(qdir, f), key, CONTENT_TYPES[ext]))
    if not plan:
        sys.exit("ERROR: no question folders with .md files found")
    # Every file must land under <standard>/<subject>/<question folder>/ in the bucket.
    shallow = sorted({k.rsplit("/", 1)[0] for _, k, _ in plan if k.count("/") < 3})
    if shallow:
        sys.exit("ERROR: these folders have no standard/subject path, so they would land at the top of the bucket:\n  "
                 + "\n  ".join(shallow)
                 + "\nUse the newer zip from roteen-notes (its paths look like Notes/10/physics/<question>/), "
                 "or add --prefix, e.g. --prefix 10/physics. Nothing was uploaded.")
    print(f"{len(plan)} files in {len({k.rsplit('/', 1)[0] for _, k, _ in plan})} question folder(s) -> bucket '{a.bucket}'")

    if a.dry_run:
        for path, key, ctype in plan:
            print(f"  would upload {key}  ({ctype}, {os.path.getsize(path)} bytes)")
        return

    s3, ClientError = connect(a.bucket)

    def exists(key):
        try:
            s3.head_object(Bucket=a.bucket, Key=key); return True
        except ClientError as e:
            if e.response["Error"].get("Code") in ("404", "NoSuchKey", "NotFound"):
                return False
            raise

    # 4. Upload, never silently replacing, then confirm each file arrived intact
    up = skipped = failed = 0
    for path, key, ctype in plan:
        size = os.path.getsize(path)
        try:
            if not a.overwrite and exists(key):
                print(f"  SKIP   {key} (already exists; use --overwrite to replace)"); skipped += 1; continue
            with open(path, "rb") as fh:
                s3.put_object(Bucket=a.bucket, Key=key, Body=fh, ContentType=ctype)
            head = s3.head_object(Bucket=a.bucket, Key=key)
            if head["ContentLength"] != size:
                raise RuntimeError(f"size mismatch: local {size}, stored {head['ContentLength']}")
            print(f"  OK     {key} ({size} bytes)"); up += 1
        except Exception as e:
            print(f"  FAILED {key}: {e}"); failed += 1
    print(f"Done: {up} uploaded, {skipped} skipped, {failed} failed.")
    sys.exit(1 if failed else 0)

if __name__ == "__main__":
    main()
