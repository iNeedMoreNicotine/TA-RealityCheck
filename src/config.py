from pathlib import Path


# 專案的路徑設定檔，方便跨平台、跨電腦使用
# -----------------------------
# 專案根目錄
# -----------------------------
# __file__ = 當前這個檔案 (config.py) 的路徑
# .resolve() = 把相對路徑轉成絕對路徑
# .parents[1] = 回到專案根目錄 (TA-RealityCheck)
ROOT = Path(__file__).resolve().parents[1]

# -----------------------------
# 常用資料夾路徑
# -----------------------------
'''
Processed --------> RawSimResults --------> ForMending --------> Results
          |                       |                    |
          Apply WRC               |                    |
                                  Concat & Find Sigs   |
                                                       Rearrange, Calculate Strategy / B&H Return
'''
DATA = ROOT / "data"
DATA_Processed = ROOT / "data" / "Processed"
DATA_RawSimResults = ROOT / "data" / "RawSimResults"
DATA_ForMending = ROOT / "data" / "ForMending"

RESULTS = ROOT / "results"

SRC = ROOT / "src" 




# -----------------------------
# Testing
# -----------------------------
# print('-'*40)
# print(ROOT)
# print(Path(__file__))
# print(Path(__file__).resolve())
# print(Path(__file__).resolve().parents[0])
# print(Path(__file__).resolve().parents[1])

# print(DATA)
# print(DATA_Processed)
# print(DATA_RawSimResults)
# print(DATA_ForMending)
# print(RESULTS)
# print(SRC)


# -----------------------------
# How to use
# -----------------------------
'''
from config import DATA, RESULTS...
'''
# import pandas as pd
# df = pd.read_csv(DATA_Processed / "Sim1" / "2330.TW_processed.csv")
# print(df)