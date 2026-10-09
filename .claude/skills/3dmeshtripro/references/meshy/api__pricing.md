> **Reading as an AI agent?** This is the Markdown version of https://docs.meshy.ai/api/pricing.
>
> - Full docs index: https://docs.meshy.ai/llms.txt
> - Single-fetch full content: https://docs.meshy.ai/llms-full.txt
> - Tool-calling access via MCP server: https://docs.meshy.ai/api/ai

---
# Pricing

Credit-based pricing for the Meshy API.

---

The Meshy API uses a prepaid credit system. Purchase API credits from your [subscription settings](https://www.meshy.ai/settings/subscription) before making API requests. For volume pricing or custom contracts, [contact our sales team](https://www.meshy.ai/contact).

## Credit Calculator
Select an API and configure its options to estimate the credit cost of a single request. The pricing tables below provide the full breakdown.

[Open the interactive credit calculator](/api/pricing#credit-calculator)

## API Pricing
Prices are listed in credits per request unless otherwise noted. A dash (—) indicates that the option is not supported.

### 3D Generation

The prices below include the selected texture option. Add the Ultra geometry surcharge when applicable.

| API | Configuration | `meshy-7.1` (`latest`) | `meshy-6` | `meshy-6-lite` | `meshy-t2` |
| --- | --- | --- | --- | --- | --- |
| [Text to 3D (Preview)](/api/text-to-3d#create-a-text-to-3d-preview-task) | Mesh only | 20 | 20 | 5 | 5 |
| [Image to 3D](/api/image-to-3d) | Mesh only | 20 | 20 | 5 | 5 |
| | Mesh with 2K textures | 30 | 30 | 15 | 15 |
| | Mesh with 4K textures | 30 | 30 | — | 15 |
| | Mesh with 8K textures | 35 | 35 | — | 20 |
| [Multi-Image to 3D](/api/multi-image-to-3d) | Mesh only | 20 | 20 | 5 | — |
| | Mesh with 2K textures | 30 | 30 | 15 | — |
| | Mesh with 4K textures | 30 | 30 | — | — |
| | Mesh with 8K textures | 35 | 35 | — | — |
| Ultra geometry surcharge | `geometry_resolution: "2k"` or `"4k"` | +5 | — | — | — |

*Legacy models: `meshy-7` uses `meshy-7.1` pricing; `model_type: "lowpoly"` uses `meshy-6` pricing until it is retired on October 30, 2026.*

### Texturing

Text to 3D Preview and Refine are separate requests and are billed separately. The Refine prices below cover texture generation only.

| API | Texture resolution | Credits per request |
| --- | --- | --- |
| [Text to 3D (Refine)](/api/text-to-3d#create-a-text-to-3d-refine-task) | 2K / 4K | 10 |
| | 8K | 15 |
| [Retexture](/api/retexture) | 2K / 4K | 10 |
| | 8K | 15 |

### Image Generation

| API | `nano-banana` | `nano-banana-2` | `nano-banana-pro` | GPT Image models |
| --- | --- | --- | --- | --- |
| [Text to Image](/api/text-to-image) | 3 | 6 | 9 | 9 |
| [Image to Image](/api/image-to-image) | 3 | 6 | 9 | 12 |

### Rigging and Animation

| API | Configuration | Credits |
| --- | --- | --- |
| [Auto-Rigging](/api/rigging) | Automatic rigging | 5 per request |
| [Animation](/api/animation) | Up to 10 actions per request | 3 per action |
| [Text to Motion](/api/text-to-motion) | `prime` mode | 10 per request |
| | `swift` mode | 3 per request |

### Post-processing

| API | Credits per request |
| --- | --- |
| [Remesh](/api/remesh) | 5 |
| [UV Unwrap](/api/uv-unwrap) | 5 |
| [Convert](/api/convert) | 1 |
| [Resize](/api/resize) | 1 |

### 3D Printing

| API | Credits per request |
| --- | --- |
| [Analyze Printability](/api/analyze-printability) | Free |
| [Multi-Color](/api/multi-color-print) | 10 |
| [Repair Printability](/api/repair-printability) | 10 |
| [Auto Split](/api/auto-split) | 10 |

## Creative Lab
For APIs with separate Prototype and Build stages, each stage is billed separately. Prices are listed in credits per request.

| API | Prototype | Build |
| --- | --- | --- |
| [Keychain](/api/creative-lab-keychain) | 6 | 30 |
| [Fridge Magnet](/api/creative-lab-fridge-magnet) | 6 | 30 |
| [Figure](/api/creative-lab-figure) | 6 | 30 |
| [Vinyl Figure](/api/creative-lab-vinyl-figure) | 6 | 30 |
| [Brick Figure](/api/creative-lab-brick-figure) | 6 | 30 |
| [Fidget Pixel](/api/creative-lab-fidget-pixel) | 6 | 30 |
| [Keycap](/api/creative-lab-keycap) | 12 | 50 |
| [Lamp](/api/creative-lab-lamp) | 30 | 6 |
| [Collapsible Fidget](/api/creative-lab-fidget-collapsible) | — | 6 (single-stage generation) |
