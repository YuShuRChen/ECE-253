# Diagnose low external recall

December 11, 2026. This is a post-hoc diagnostic after seeing the frozen external
comparison (15/83 original fine-tuned matches). It does not replace that result.

1. Reuse the saved fine-tuned original predictions. Decompose misses at the
   frozen confidence 0.25 / IoU 0.5 into low-confidence overlaps, poor box
   overlap, and no nearby saved ball prediction. Also show fixed threshold/IoU
   sensitivity as diagnostics, without selecting a replacement operating point.
2. Run the existing COCO-pretrained YOLO11n sports-ball class on exactly the
   same 83 unchanged inputs, size 1280, save floor 0.05, NMS 0.7, max_det 100,
   CPU. Compare both models at common confidence 0.25 and at the pretrained
   detector's previously fixed 0.0582 threshold. No fitting or tuning.
3. Check original decoded pixels and native coordinates, and inspect examples
   with ground truth, fine-tuned and pretrained boxes. Keep the external test
   set unchanged. Do not change report claims or preprocessing parameters on
   the basis of a post-hoc diagnostic without labeling that change.
