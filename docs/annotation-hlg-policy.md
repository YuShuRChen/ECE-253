# Fixed HLG annotation view: hlg1000-reinhard100-srgb-v1

This is a reproducible annotation-input conversion, not an experimental restoration
method or a claim of a standards-compliant HDR-to-SDR rendering pipeline. Apply it
identically to every selected frame of IMG_2041, IMG_2044 and IMG_2045. Do not tune it
using labels or detector outputs. Preserve raw MOV files and native 1920×1080 stored
coordinates; no resizing, rotation, geometric correction or local enhancement.

Canonical implementation: `src/ece253/color.py`, shared by
`scripts/prepare_annotation_seven.py` and the explicit all-frame archive command.
The conversion was moved without changing its numeric operations. The source metadata report
HLG transfer 18, BT.2020 primaries/matrix 9 and limited-range yuv420p10le. Reject
unsupported decoded pixel format/range/matrix rather than silently changing recipe.

1. Normalize 10-bit limited-range Y (64–940) and centered chroma (512 ±448).
   Bilinearly upsample 4:2:0 chroma to the native raster, then invert BT.2020 NCL
   YCbCr using Kr=0.2627, Kb=0.0593. Clamp encoded RGB to [0,1].
2. Apply inverse HLG OETF and the nominal 1000-nit OOTF with gamma=1.2, black=0,
   as defined in [ITU-R BT.2100-3, Tables 5–6](https://www.itu.int/dms_pubrec/itu-r/rec/bt/R-REC-BT.2100-3-202502-I!!PDF-E.pdf).
3. Convert linear BT.2020 RGB to linear BT.709/sRGB primaries using matrices
   derived from the listed primaries and D65 white point in the script. Divide
   display-linear channels by the fixed 100-nit SDR reference.
4. Let Y be nonnegative BT.709 luminance in those units. Scale every channel by
   `1.1 / (1 + Y)`. This is a chosen global Reinhard luminance compression with
   nominal 1000-nit neutral white normalized to 1; it is not an ITU conversion rule.
5. Explicitly clip output gamut to [0,1], encode with the sRGB transfer function,
   round to RGB uint8. No frame-dependent exposure, denoising or sharpening.

Labels refer to this exact, hashed RGB annotation view. Quantization and gamut
clipping can affect soft ball boundaries; check the unmodified crop during review.
The existing SDR sources keep their original extraction and are a separate input
domain. Any future detector/restoration comparison must use these identical
converted inputs in every paired arm and report results by input domain. The
default SDR extraction guard remains active; this explicit batch recipe does not
silently enable HDR throughout the repository.

## All-frame archive extension

`configs/all-frames-v1.yaml` explicitly applies the same fixed conversion to every
decoded HLG frame in sessions 002 and 004. The owner requested preserving every
frame before selecting any annotation/artifact subsets. Each source is checked
for transfer 18, BT.2020 primaries/matrix 9, limited-range `yuv420p10le`; unsupported
formats are rejected. SDR sessions 001 and 003 retain RGB24 decoding. All output
views retain source dimensions and timestamps. Lossless WebP preserves the RGB
uint8 view exactly; original 10-bit HLG precision remains in the source MOV files.
This extension creates unreviewed inputs and assigns no artifact labels. The
default sampled SDR command continues to reject HDR input.

For the final `seven100-v1` batch, the user confirmed the three new recordings
share one session distinct from the original four. They are grouped as
`new-three-session-01` and reserved for validation (3/3/4 selected frames).
Container creation dates do not establish an exact capture date. Historical
candidate manifests may retain their initial unassigned metadata; the final batch
manifest and current source inventory record the explicit user-confirmed grouping.
