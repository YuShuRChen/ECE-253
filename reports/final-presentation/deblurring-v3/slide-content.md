# Deblurring 投影片（train-sweep-v3，單頁）

這頁已經換進 `../ece253-project-final-present.pptx` 的第 8 頁，取代 v1 結果。
頁首、標題、底部色條和表格樣式都沿用原簡報；其他 10 頁沒有改動。
`deblurring-v3-slide.pptx` 是同一頁的單頁版（內容與簡報第 8 頁相同），方便單獨檢視或匯入別的簡報。
預覽：`deblurring-v3-slide-preview.png`（LibreOffice 轉出，字型可能和 PowerPoint 略有不同）。
頁碼文字框沿用舊第 8 頁的「8 / 10」，沒有改。

## 怎麼換進簡報（已做過）

`make_slide.py --into-deck` 直接改簡報檔：找到舊的 v1 去模糊頁、換掉內容、存回原檔。
換過一次之後，它找不到 v1 頁就會停下，不會重複寫入。

之後如果要改這頁的文字或數字：

- **簡報在換頁後沒有其他改動**：先還原簡報，再重跑 `--into-deck`：
  `git checkout -- reports/final-presentation/ece253-project-final-present.pptx`。
- **簡報已經有其他改動**：用預設模式重做單頁版，再在 PowerPoint 裡手動換掉第 8 頁。
  做法：打開 `deblurring-v3-slide.pptx`，在左側縮圖複製這頁，貼到第 7 頁後面，再刪掉舊的第 8 頁。

## 檔案與重建

| 檔案 | 內容 | 產生方式 |
|---|---|---|
| `deblurring-v3-examples.png` | 左：兩張依規則挑出的訓練圖，原圖 / v1 全強度 / ★ | `make_examples.py` |
| `deblurring-v3-tuning.png` | 右上：每個設定的訓練 ΔS，標出 v1 → 混合 → ★ | `make_chart.py` |
| `slide-table.json`、`slide-table.md` | 右下表格：S、recall、precision、AP50（訓練 / 新驗證） | `make_chart.py` |
| `deblurring-v3-slide.pptx` | 組好的單頁；頁面文字與講稿在 `make_slide.py` 的 `TEXT` | `make_slide.py` |
| 簡報第 8 頁 | 同一頁，直接寫進簡報 | `make_slide.py --into-deck` |

依序執行（數字全部讀自 `member/chi-han-deblurring` 上的 v3 結果 CSV，圖片和偵測框讀自存好的 v3 runs）：

```bash
uv run --frozen python reports/final-presentation/deblurring-v3/make_examples.py
```
```bash
uv run --frozen python reports/final-presentation/deblurring-v3/make_chart.py
```
```bash
uv run --frozen --with python-pptx python reports/final-presentation/deblurring-v3/make_slide.py
```
```bash
uv run --frozen --with python-pptx python reports/final-presentation/deblurring-v3/make_slide.py --into-deck
```

單頁版一律從 commit `543dec1`（加入簡報的那次）的簡報建出，所以換頁之後重跑也會得到同樣的結果。

## 表格

▲▼ = 和原始畫面的差異，其 95 % paired bootstrap CI 不含 0。為了放得下，F1 沒有放進表格。

| config | S train | S val | recall train | recall val | precision train | precision val | AP50 train | AP50 val |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **original frame (kept)** | **0.075** | **0.076** | **0.309** | **0.344** | **0.305** | **0.084** | **0.189** | **0.057** |
| Wiener ★ | 0.066▼ | 0.049▼ | 0.260▼ | 0.313 | 0.350▲ | 0.086 | 0.193 | 0.040 |
| RL ★ | 0.067▼ | 0.070 | 0.256▼ | 0.406 | 0.303 | 0.107 | 0.175 | 0.073 |
| orig. + Wiener ★ | 0.077▲ | 0.080 | 0.309 | 0.375 | 0.244▼ | 0.064▼ | 0.182▼ | 0.043 |
| orig. + RL ★ | 0.074 | 0.086▲ | 0.301 | 0.438 | 0.293▼ | 0.095 | 0.179 | 0.070 |

## 底部結論（已放在投影片上）

Blending + ROI brings both methods close to the original frame, but none beats it (training ΔS −0.010 /
−0.008, CIs below 0). On 32 new validation frames Wiener is worse, RL's CI includes 0, and no AP50 gain
is significant → keep the original frame.

## 講稿（約 110 字，45 秒；已放進投影片備忘稿）

For motion blur, we tuned Wiener and Richardson–Lucy deconvolution on 246 training frames, 2.7 times
more than before. At full strength, deconvolution changes the whole image: full-strength Wiener adds
visible stripes. Blending with the original and restoring only around YOLO's candidate boxes moved the
score close to the original frame, but none of the 18 settings beat it. On the 32 new validation
frames, Wiener is worse and RL shows no clear difference, and the standard metrics agree: no
significant gain in AP50. Even the two most elongated balls, chosen by a fixed rule, are missed by
every setting. So for deblurring, we keep the original frame.

## 被問到時

- **S 不是標準指標嗎？** 對，S 不懲罰多餘的框，所以表格另外列了 recall、precision、AP50，結論一樣。
  事後也試過改用 AP50 來選設定：選出的兩個設定在新驗證集上 AP50 反而顯著較差（−0.033 與 −0.040）。
- **fusion 的 S 不是比較高嗎？** 訓練集上 original + Wiener ★ 的 S 顯著較高，但 precision 和 AP50 顯著較低；
  多出來的是框，不是多找到的球（訓練集同樣是 76 顆）。
- **為什麼 IMG_0420 的 ★ 和原圖一樣？** ROI 只處理 YOLO 候選框附近。那顆球附近沒有候選框，所以 ★ 在這個
  裁切範圍內一個像素都沒改。★ 比較接近原始畫面，部分原因就是它改得比較少。
- **範例怎麼挑的？** 規則是先定好才看圖的：兩個來源的訓練集各挑審核後球框最長的那張。挑到的剛好是所有
  設定都沒抓到的球，我們沒有另外換圖。
- **為什麼少了 3 張？** 這 3 張的球在地上滾，框只有 8×7 px。是看完驗證結果才決定拿掉的，屬於事後決定；
  用全部 35 張時，ΔS 沒有任何正負號改變（AP50 只在 32 張上算過）。
- **驗證集獨立嗎？** 不完全。新驗證片段和新訓練片段來自同一次錄影，所以信賴區間偏窄，而且目前沒有獨立的
  測試集。
