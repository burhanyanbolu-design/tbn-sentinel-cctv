# TBN Sentinel CCTV — AI Witness Layer for Video Surveillance

> Real-time AI monitoring · Configurable watch rules · Cryptographically signed evidence  
> **The AI watches. The evidence is provable. No footage stored.**

[![Demo](https://img.shields.io/badge/Watch_Demo-YouTube-red)](https://youtu.be/3nMDXO6CV6c)
[![License](https://img.shields.io/badge/License-AGPL_3.0-blue)](LICENSE)
[![Verifier License](https://img.shields.io/badge/Verifier-Apache_2.0-green)](verifier/LICENSE)

---

## What it is

TBN Sentinel CCTV is an AI "witness" that plugs into any camera feed and provides:

- **Real-time scene analysis** — describes what's happening, detects people, objects, events
- **Configurable watch rules** — operators define alerts in plain English per camera
- **Instant alerting** — on-screen alarm, webhook push, the moment something happens
- **Signed evidence** — every alert produces an RSA-PSS-SHA256 signed receipt (keyframe + AI assessment + timestamp + location), independently verifiable by anyone
- **No bulk footage stored** — evidence of the moments that matter, not the tape

The system is an independent witness: companies keep their own cameras and recordings, TBN adds the trust/evidence layer on top.

## Architecture

```
┌──────────────────────────────────────────────────────────┐
│  CAMERA SOURCES                                           │
│  • USB / webcam / phone (via browser getUserMedia)        │
│  • IP stream (MJPEG / HLS / MP4)                         │
│  • TfL London traffic cameras (882 public, via proxy)    │
│  • Vehicle dashcams                                       │
└────────────────────────┬─────────────────────────────────┘
                         │ frames (base64 JPEG)
                         ▼
┌──────────────────────────────────────────────────────────┐
│  AI ANALYSIS ENGINE (Gemini 2.5 Flash)                    │
│  • Location-aware prompts (traffic / security mode)      │
│  • Operator watch-rules evaluated each cycle             │
│  • Returns structured JSON (scene, events, alerts)       │
└────────────────────────┬─────────────────────────────────┘
                         │ on alert
                         ▼
┌──────────────────────────────────────────────────────────┐
│  EVIDENCE LAYER                                           │
│  • Keyframe + AI assessment signed (RSA-PSS-SHA256)      │
│  • Evidence receipt persisted (JSON + image)             │
│  • Webhook push to external systems                      │
│  • Independently verifiable (see /verifier)              │
└──────────────────────────────────────────────────────────┘
```

## Watch Rule Presets

Operators write rules in plain English. Preset packs available:

| Pack | Example rules |
|------|--------------|
| Casino / Gaming | "alert if a hand reaches toward another player's chips" |
| Retail / Loss Prevention | "alert if a person conceals an item" |
| Perimeter / Intrusion | "alert if a person climbs the fence" |
| Traffic / Road | "alert if a vehicle has stopped in a live lane" |

## Evidence Receipt Format

Every alert produces a signed receipt:

```json
{
  "type": "TBN-CCTV-EVIDENCE",
  "evidence_id": "tbn_ev_a1b2c3d4e5f67890",
  "timestamp": "2026-06-16T15:10:00+00:00",
  "camera_id": "01",
  "location": "PICCADILLY CIRCUS",
  "severity": "critical",
  "assessment": "Person climbed perimeter fence at loading bay",
  "witness": "TBN Sentinel AI",
  "frame_sha256": "abcdef1234...",
  "signature": "<RSA-PSS-SHA256 base64>",
  "signature_alg": "RSA-PSS-SHA256"
}
```

Anyone with the public key can verify the receipt independently. See [`/verifier`](verifier/).

## Demo

- **YouTube:** https://youtu.be/3nMDXO6CV6c
- **Live system:** https://certify.hardinai.co.uk/cctv (requires authentication)

## Repository Structure

```
/spec           Evidence receipt JSON schema + API spec
/verifier       Standalone signature verifier (Apache-2.0)
/dashboard      CCTV console source (AGPL-3.0)
/examples       Sample evidence bundles + webhook payloads
```

## Licence

- **Verifier + spec:** Apache-2.0 (use freely, integrate anywhere)
- **Dashboard + application code:** AGPL-3.0 (copyleft — modifications to the running service must be shared)

## Attribution

Traffic camera feeds use TfL Open Data.  
Contains OS data © Crown copyright and database rights 2016.

## Built by

[Hardin Enterprises Ltd](https://hardinai.co.uk) · London, UK  
Part of the [TBN Protocol](https://tbn.hardinai.co.uk) governance infrastructure.
