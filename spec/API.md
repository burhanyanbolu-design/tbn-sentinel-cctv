# TBN Sentinel CCTV — API Reference

Base URL: `https://certify.hardinai.co.uk` (authenticated)

---

## POST /api/cctv/analyse

Analyse a single frame from any camera. Location-aware (traffic / security mode).

**Request:**
```json
{
  "frame": "data:image/jpeg;base64,...",
  "location": "PICCADILLY CIRCUS",
  "mode": "traffic | security",
  "rules": ["alert if a person climbs the fence", "alert if a bag is left unattended"]
}
```

**Response:**
```json
{
  "success": true,
  "analysis": {
    "happening_now": "Traffic at Piccadilly Circus is moderate with buses and pedestrians.",
    "congestion": "MODERATE",
    "vehicles_estimate": 15,
    "events": ["red double-decker heading north", "pedestrians crossing at lights"],
    "alerts": [],
    "rule_alerts": [],
    "confidence": 0.9
  }
}
```

---

## POST /api/cctv/evidence

Persist a signed evidence record (keyframe + AI assessment).

**Request:**
```json
{
  "frame": "data:image/jpeg;base64,...",
  "camId": "01",
  "location": "LOADING BAY",
  "severity": "critical",
  "assessment": "Person climbed perimeter fence",
  "source": "cctv",
  "webhook": "https://your-system.com/alerts"
}
```

**Response:**
```json
{
  "success": true,
  "evidence_id": "tbn_ev_a1b2c3d4e5f67890",
  "signature": "<RSA-PSS-SHA256 base64>",
  "timestamp": "2026-06-16T15:10:00+00:00",
  "verify_url": "/api/cctv/evidence/tbn_ev_a1b2c3d4e5f67890"
}
```

---

## GET /api/cctv/evidence/{evidence_id}

Retrieve a stored evidence receipt for independent verification.

---

## GET /api/cctv/tfl-list?q={search}

List available TfL London traffic cameras (882 total). Optional `q` parameter filters by location name.

---

## GET /api/cctv/tfl-proxy?u={url}

Same-origin proxy for TfL JamCam video/image URLs. Supports HTTP Range requests. Locked to `jamcams.tfl.gov.uk` only (not an open proxy).

---

## Authentication

All `/api/cctv/*` and `/cctv` endpoints require HTTP Basic Auth. Password is configured server-side.

---

## Webhook Payload (outbound on alert)

When a webhook URL is configured, TBN posts a signed JSON payload on every alert:

```json
{
  "type": "TBN-CCTV-EVIDENCE",
  "evidence_id": "tbn_ev_...",
  "timestamp": "2026-06-16T15:10:00+00:00",
  "camera_id": "01",
  "location": "LOADING BAY",
  "severity": "critical",
  "assessment": "Person climbed perimeter fence",
  "witness": "TBN Sentinel AI",
  "frame_sha256": "abcdef...",
  "signature": "<RSA-PSS-SHA256>",
  "signature_alg": "RSA-PSS-SHA256"
}
```

The receiving system can verify the signature using the TBN public key.
