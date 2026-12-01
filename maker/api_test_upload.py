"""One-off test of the YouTube Data API connection (run by hand from the Actions tab).

1. Shows which YouTube channel the saved sign-in belongs to (channels.list)
2. Uploads ONE already-made short as PRIVATE with a clear test title (videos.insert)
3. Reads the new video's status back (videos.list)

It does not touch the normal posting queue or Zapier. Needs the 3 secrets
YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.
"""
import os
import re
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    cid, secret, token = (os.environ.get(k, "").strip() for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))
    missing = [k for k, v in (("YT_CLIENT_ID", cid), ("YT_CLIENT_SECRET", secret), ("YT_REFRESH_TOKEN", token)) if not v]
    if missing:
        sys.exit("Missing secrets: " + ", ".join(missing))

    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    creds = Credentials(
        None, refresh_token=token, client_id=cid, client_secret=secret,
        token_uri="https://oauth2.googleapis.com/token",
        scopes=["https://www.googleapis.com/auth/youtube.upload",
                "https://www.googleapis.com/auth/youtube.readonly"],
    )
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)

    # 1) which channel?
    ch = yt.channels().list(part="snippet", mine=True).execute()
    items = ch.get("items", [])
    if not items:
        sys.exit("Signed in, but this Google account has no YouTube channel selected.")
    print(f"STEP 1 OK - signed-in channel: {items[0]['snippet']['title']} ({items[0]['id']})")

    # 2) upload one existing short (the newest one in the Nafse feed) as PRIVATE
    feed = (ROOT / "feeds" / "nafse.xml").read_text(encoding="utf-8")
    link = re.search(r'<enclosure url="([^"]+)"', feed).group(1)
    tmp = Path(tempfile.mkdtemp()) / "test.mp4"
    urllib.request.urlretrieve(link, tmp)
    print(f"Downloaded test video ({tmp.stat().st_size // 1024} KB)")
    body = {
        "snippet": {
            "title": "API test - TRADE IT Shorts Studio (private, please ignore)",
            "description": "Private test upload made with the YouTube Data API by TRADE IT Shorts Studio.",
            "categoryId": "27",
        },
        "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False},
    }
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(tmp), mimetype="video/mp4", chunksize=-1, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    print(f"STEP 2 OK - uploaded as private: https://youtu.be/{vid}")

    # 3) read it back
    v = yt.videos().list(part="status,snippet", id=vid).execute()["items"][0]
    print(f"STEP 3 OK - status: {v['status'].get('uploadStatus')}, privacy: {v['status'].get('privacyStatus')}")
    print("All good. The API connection works.")


if __name__ == "__main__":
    main()
