"""TfL JamCam + CCTV analysis for TBN Sentinel — list, same-origin proxy, location-aware AI.
Isolated blueprint; touches no video-agent files. (c) 2026 Hardin Enterprises Ltd."""
from flask import Blueprint, jsonify, request, Response
import urllib.request, urllib.error, json, time, os, base64, hashlib, uuid, datetime

cctv_tfl = Blueprint("cctv_tfl", __name__)
try:
    from .tbn_signing import sign_response
except Exception:
    sign_response = None
_EV_DIR = "data/cctv_evidence"

_UA = {"User-Agent": "Mozilla/5.0 (TBN-Sentinel CCTV)"}
_TFL_URL = "https://api.tfl.gov.uk/Place/Type/JamCam"
_ALLOW_HOST = "jamcams.tfl.gov.uk"
_cache = {"ts": 0, "data": None}
_GKEY = os.environ.get("GEMINI_API_KEY", "")
_GMODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")


def _fetch_list():
    now = time.time()
    if _cache["data"] and now - _cache["ts"] < 150:
        return _cache["data"]
    req = urllib.request.Request(_TFL_URL, headers=_UA)
    raw = json.load(urllib.request.urlopen(req, timeout=30))
    out = []
    for c in raw:
        props = {p.get("key"): p.get("value") for p in c.get("additionalProperties", [])}
        out.append({"id": c.get("id"), "name": c.get("commonName"),
                    "lat": c.get("lat"), "lon": c.get("lon"),
                    "available": str(props.get("available")).lower() == "true",
                    "video": props.get("videoUrl"), "image": props.get("imageUrl")})
    _cache["data"] = out
    _cache["ts"] = now
    return out


@cctv_tfl.route("/api/cctv/tfl-list")
def tfl_list():
    try:
        data = _fetch_list()
        q = (request.args.get("q") or "").strip().lower()
        if q:
            data = [c for c in data if q in (c["name"] or "").lower()]
        return jsonify({"success": True, "count": len(data), "cameras": data[:400]})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 502


@cctv_tfl.route("/api/cctv/tfl-proxy")
def tfl_proxy():
    u = request.args.get("u", "")
    if not u.startswith("https://") or _ALLOW_HOST not in u:
        return ("forbidden", 403)
    headers = dict(_UA)
    rng = request.headers.get("Range")
    if rng:
        headers["Range"] = rng
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=headers), timeout=30)
        data = r.read()
        resp = Response(data, status=getattr(r, "status", 200),
                        content_type=r.headers.get("Content-Type", "application/octet-stream"))
        for h in ("Content-Range", "Content-Length"):
            v = r.headers.get(h)
            if v:
                resp.headers[h] = v
        resp.headers["Accept-Ranges"] = "bytes"
        resp.headers["Cache-Control"] = "no-store"
        resp.headers["Access-Control-Allow-Origin"] = "*"
        return resp
    except urllib.error.HTTPError as e:
        return (str(e), e.code)
    except Exception as e:
        return (str(e), 502)


