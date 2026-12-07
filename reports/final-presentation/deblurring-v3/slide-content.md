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
| `deblurring-v3-examples.png` | 左：兩張去模糊有幫助的訓練圖（沒抓到 → 抓到；信心分數提高），原圖 / v1 全強度 / ★；欄標題下是全部 246 張多抓到 / 漏掉的顆數 | `make_examples.py` |
| `example-crops/` | 上圖的 10 張裁切圖和畫在上面的框、狀態文字（含 SHA-256），沒有 runs 也能重畫 | `make_examples.py` |
| `deblurring-v3-validation.png` | 右上：32 張新驗證圖上，表格四個設定的 ΔS（95 % CI）和找到的球數 | `make_chart.py` |
| `deblurring-v3-tuning.png` | 每個設定的訓練 ΔS，標出 v1 → 混合 → ★（2026-12-06 起不在投影片上，留作備用） | `make_chart.py` |
| `slide-table.json`、`slide-table.md` | 右下表格：S、recall、precision、AP50（訓練 / 新驗證），只標 ▲ | `make_chart.py` |
| `deblurring-v3-slide.pptx` | 組好的單頁；頁面文字與講稿在 `make_slide.py` 的 `TEXT` | `make_slide.py` |
| 簡報第 8 頁 | 同一頁，直接寫進簡報 | `make_slide.py --into-deck` |
| `discussion-facts.txt` | 簡報第 10/10 頁（Discussion）右欄的數字：還原前後球的清晰度（Sobel 平均梯度、Laplacian 變異數；原解析度和 YOLO 輸入）、球和拖影在 YOLO 輸入的大小、依長寬比的原圖找到率。只用來描述，不用來選設定；需要 v3 runs | `discussion_facts.py` |

依序執行（數字全部讀自 `member/chi-han-deblurring` 上的 v3 結果 CSV，圖片和偵測框讀自存好的 v3 runs）。
v3 runs 只在本機（不在 Git 也不在 HF）；沒有 runs 時，範例圖改用 `--from-crops`，從 `example-crops/` 重畫，
結果和從 runs 畫的逐像素相同（2026-12-06 驗證過）：

```bash
uv run --frozen python reports/final-presentation/deblurring-v3/make_examples.py
```
```bash
uv run --frozen python reports/final-presentation/deblurring-v3/make_examples.py --from-crops
```
```bash
uv run --frozen python reports/final-presentation/deblurring-v3/make_chart.py
```
```bash
uv run --frozen python reports/final-presentation/deblurring-v3/discussion_facts.py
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
投影片上比原圖高的數字都是綠色，其中顯著的（▲）再加粗；▼ 不標，註腳寫明「declines are not marked」。
下表保留完整的 ▲▼，被問到時用。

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

## 講稿（約 130 字，45 秒；已放進投影片備忘稿）

For motion blur, we tuned Wiener and Richardson–Lucy deconvolution on 246 training frames. Full-strength
Wiener adds visible stripes. Blending with the original and restoring only around YOLO's candidate boxes
moved the score close to the original frame, but none of the 18 settings beat it on training. The chart
shows the 32 new validation frames: Wiener is worse and RL shows no clear difference. Merging the
original and RL star detections finds 14 balls instead of 11, the only significant gain, but merging
only adds boxes, and it lowers precision on training. The examples show where it helped: full-strength
Wiener finds a ball the original misses, but across all training frames it finds 7 new balls and loses
40. So for deblurring, we keep the original frame.

## 被問到時

- **S 不是標準指標嗎？** 對，S 不懲罰多餘的框，所以表格另外列了 recall、precision、AP50，結論一樣。
  事後也試過改用 AP50 來選設定：選出的兩個設定在新驗證集上 AP50 反而顯著較差（−0.033 與 −0.040）。
- **fusion 的 S 不是比較高嗎？** 訓練集上 original + Wiener ★ 的 S 顯著較高，但 precision 和 AP50 顯著較低；
  多出來的是框，不是多找到的球（訓練集同樣是 76 顆）。新驗證集上換成 original + RL ★ 顯著較高（ΔS +0.010，
  找到 14 顆，原圖 11 顆），但 fusion 只會加框、S 不算多出來的框，所以 ΔS 幾乎不會是負的；這個增益來自 5 張圖，
  而且訓練集偏好的是 Wiener fusion、驗證集偏好 RL fusion。所以只當線索，不算確認的增益。
- **為什麼表格只標 ▲？** 綠色是比原圖高、▲ 是顯著變高；沒有 ▲ 的綠色格子差異不顯著。註腳有寫變差的不標。顯著變差的有：Wiener ★ 的 S（訓練、
  驗證）和訓練 recall；RL ★ 的訓練 S 和訓練 recall；original + Wiener ★ 的 precision（訓練、驗證）和訓練 AP50；
  original + RL ★ 的訓練 precision。完整標記在上面的表格。
- **範例怎麼挑的？** 看完結果之後才挑的，目的是讓人看得出去模糊有幫助的情況（2026-12-06 改）。
  第一列：原圖沒抓到、被最多設定抓到的那張（IMG_0417_f000024，4K）。第二列：另一個來源（1080p）上，
  ★ 讓信心分數提高最多的那張（IMG_7809_f000006，0.46 → 0.54）。原本的規則是各來源挑球框最長的那張，
  挑到的兩顆所有設定都沒抓到，看不出差別，所以換掉。因為是挑有幫助的例子，欄標題下附上全部 246 張的統計：
  全強度 Wiener 多抓到 7 顆、漏掉 40 顆；全強度 RL 多抓到 4 顆、漏掉 27 顆；兩個 ★ 各漏掉 13 顆，
  只有 Wiener ★ 多抓到 1 顆。
- **第一列的 ★ 為什麼沒抓到？** ★ 只混入一半（Wiener）或四分之一（RL）的還原結果，改動比全強度小：
  這個裁切範圍內，Wiener ★ 的平均像素變化是 2.7，全強度是 5.3。全強度在這張抓到了，但在全部訓練圖上
  漏掉的比多抓到的多，所以依 S 選出來的是改動較小的 ★。
- **為什麼少了 3 張？** 這 3 張的球在地上滾，框只有 8×7 px。是看完驗證結果才決定拿掉的，屬於事後決定；
  用全部 35 張時，ΔS 沒有任何正負號改變（AP50 只在 32 張上算過）。
- **驗證集獨立嗎？** 不完全。新驗證片段和新訓練片段來自同一次錄影，所以信賴區間偏窄，而且目前沒有獨立的
  測試集。
- **這樣能說去模糊沒用嗎？** 只能說「固定的線性 PSF」沒用。每個設定對所有畫面用同一個 kernel（7 或 11 px，
  18 個裡 17 個是水平方向），4K 和 1080p 共用；沒有試過逐顆球估計 PSF 或盲去模糊。
  分來源看：全強度 Wiener 在 4K 圖上沒有顯著差異（ΔS +0.008），在 1080p 圖上大幅變差（−0.045，33 顆只剩
  3 顆）。這和 v2 觀察到的「1080p 上振鈴較明顯」一致，但解析度和錄影場次、HLG 轉換、畫面內容綁在一起，
  不能只歸因於解析度。
