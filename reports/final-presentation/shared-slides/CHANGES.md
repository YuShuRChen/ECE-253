# 共用頁更新（2026-12-06）

`update_shared_slides.py` 直接改 `../ece253-project-final-present.pptx`，文字沿用每個文字框原本的格式。
組員的結果頁（7、8、10）沒有動；第 9 頁只改了頁碼。重跑結果相同。

| 頁 | 改了什麼 | 根據 |
|---|---|---|
| 1 | 「Project update」→「Final presentation」，並加寬文字框避免換行；日期「November 18, 2026」→「December 6, 2026」。 | 檔名就是期末報告；日期由 Chi-Han 指定 |
| 2–6 | 講稿：原本五頁貼的是同一段舊講稿（講左中右三張圖），改成每頁各自的講稿。講者仍是 to be assigned。 | 各頁內容 |
| 6 | 資料圖換成含 eleven-v1 的新版（`dataset.png`）；「100 AI-assisted ball annotations…」→「291 AI-drafted ball labels, each reviewed by one of us」。Planned Data Collection 四點都還沒做到，沒改。 | `data/manifests/eleven-v1-review1.json`、`seven100-v1-review1.json`、`eleven-v1-release.json`、`configs/storage.json` |
| 9 | 頁碼「11 / 11」→「9 / 10」。第 10 頁是隱藏頁，可見頁共 10 頁。 | 簡報本身 |
| 11 | 三個 What we learned、三個 Next steps、底部結論和講稿：加入 contrast 在訓練集勝過原圖、deblurring v3、YOLO fine-tune 結果、eleven-v1。 | 下列來源 |
| 11（同日稍晚） | 配合新的第 8 頁：第一格標題加「on training」，內文、底部結論和講稿加上 deblurring 的線索（32 張新驗證圖上，原圖 + RL ★ 偵測合併找到 14 顆，原圖 11 顆，未確認）。只改這一頁，沒有重跑整支腳本。 | `train-sweep-v3/validation-results-by-subset-posthoc.csv` |
| 11（12/6 討論版） | 改成 Discussion：頁首「COMPARISON AND DISCUSSION」、標題「Discussion and Limitations」。右欄的三個 Next steps 換成「Discussion by artifact」三格，照簡報順序：Glare and low light / Motion blur / Look-alike background。已寫 Motion blur（還原後的球肉眼上較清楚；固定 kernel 和預訓練 YOLO 的限制）和 Look-alike background（增益來自 b* 色彩通道而非亮度；一般 decorrelation 壓低亮度對比；fine-tune 後的 YOLO 沒有確認增益）。Glare 那格、底部結論和講稿裡對應的部分仍是「[TBD]」。不再列 next steps。左欄沒改。腳本改用頁首（`COMPARISON AND…`）找這一頁，因為標題換了。只改這一頁。 | `train-results-by-source.csv`、`deblurring-v3/discussion-facts.txt` |

第 11 頁的數字來源：

- **contrast：**
  - S 0.133 vs 0.122，CI [+0.0038, +0.0196]，來自 `workspaces/contrast/experiments/contrast-combo-v1/README.md`。
  - fine-tune 驗證 S 0.14 → 0.35，三組 CI 都含 0，來自 `workspaces/contrast/experiments/finetune-a-v1/README.md`。
- **illumination：** MSR best S 0.099，Uformer 進行中，來自第 7 頁。
- **deblurring：** ΔS −0.010 / −0.008、32 張新驗證圖，來自 `workspaces/deblurring/experiments/train-sweep-v3`（第 8 頁）。
- **Motion blur 討論（右欄中間格、底部結論、講稿）：**
  - 邊緣梯度倍數 1.6–2.5×（Wiener 2.2–2.5×、RL 1.6–1.9×，每顆訓練球都 > 1）、講稿的「縮到 YOLO 輸入後 4K 清晰度提升少很多」（Wiener 2.2× → 1.4×）、拖影長度（4K 約 10 px、1080p 約 5 px，標註框長邊減短邊的中位數）、近圓球找到 24/71：`reports/final-presentation/deblurring-v3/discussion_facts.py` → `discussion-facts.txt`。清晰度用兩種量法（Sobel 平均梯度、Laplacian 變異數），方向一致。
  - 講稿的「1080p 上 YOLO 幾乎沒有框」（保留框 203 → 3）：`train-sweep-v3/train-results-by-source.csv`。
  - kernel 7 或 11 px、18 組中 17 組 0°：`train-sweep-v3/README.md` 的 Limits。
  - 「kernel 在 1080p 可能太長、還原圖有 ringing」是推論：v2 README 看到 1080p ringing 較強，但解析度和拍攝場次、HLG 轉換一起變，不能只歸因於解析度。
  - fine-tune 驗證 S 0.14 → 0.35：同上面 contrast 的來源。
- **Look-alike background 討論（右欄下格、底部結論、講稿）：** 全部來自 `workspaces/contrast/experiments/` 的 README，沒有重跑。
  - 增益主要來自 b*：`contrast-combo-v1/README.md`（「the gain over the original comes mainly from CLAHE on b*」）；`contrast-adapt-v1/README.md` 中只做亮度的 CLAHE 兩組 CI 都含 0（+0.0034、+0.0028），只做 b* 的 CLAHE CI 在 0 以上（+0.0086）。
  - 一般 decorrelation 讓亮度對比少約 40 %、掉了信心分數剛過門檻的球：`contrast-robust-v6/README.md` 的 Diagnosis（主軸 gain ≈ 0.57）。
  - fine-tune 後所有設定的 CI 都含 0，含 decorrelation 的兩組保留框 16、18 個，原圖 11 個：`finetune-a-v1/README.md`。
  - 「b* 把黃綠色的球和相近顏色分開」這個機制沒有寫上投影片：README 只量了分數，沒有量機制。

## 重建

```bash
uv run --frozen python reports/final-presentation/shared-slides/make_dataset_figure.py
```
```bash
uv run --frozen --with python-pptx python reports/final-presentation/shared-slides/update_shared_slides.py --date "December 6, 2026"
```

不加 `--date` 時，封面日期維持原樣。重跑時第 6 頁的圖會重新放一次，只有內部的形狀編號會變。

## 注意到但沒改（不在共用頁）

- **第 9 頁：** 圖片裡的小字「same frame and crop as slide 9」指的是現在隱藏的第 10 頁。這行字在 Yuan Lin 的圖裡。
- **第 10 頁（隱藏）：** 仍寫「Decorrelation is in progress」。
- **第 7 頁：** 仍寫「Uformer is in progress」。repo 裡沒有更新的 illumination 結果，所以這可能仍然正確。