def _gemini_json(prompt, b64):
    payload = {"contents": [{"parts": [
        {"inline_data": {"mime_type": "image/jpeg", "data": b64}},
        {"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 2048,
                             "responseMimeType": "application/json",
                             "thinkingConfig": {"thinkingBudget": 0}}}
    url = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent?key=%s" % (_GMODEL, _GKEY)
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    jd = json.load(urllib.request.urlopen(req, timeout=45))
    cands = jd.get("candidates") or []
    if not cands:
        return None
    parts = (cands[0].get("content") or {}).get("parts") or []
    text = "".join(p.get("text", "") for p in parts).strip()
    return json.loads(text) if text else None


@cctv_tfl.route("/api/cctv/analyse", methods=["POST"])
def cctv_analyse():
    """Location-aware CCTV/traffic analysis. Standalone — does not touch video-agent."""
    data = request.get_json(silent=True) or {}
    frame = data.get("frame", "")
    loc = data.get("location", "unknown location")
    mode = data.get("mode", "security")
    if not frame:
        return jsonify({"success": False, "error": "no frame"}), 400
    if not _GKEY:
        return jsonify({"success": False, "error": "GEMINI_API_KEY not configured"}), 500
    b64 = frame.split(",", 1)[1] if "," in frame else frame
    if mode == "traffic":
        prompt = ("You are a traffic and street-monitoring AI watching a live road camera at location: '" + loc +
                  "'. Describe in detail what is happening on the street RIGHT NOW: vehicle types and counts "
                  "(buses, cars, vans, lorries, motorbikes, cyclists), pedestrians, road works, weather/road "
                  "conditions, and anything notable. Always name the location in happening_now. "
                  "Return ONLY JSON: {\"happening_now\":\"two detailed sentences naming the location and describing the scene\","
                  "\"congestion\":\"FREE_FLOW|MODERATE|HEAVY|JAM\",\"vehicles_estimate\":number,"
                  "\"events\":[\"3 to 5 concrete observations e.g. 'red double-decker heading north', 'pedestrians crossing at lights', 'white van waiting'\"],"
                  "\"alerts\":[\"incident or hazard\"] or [],\"confidence\":0.0}")
    else:
        prompt = ("You are a security CCTV AI monitoring location: '" + loc +
                  "'. Describe what is happening now. Always name this location in happening_now. "
                  "Return ONLY JSON: {\"happening_now\":\"one sentence naming the location\","
                  "\"people_visible\":[\"desc\"],\"objects\":[\"notable object\"],"
                  "\"events\":[\"event\"],\"alerts\":[\"concern\"] or [],\"confidence\":0.0}")
    rules = data.get("rules") or []
    if rules:
        prompt += (" Also evaluate these operator watch-rules against the current image and report any that are currently TRUE: "
                   + json.dumps(rules) + ". Add a field \"rule_alerts\":[{\"rule\":\"the rule text\","
                   "\"detail\":\"what you see that triggers it\"}] containing ONLY rules currently met (empty array if none).")
    try:
        analysis = _gemini_json(prompt, b64)
        if analysis is None:
            return jsonify({"success": False, "error": "empty model response"}), 502
        return jsonify({"success": True, "analysis": analysis})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 502


@cctv_tfl.route("/api/cctv/evidence", methods=["POST"])
def cctv_evidence():
    """Persist a SIGNED evidence record (keyframe + AI assessment). No continuous footage stored."""
    data = request.get_json(silent=True) or {}
    frame = data.get("frame", "")
    rec = {
        "type": "TBN-CCTV-EVIDENCE",
        "evidence_id": "tbn_ev_" + uuid.uuid4().hex[:16],
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "camera_id": data.get("camId"),
        "location": data.get("location"),
        "severity": data.get("severity", "info"),
        "assessment": data.get("assessment"),
        "source": data.get("source", "cctv"),
        "witness": "TBN Sentinel AI",
    }
    try:
        os.makedirs(_EV_DIR, exist_ok=True)
    except Exception:
        pass
    if frame:
        b64 = frame.split(",", 1)[1] if "," in frame else frame
        try:
            img = base64.b64decode(b64)
            rec["frame_sha256"] = hashlib.sha256(img).hexdigest()
            with open(os.path.join(_EV_DIR, rec["evidence_id"] + ".jpg"), "wb") as f:
                f.write(img)
            rec["frame_file"] = rec["evidence_id"] + ".jpg"
        except Exception:
            pass
    if sign_response:
        try:
            rec["signature"] = sign_response(rec)
            rec["signature_alg"] = "RSA-PSS-SHA256"
        except Exception as e:
            rec["signature_error"] = str(e)
    try:
        with open(os.path.join(_EV_DIR, rec["evidence_id"] + ".json"), "w") as f:
            json.dump(rec, f, indent=2)
    except Exception:
        pass
    wh = data.get("webhook")
    if wh and wh.startswith("http"):
        try:
            body = json.dumps({k: v for k, v in rec.items() if k != "frame"}).encode()
            urllib.request.urlopen(urllib.request.Request(
                wh, data=body, headers={"Content-Type": "application/json"}, method="POST"), timeout=8)
            rec["webhook_sent"] = True
        except Exception:
            rec["webhook_sent"] = False
    return jsonify({"success": True, "evidence_id": rec["evidence_id"],
                    "signature": rec.get("signature"), "timestamp": rec["timestamp"],
                    "verify_url": "/api/cctv/evidence/" + rec["evidence_id"]})


@cctv_tfl.route("/api/cctv/evidence/<eid>")
def cctv_evidence_get(eid):
    import re
    if not re.match(r"^tbn_ev_[a-f0-9]+$", eid):
        return ("bad id", 400)
    p = os.path.join(_EV_DIR, eid + ".json")
    if not os.path.exists(p):
        return ("not found", 404)
    with open(p) as f:
        return Response(f.read(), content_type="application/json")
