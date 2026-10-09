# Overview ​
This page provides a quick map of all task categories and their corresponding tasks. Click any card to open detailed API docs.

## Image generation ​

### Basic text to image
Generate an image from a text prompt with a lightweight request payload.

### Advanced image generation
Generate or edit images with richer controls, model options, and references.

### Multiview image
Generate or edit multi-view image sets for downstream 3D workflows.

## Model generation ​

### Image to model
Convert a single image into a 3D model with optional texture and topology controls.
P1 Optimized low-poly topology and structured mesh output.P1
Optimized low-poly topology and structured mesh output.
H3 High-fidelity generation with full parameter surface.H3
High-fidelity generation with full parameter surface.
H2 Stable 2.x baseline for production (same parameters).H2
Stable 2.x baseline for production (same parameters).

### Text to model
Generate a 3D model directly from a text prompt for rapid concepting.
P1 Best low-poly quality from prompt-only input.P1
Best low-poly quality from prompt-only input.
H3 Latest text-to-3D lines including geometry quality options.H3
Latest text-to-3D lines including geometry quality options.
H2 Compatible 2.x baseline (same parameters).H2
Compatible 2.x baseline (same parameters).

### Multiview to model
Build a model from multiple directional images for stronger geometry consistency.
P1 Refined low-poly mesh from multiview inputs.P1
Refined low-poly mesh from multiview inputs.
H3 Stronger multiview detail and geometry quality options.H3
Stronger multiview detail and geometry quality options.
H2 Stable 2.x multiview workflow (same parameters).H2
Stable 2.x multiview workflow (same parameters).

### Import model
Import existing 3D assets into the pipeline for post-processing and export.
Version-independent import entry.

## Texture ​

### Texture model
Generate or refine texture and PBR outputs for existing 3D models.
v3.0-20250812 Latest texture pipeline and 4K upgrade support.
v2.5-20250123 Stable texture baseline for production.

## Mesh editing ​

### Mesh segmentation
Split a mesh into semantic parts for selective edits and downstream operations.
v1.0-20250506

### Mesh completion
Merge segmented parts back into a unified model after part-level workflows.
P-v2.0-20251225 Latest completion model quality.
v1.0-20250506 Legacy compatible completion flow.

### Smart low poly
Produce lightweight low-poly assets while preserving shape and key features.
P-v2.0-20251225 Current low-poly model with improved quality.
v1.0-20250506 Deprecated legacy low-poly model.

## Animation ​

### Pre rig check
Validate riggability and suggested rig type before running auto-rig.
v2.0-20250506 Newer animation pipeline precheck entry.
v1.0-20240301 Legacy animation pipeline precheck entry.

### Rig
Auto-generate skeletal rigs for supported characters and creatures.
v2.5-20260210 Recommended for current rig workflows.
v1.0-20240301 Legacy rig behavior for compatibility.

### Retarget
Apply preset motion clips to rigged models for animation-ready exports.
Preset motions and optional batching with the animations array.

## Post-processing ​

### Stylization
Apply one of four styles to an existing model: Lego, voxel, Voronoi, or Minecraft.

## Export ​

### Conversion
Export models into downstream formats such as GLTF, USDZ, FBX, OBJ, STL, and 3MF.
