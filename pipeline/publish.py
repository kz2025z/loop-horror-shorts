"""Post a rendered part.

  python pipeline/publish.py youtube EP.json VIDEO.mp4 DATE     schedule on YouTube for the slot time on DATE (YYYY-MM-DD, IST)
  python pipeline/publish.py instagram EP.json VIDEO.mp4 DATE   upload to Buffer now, share as a Reel at the slot time
  python pipeline/publish.py record EP.json DATE                add the part to series/state.json
  python pipeline/publish.py whoami                             show which YouTube channel the token posts to
  python pipeline/publish.py check                              check the YouTube and Buffer sign-ins (posts nothing)

Environment: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN, BUFFER_API_KEY.
"""
import base64, datetime as dt, json, os, sys, time
from zoneinfo import ZoneInfo

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slots as S  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IST = ZoneInfo("Asia/Kolkata")
YT_API = "https://www.googleapis.com/youtube/v3"
YT_UP = "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status"
BUF = "https://api.buffer.com"
BUF_UP = "https://uploads.buffer.com/uploads"
TAGS = ["horror story", "scary story", "ghost story", "4:44", "444", "room 444", "liminal space", "liminal horror",
        "analog horror", "exit 8", "backrooms", "cctv horror", "haunted apartment", "scary text message", "horror shorts",
        "scary shorts", "creepy shorts", "horror series"]
HASHTAGS = "#horrorstory #scarystories #ghoststory #liminalspace #analoghorror"   # Instagram allows 5 at most


def slot_time(ep, date):
    return S.at(ep["slot"], date)


def next_line(ep):
    return S.next_text(ep)[0]   # "Part 8 tonight, 9:44 PM IST", the same as the end card


def caption(ep):
    """Instagram caption: a keyword-rich first line, the comment question, the next part, 5 hashtags."""
    return (f"{ep['instagram_hook']}\n\n👁 {ep['question']['say']}\n"
            f"{next_line(ep)}. Follow so you don't miss it.\n\n{HASHTAGS}")


# ------------------------------------------------------------------ YouTube
_tok = {}


def yt_token():
    if _tok.get("exp", 0) > time.time() + 60:
        return _tok["t"]
    r = requests.post("https://oauth2.googleapis.com/token", timeout=30, data={
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ.get("YT_CLIENT_SECRET", ""),
        "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"})
    if r.status_code >= 300:
        sys.exit(f"YouTube sign-in failed ({r.status_code}): {r.text[:200]}\n"
                 "If it says invalid_grant, the refresh token expired: make a new one in the OAuth Playground.")
    d = r.json(); _tok.update(t=d["access_token"], exp=time.time() + d.get("expires_in", 3600))
    return _tok["t"]


def channel_title():
    r = requests.get(f"{YT_API}/channels", params={"part": "snippet", "mine": "true"},
                     headers={"Authorization": f"Bearer {yt_token()}"}, timeout=30)
    r.raise_for_status()
    return r.json()["items"][0]["snippet"]["title"]


