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

第 11 頁的數字來源：

- **contrast：**
  - S 0.133 vs 0.122，CI [+0.0038, +0.0196]，來自 `workspaces/contrast/experiments/contrast-combo-v1/README.md`。
  - fine-tune 驗證 S 0.14 → 0.35，三組 CI 都含 0，來自 `workspaces/contrast/experiments/finetune-a-v1/README.md`。
- **illumination：** MSR best S 0.099，Uformer 進行中，來自第 7 頁。
- **deblurring：** ΔS −0.010 / −0.008、32 張新驗證圖，來自 `workspaces/deblurring/experiments/train-sweep-v3`（第 8 頁）。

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
