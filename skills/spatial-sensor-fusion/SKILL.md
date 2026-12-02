---
name: spatial-sensor-fusion
description: >-
  Edge computer vision (YOLO) and multi-sensor physical fusion (RF, acoustic,
  radar, EO/IR) for real-time threat awareness via AI Middleware.
---

# Spatial Vision & Physical Sensor Fusion

Use this skill for multi-modal sensor fusion pipelines combining edge object detection, acoustic/RF bearings, and Kalman/IMM track association.

## AI Middleware Integration

```bash
aimiddleware chat --skill spatial-sensor-fusion --prompt "Correlate EO/IR bounding boxes with RF bearing tracks"
```

## Capabilities
- Real-time edge detection (`obj_det`) and bounding-box normalization
- Multi-sensor track association and confidence weighting
- SAPIENT-compatible detection and track event schemas