def youtube(ep, video, date):
    title = channel_title()
    if "kept awake" not in title.lower() and os.environ.get("SERIES_CHANNEL", "kept awake") not in title.lower():
        sys.exit(f"Refusing: the YouTube token posts to '{title}', not the horror channel.")
    when = slot_time(ep, date)
    state = json.load(open(os.path.join(ROOT, "series", "state.json")))
    prev = state["episodes"][-1].get("youtube", "") if state["episodes"] else ""
    first = state["episodes"][0].get("youtube", "") if state["episodes"] else ""
    sib = os.path.join(os.path.dirname(os.path.abspath(video)), "ep_444.json")
    if ep["slot"] == "555" and os.path.exists(sib):
        prev = json.load(open(sib)).get("youtube", prev)
    desc = (f"{ep['youtube_hook']}\n\n👁 {ep['question']['say']}\n🔔 {next_line(ep)}. Subscribe so you don't miss it.\n\n"
            + (f"Previous part: {prev}\n" if prev else "") + (f"Start from Part 1: {first}\n" if first else "")
            + "\nAn Exit 8–style loop horror series: a liminal hallway, CCTV footage, and a room that should stay closed."
            "\n\n#horrorstory #liminalspace #analoghorror #scarystories #shorts")
    body = {"snippet": {"title": ep["youtube_title"][:100], "description": desc[:4900], "categoryId": "1",
                        "tags": TAGS, "defaultLanguage": "en"},
            "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}}
    size = os.path.getsize(video)
    r = requests.post(YT_UP, data=json.dumps(body), timeout=60, headers={
        "Authorization": f"Bearer {yt_token()}", "Content-Type": "application/json; charset=UTF-8",
        "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)})
    if r.status_code >= 300:
        sys.exit(f"YouTube upload init failed {r.status_code}: {r.text[:400]}")
    with open(video, "rb") as fh:
        r2 = requests.put(r.headers["Location"], data=fh, timeout=1800,
                          headers={"Authorization": f"Bearer {yt_token()}", "Content-Type": "video/mp4"})
    if r2.status_code >= 300:
        sys.exit(f"YouTube upload failed {r2.status_code}: {r2.text[:400]}")
    vid = r2.json()["id"]
    ep["youtube"] = f"https://youtube.com/shorts/{vid}"; ep["youtube_id"] = vid
    print(f"YouTube: {ep['youtube']} uploaded as private; it is made public at {when:%d %b %H:%M} IST")


def youtube_public(ep):
    """YouTube ignores publishAt for this API project, so the video is switched to public at the slot time instead."""
    vid = ep.get("youtube_id")
    if not vid:
        print("::warning::no YouTube video to make public"); return
    for attempt in range(3):
        r = requests.put(f"{YT_API}/videos?part=status", timeout=30, headers={"Authorization": f"Bearer {yt_token()}"},
                         json={"id": vid, "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False,
                                                     "containsSyntheticMedia": True, "embeddable": True,
                                                     "license": "youtube", "publicStatsViewable": True}})
        if r.status_code < 300 and r.json()["status"]["privacyStatus"] == "public":
            print("YouTube public:", ep["youtube"]); return
        print("retry make public:", r.status_code, r.text[:200]); time.sleep(20)
    print("::error::could not make the YouTube video public")


# ------------------------------------------------------------------ Instagram (Buffer)
def gql(q, v=None):
    for _ in range(5):
        r = requests.post(BUF, json={"query": q, "variables": v or {}}, timeout=60,
                          headers={"Authorization": f"Bearer {os.environ['BUFFER_API_KEY']}", "Content-Type": "application/json"})
        if r.status_code == 429:
            time.sleep(int(r.headers.get("Retry-After", "30"))); continue
        r.raise_for_status(); d = r.json()
        if d.get("errors"):
            raise RuntimeError(json.dumps(d["errors"])[:500])
        return d["data"]
    raise RuntimeError("Buffer kept rate-limiting")


def buffer_ig():
    oid = gql("query { account { organizations { id } } }")["account"]["organizations"][0]["id"]
    chs = gql("query($i: ChannelsInput!) { channels(input: $i) { id name displayName service } }",
              {"i": {"organizationId": oid}})["channels"]
    ig = os.environ.get("BUFFER_INSTAGRAM_CHANNEL_ID") or next(
        (c["id"] for c in chs if c["service"] == "instagram"
         and "keptawake" in ((c.get("name") or "") + (c.get("displayName") or "")).lower().replace(" ", "")), None)
    if not ig:
        sys.exit("No Kept Awake Tales Instagram channel in Buffer")
    return oid, ig


def check():
    """Read-only: fail early if a sign-in is missing or points at the wrong account, before any rendering."""
    title = channel_title()
    if "kept awake" not in title.lower():
        sys.exit(f"The YouTube token posts to '{title}', not the horror channel.")
    print("YouTube channel:", title)
    buffer_ig()
    print("Buffer: Kept Awake Tales Instagram channel found")


def instagram(ep, video, date):
    oid, ig = buffer_ig()
    size = os.path.getsize(video)
    meta = ",".join(f"{k} {base64.b64encode(v.encode()).decode()}" for k, v in
                    (("filename", os.path.basename(video)), ("organizationId", oid)))
    with open(video, "rb") as fh:
        r = requests.post(BUF_UP, data=fh, timeout=600, headers={
            "Authorization": f"Bearer {os.environ['BUFFER_API_KEY']}", "Tus-Resumable": "1.0.0",
            "Content-Type": "application/offset+octet-stream", "Upload-Length": str(size), "Upload-Metadata": meta})
    if r.status_code not in (200, 201):
        sys.exit(f"Buffer upload failed {r.status_code}: {r.text[:300]}")
    asset = r.json()["id"]
    for _ in range(60):
        d = gql("query($i: AssetsInput!) { assets(input: $i) { edges { node { id status } } } }",
                {"i": {"organizationId": oid, "ids": [asset]}})["assets"]["edges"]
        st = d[0]["node"]["status"] if d else "ready"
        if st in (None, "ready"):
            break
        if st == "failed":
            sys.exit("Buffer could not process the video")
        time.sleep(5)
    text = caption(ep)
    when = slot_time(ep, date)
    wait = (when - dt.datetime.now(dt.timezone.utc)).total_seconds() - 30
    if wait > 0:
        print(f"waiting {wait / 60:.1f} min until {when:%H:%M} IST", flush=True); time.sleep(wait)
    if os.environ.get("YT_REFRESH_TOKEN"):
        youtube_public(ep)
    res = gql("""mutation($input: CreatePostInput!) { createPost(input: $input) {
                 ... on PostActionSuccess { post { id } } ... on MutationError { message } } }""",
              {"input": {"channelId": ig, "text": text, "schedulingType": "automatic", "mode": "shareNow",
                         "assets": [{"video": {"id": asset}}],
                         "metadata": {"instagram": {"type": "reel", "shouldShareToFeed": True}}}})["createPost"]
    if res.get("message"):
        sys.exit("Buffer refused: " + res["message"])
    print("Instagram reel sent:", res["post"]["id"])


def record(ep, date):
    path = os.path.join(ROOT, "series", "state.json")
    state = json.load(open(path))
    if any(e["part"] == ep["part"] for e in state["episodes"]):
        return
    state["episodes"].append({"part": ep["part"], "date": date, "slot": ep["slot"], "title": ep["episode_title"],
                              "youtube": ep.get("youtube", ""), "summary": ep["summary"], "cliffhanger": ep["cliffhanger"]})
    if ep.get("season_end"):
        state["episodes"][-1]["season_end"] = True        # the daily job stops here until the next season is set up
    state["next_part"] = ep["part"] + 1
    json.dump(state, open(path, "w"), indent=1, ensure_ascii=False)
    print("recorded part", ep["part"])


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "whoami":
        print(channel_title()); sys.exit()
    if cmd == "check":
        check(); sys.exit()
    if cmd == "caption":
        print(caption(json.load(open(sys.argv[2])))); sys.exit()
    ep = json.load(open(sys.argv[2]))
    if cmd == "youtube":
        youtube(ep, sys.argv[3], sys.argv[4]); json.dump(ep, open(sys.argv[2], "w"), indent=1, ensure_ascii=False)
    elif cmd == "instagram":
        instagram(ep, sys.argv[3], sys.argv[4])
    elif cmd == "golive":
        youtube_public(ep)
    elif cmd == "record":
        record(ep, sys.argv[3])
